"""Battle start cards: the victory condition ("戦闘勝利条件" + condition) in English.

SYSDATA.BIN/SSM.GRP = u32 offset[7] + 7 LZ blobs (tools/bslz.py); each unpacks to a 4bpp 256x256
TIM (CLUT 16x16 at +0x14, pixels at +0x220). Loader 0x8003A7E4(n, ...): file `\\sysdata.bin\\ssm.grp`,
blob n-1, CLUT row 0 -> VRAM (0, 481) (0x8003F5C4), pixels -> VRAM (896, 256) (LoadImage, ra
0x8003A878), drawn as one 256x256 sprite over the battle map.
  blob 0  すべての敵を倒せ！  (victory condition: defeat all enemies)
  blob 1  隊長機を破壊せよ！  (victory condition: destroy the leader unit)
  blob 2..6  BATTLE START / STAGE CLEAR / GAME OVER / TRAINING START / TRAINING END (Latin already)
Palette row 0 of the condition cards: 0 transparent, 1 white, 12 = 0x2108 dark outline.

The English text in work/translation/en/victory.json is rasterized in Bahnschrift Bold.
The condition is left-aligned under the smaller heading, with a shaded face, outline,
and offset shadow. A transparent texture index lets the battle map show through.
"""
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bslz  # noqa: E402
from titlecards import EFFECT_WIDTH, PALETTE, font, pack4, rasterize_lines  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SSM = os.path.join(ROOT, 'work', 'source', 'grp', 'SYSDATA', 'SSM.GRP')
TRANS = os.path.join(ROOT, 'work', 'translation', 'en', 'victory.json')
PIX = 0x220
CLUT = 0x14
X0 = 9
SMALL_TOP = 78
BIG_TOP = 106
MAX_W = 246
WEIGHT = 'Bold'


def split(d):
    n = struct.unpack_from('<I', d, 0)[0] // 4
    offs = list(struct.unpack_from('<%dI' % n, d, 0))
    ends = offs[1:] + [len(d)]
    return [d[a:b] for a, b in zip(offs, ends)]


def join(blobs):
    out = bytearray(4 * len(blobs))
    for i, b in enumerate(blobs):
        while len(out) % 4:
            out.append(0)
        struct.pack_into('<I', out, 4 * i, len(out))
        out += b
    return bytes(out)


def layout(condition):
    def width(text, face):
        left, _, right, _ = face.getbbox(text, anchor='ls')
        return right - left + EFFECT_WIDTH

    for size in range(30, 21, -1):
        face = font(size, WEIGHT)
        if '|' in condition:
            lines = [line.strip() for line in condition.split('|')]
        elif width(condition, face) <= MAX_W:
            lines = [condition]
        else:
            words = condition.split()
            splits = [[' '.join(words[:i]), ' '.join(words[i:])] for i in range(1, len(words))]
            lines = min(splits, key=lambda parts: max(width(line, face) for line in parts), default=[])
        if lines and all(width(line, face) <= MAX_W for line in lines):
            return size, lines
    raise ValueError(f'Victory condition does not fit: {condition!r}')


def compose(small, cond):
    def place(text, face, top, shadow):
        left, ink_top, right, ink_bottom = face.getbbox(text, anchor='ls')
        if right - left + EFFECT_WIDTH > MAX_W or top + ink_bottom - ink_top + shadow + 1 > 240:
            raise ValueError(f'Victory text does not fit the visible overlay: {text!r}')
        return text, face, X0 - left, top - ink_top, shadow

    heading = place(small, font(19, WEIGHT), SMALL_TOP, 1)
    size, lines = layout(cond)
    face = font(size, WEIGHT)
    body = [place(line, face, BIG_TOP + i * (size + 3), 2) for i, line in enumerate(lines)]
    return rasterize_lines([heading, *body]), size, lines


def rows():
    return json.load(open(TRANS, encoding='utf-8'))['cards']


def patch():
    d = open(SSM, 'rb').read()
    blobs = split(d)
    rep = []
    for r in rows():
        i = r['blob']
        raw = bytearray(bslz.decompress(blobs[i])[0])
        assert struct.unpack_from('<I', raw, PIX - 12)[0] == 12 + 0x8000
        layer, size, lines = compose(r['small'], r['en'])
        struct.pack_into('<16H', raw, CLUT, *PALETTE)
        raw[PIX:PIX + 0x8000] = pack4(layer)
        blobs[i] = bslz.compress(bytes(raw))
        rep.append('victory card %d: %s / %s (%d px)' % (i, r['small'], ' / '.join(lines), size))
    return join(blobs), rep


def preview(out):
    os.makedirs(out, exist_ok=True)
    colors = np.array([(90, 110, 80)] + [tuple(((c >> bit) & 31) * 8 for bit in (0, 5, 10))
                                         for c in PALETTE[1:]], dtype=np.uint8)
    for r in rows():
        layer, _, _ = compose(r['small'], r['en'])
        Image.fromarray(colors[layer]).save(os.path.join(out, 'victory_%d.png' % r['blob']))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        preview(sys.argv[2])
    else:
        print(patch()[1])
