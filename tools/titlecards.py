"""Chapter title cards (EMAP101..EMAP180) in English.

Each card is a map "background" member EMAP.BIN/EMAPnnn.GRP, a small sub-archive:
  u32 offsets[4] (first = 0x10): sub0 = LZ background (tools/bslz.py), sub1 = LZ tile map
  + palettes (palette 0 at +0x5584 is the text CLUT, uploaded to VRAM (0, 484)), sub2/sub3 raw.
  sub0 unpacked (196660 bytes): 4 width codes (0x40 << c halfwords), 4 x {x, y, w, h, u32 off}
  records, then the strips. Strip 0 (64 halfwords x 256, VRAM (512, 0)) is the TEXT LAYER:
  4bpp 256x256, drawn at screen (32, 8); 0 = transparent, 1 = shadow, 2 = outline.
  Strips 1-2 are the sepia VARS logo (identical in all 80 cards).
Cards: EMAP101..149 = 第1話..第47話 (EMAP123/124 are the alternate 第21話/第22話 route),
EMAP150 = 最終話, EMAP151..180 = side scenarios (no number).

The English layer uses Bahnschrift Semibold with a white-to-gray gradient, antialiased
edges, and a drop shadow. The episode label occupies the top left and the title is centered.
Translations: work/translation/en/titlecards.json.

    python tools/titlecards.py preview <outdir>     PNG previews of every card
"""
import json
import os
import struct
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bslz  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMAP = os.path.join(ROOT, 'work', 'source', 'grp', 'EMAP')
TRANS = os.path.join(ROOT, 'work', 'translation', 'en', 'titlecards.json')
FONT_PATH = Path(os.environ.get('BRAVE_TITLE_CARD_FONT',
                               Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts' / 'bahnschrift.ttf'))

LAYER_OFF = 0x34            # strip 0 in the unpacked sub0
LAYER_W = 256
PAL_OFF = 0x5584            # text CLUT in the unpacked sub1
# PS1 grayscale levels. Dark coverage levels give the pale gradient antialiased edges.
GRAY = np.array([0, 40, 16, 56, 88, 120, 152, 176, 192, 200, 208, 216, 224, 232, 240, 248])
PALETTE = tuple(int(level // 8) * 0x421 for level in GRAY)
SHADOW, OUTLINE, FIRST_INK = 1, 2, 3
INK_INDEX = (np.abs(np.arange(256)[:, None] - GRAY[FIRST_INK:]).argmin(axis=1) + FIRST_INK)
GRADIENT_TOP, GRADIENT_BOTTOM = 248, 192
TITLE_SHADOW_OFFSET = 2
MAX_W = 248                 # Title width limit inside the 256 px layer, including effects.
EFFECT_WIDTH = 2 + TITLE_SHADOW_OFFSET  # One-pixel stroke around the glyph and the shadow offset.
DISC_BLOCK = 2048
CENTER_X = 128              # the originals are centred on layer x 128 (= screen x 160)
EP_X, EP_TOP = 9, 35        # 第N話: layer x 9, glyph tops at y 35
TITLE_MID = 127             # vertical centre of the original one-line titles (body 110..145)
EPISODE_SIZE = 19
TITLE_SIZES = (27, 26, 25, 24, 23, 22, 21, 20)


@lru_cache(maxsize=None)
def font(size, weight='SemiBold'):
    face = ImageFont.truetype(str(FONT_PATH), size)
    if FONT_PATH.name.casefold() == 'bahnschrift.ttf':
        face.set_variation_by_name(weight)
    return face


def text_width(text, size):
    left, _, right, _ = font(size).getbbox(text)
    return right - left


def wrap(title, size):
    """Use up to two lines. Keep explicit breaks supplied by the translation."""
    if '|' in title:
        lines = [p.strip() for p in title.split('|')]
        return lines if all(text_width(line, size) + EFFECT_WIDTH <= MAX_W for line in lines) else None
    if text_width(title, size) + EFFECT_WIDTH <= MAX_W:
        return [title]
    words = title.split(' ')
    candidates = [[' '.join(words[:i]), ' '.join(words[i:])] for i in range(1, len(words))]
    best = min(candidates, key=lambda lines: max(text_width(line, size) for line in lines), default=None)
    if best and all(text_width(line, size) + EFFECT_WIDTH <= MAX_W for line in best):
        return best


def layout(title):
    for size in TITLE_SIZES:
        lines = wrap(title, size)
        if lines:
            return size, lines
    raise ValueError('title does not fit: %r' % title)


def rasterize_lines(lines):
    """Draw positioned text lines into a transparent, shaded 256x256 4bpp layer."""
    canvas = (LAYER_W, LAYER_W)
    ink = Image.new('L', canvas)
    outline = Image.new('L', canvas)
    shadow = Image.new('L', canvas)
    ink_draw = ImageDraw.Draw(ink)
    outline_draw = ImageDraw.Draw(outline)
    shadow_draw = ImageDraw.Draw(shadow)
    gradient = np.zeros((LAYER_W, 1), np.uint16)

    for text, face, x, baseline, shadow_offset in lines:
        ink_draw.text((x, baseline), text, font=face, fill=255, anchor='ls')
        outline_draw.text((x, baseline), text, font=face, fill=255, anchor='ls', stroke_width=1)
        shadow_draw.text((x + shadow_offset, baseline + shadow_offset), text, font=face,
                         fill=255, anchor='ls', stroke_width=1)
        _, top, _, bottom = face.getbbox(text, anchor='ls')
        gradient[baseline + top:baseline + bottom, 0] = np.rint(
            np.linspace(GRADIENT_TOP, GRADIENT_BOTTOM, bottom - top))

    coverage = np.asarray(ink, dtype=np.uint16)
    out = np.where(np.asarray(shadow) >= 72, SHADOW, 0).astype(np.uint8)
    out[np.asarray(outline) >= 36] = OUTLINE
    visible = coverage >= 36
    # Interpolate each pixel between the stroke and its row's gradient value.
    brightness = (GRAY[OUTLINE] * (255 - coverage) + gradient * coverage + 127) // 255
    out[visible] = INK_INDEX[brightness[visible]]
    return out


def compose(episode, title):
    """256x256 array of 4bpp indices."""
    positioned = []
    if episode:
        face = font(EPISODE_SIZE)
        left, top, _, _ = face.getbbox(episode, anchor='ls')
        positioned.append((episode, face, EP_X - left, EP_TOP - top, 1))

    size, lines = layout(title)
    face = font(size)
    pitch = size + 3
    bounds = [face.getbbox(line, anchor='ls') for line in lines]
    top = min(y0 + i * pitch for i, (_, y0, _, _) in enumerate(bounds))
    bottom = max(y1 + i * pitch for i, (_, _, _, y1) in enumerate(bounds))
    baseline = TITLE_MID - (top + bottom) // 2
    for i, (line, (left, _, right, _)) in enumerate(zip(lines, bounds)):
        positioned.append((line, face, CENTER_X - (left + right) // 2, baseline + i * pitch,
                           TITLE_SHADOW_OFFSET))
    return rasterize_lines(positioned), size, lines


def pack4(a):
    return bytes((a[:, 0::2] | (a[:, 1::2] << 4)).astype(np.uint8).ravel())


def unpack4(b):
    a = np.frombuffer(b, np.uint8).reshape(LAYER_W, LAYER_W // 2)
    out = np.zeros((LAYER_W, LAYER_W), np.uint8)
    out[:, 0::2] = a & 15
    out[:, 1::2] = a >> 4
    return out


def split(grp):
    offs = list(struct.unpack_from('<4I', grp, 0))
    assert offs[0] == 0x10
    ends = offs[1:] + [len(grp)]
    return [grp[a:b] for a, b in zip(offs, ends)]


def join(parts):
    out = bytearray(0x10)
    for i, p in enumerate(parts):
        while len(out) % 4:
            out.append(0)
        struct.pack_into('<I', out, 4 * i, len(out))
        out += p
    return bytes(out)


def make_card(grp, episode, title):
    parts = split(grp)
    bg = bytearray(bslz.decompress(parts[0])[0])
    tm = bytearray(bslz.decompress(parts[1])[0])
    layer, size, lines = compose(episode, title)
    bg[LAYER_OFF:LAYER_OFF + 0x8000] = pack4(layer)
    struct.pack_into('<16H', tm, PAL_OFF, *PALETTE)
    background = bytes(bg)
    parts[0] = bslz.compress(background)
    parts[1] = bslz.compress(bytes(tm))
    card = join(parts)
    retail_allocation = (len(grp) + DISC_BLOCK - 1) // DISC_BLOCK * DISC_BLOCK
    if len(card) > retail_allocation:
        # Search further through the same LZ window before adding another disc sector.
        compact = bslz.compress(background, max_chain=192)
        if len(compact) < len(parts[0]):
            parts[0] = compact
            card = join(parts)
    return card, layer, size, lines


def load_rows():
    return json.load(open(TRANS, encoding='utf-8'))['cards']


CACHE = os.path.join(ROOT, 'work', 'build', 'cards')


def _key(*parts):
    import hashlib
    h = hashlib.md5()
    for f in (__file__, bslz.__file__, FONT_PATH):
        h.update(open(f, 'rb').read())
    for p in parts:
        h.update(p if isinstance(p, bytes) else p.encode('utf-8'))
    return h.hexdigest()[:16]


def cached_card(name, grp, episode, title):
    """make_card with a cache in work/build/cards (LZ packing in Python takes ~1 s per card)."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, '%s.%s' % (name, _key(grp, episode, title)))
    if os.path.exists(path):
        return open(path, 'rb').read()
    new = make_card(grp, episode, title)[0]
    open(path, 'wb').write(new)
    return new


def patch_all():
    """{member name: new bytes}, report lines."""
    out, rep = {}, []
    widest = 0
    for r in load_rows():
        name = 'EMAP%03d.GRP' % r['emap']
        grp = open(os.path.join(EMAP, name), 'rb').read()
        out[name] = cached_card(name, grp, r.get('episode', ''), r['card'])
        layer = compose(r.get('episode', ''), r['card'])[0]
        ys, xs = np.nonzero(layer)
        widest = max(widest, xs.max() - xs.min() + 1)
    rep.append('title cards: %d EMAP cards (widest text %d px of 256)' % (len(out), widest))
    return out, rep


def preview(outdir):
    os.makedirs(outdir, exist_ok=True)
    cols = []
    for r in load_rows():
        layer, _, _ = compose(r.get('episode', ''), r['card'])
        rgb = np.zeros((240, 320, 3), np.uint8)
        rgb[:] = (84, 55, 30)                       # average sepia of the background
        sub = layer[:232]
        for v, color in enumerate(PALETTE[1:], 1):
            ys, xs = np.nonzero(sub == v)
            rgb[ys + 8, xs + 32] = tuple(((color >> bit) & 31) * 8 for bit in (0, 5, 10))
        im = Image.fromarray(rgb)
        im.save(os.path.join(outdir, 'card_E%03d.png' % r['emap']))
        cols.append(im)
    sheet = Image.new('RGB', (8 * 160, ((len(cols) + 7) // 8) * 120))
    for i, im in enumerate(cols):
        sheet.paste(im.resize((160, 120)), ((i % 8) * 160, (i // 8) * 120))
    sheet.save(os.path.join(outdir, 'cards_sheet.png'))


if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        preview(sys.argv[2])
