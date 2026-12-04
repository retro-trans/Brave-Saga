"""Battle-map command menu plates: SYSDATA.BIN/WINDOW_7.TIM (4bpp 256x256, CLUT 0).

8 label plates (~48x15) at x 208..255, y 16*i .. 16*i+14 (i = 0..7).
The retail blank plate at (144, 144) supplies the silver face. English labels
use the retail palette for dark ink, an inset shadow, and a bright lower rim.

    python tools/plates.py <out.tim> [preview.png]
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'source', 'grp', 'SYSDATA', 'WINDOW_7.TIM')
LABELS = ['Move', 'Attack', 'React', 'Item', 'Wait', 'MAP Wpn', 'Repair', 'Forces']
X0, X1 = 208, 256
PH = 15
FACE_TOP = 2
FACE_BOTTOM = PH - 2
BLANK_X, BLANK_Y = 144, 144
# React and Item have different edge bevels, but use the same center pixels.
STAGGERED = (2, 3)
SHARED_FACE = range(X0 + 8, X1 - 5)
INK = 1


def load(d):
    flag = struct.unpack_from('<I', d, 4)[0]
    assert flag & 7 == 0 and flag & 8
    clen = struct.unpack_from('<I', d, 8)[0]
    clut = struct.unpack_from('<16H', d, 20)
    po = 8 + clen
    _, x, y, wh, h = struct.unpack_from('<IHHHH', d, po)
    return clut, po + 12, wh * 4, h


def rgb(color):
    return tuple(((color >> shift) & 31) << 3 for shift in (0, 5, 10))


def lettering(label, glyphs, space=None):
    pixels = []
    pen = 0
    for ch in label:
        rows, width, advance = glyphs[ch]
        pixels.extend((pen + x, y) for y, bits in enumerate(rows) for x in range(width)
                      if bits & (0x8000 >> x))
        pen += space if ch == ' ' and space is not None else advance
    return pixels


def center_label(pixels, rows, label):
    """Center the ink while accounting for the face's slanted edges."""
    top = min(y for _, y in pixels)
    bottom = max(y for _, y in pixels)
    dy = (PH - 1 - top - bottom) // 2
    if any(y + dy not in rows for _, y in pixels):
        raise ValueError(f'{label} is too tall for its command plate')
    left = max(rows[y + dy][0] - x for x, y in pixels)
    right = min(rows[y + dy][1] - x for x, y in pixels)
    if left > right:
        raise ValueError(f'{label} is too wide for its command plate')
    dx = (left + right) // 2
    return [(x + dx, y + dy) for x, y in pixels]


def rim(ink, rows, offsets):
    return {(x + dx, y + dy) for x, y in ink for dx, dy in offsets
            if y + dy in rows and rows[y + dy][0] <= x + dx <= rows[y + dy][1]} - ink


def make(out, preview=None):
    d = bytearray(open(SRC, 'rb').read())
    clut, pix, W, H = load(d)

    def get(x, y):
        b = d[pix + y * (W // 2) + x // 2]
        return (b >> 4) if x & 1 else (b & 15)

    def put(x, y, v):
        o = pix + y * (W // 2) + x // 2
        d[o] = (d[o] & 0x0F) | (v << 4) if x & 1 else (d[o] & 0xF0) | v

    glyphs = vwf.load_font()
    compact = vwf.load_font(vwf.FONT_TXT)
    for i, label in enumerate(LABELS):
        y0 = 16 * i
        restore_columns = SHARED_FACE if i in STAGGERED else range(X0, X1)
        for row in range(PH):
            for x in restore_columns:
                silver = get(BLANK_X + x - X0, BLANK_Y + row)
                assert bool(silver) == bool(get(x, y0 + row))
                put(x, y0 + row, silver)

        rows = {}
        for row in range(FACE_TOP, FACE_BOTTOM):
            xs = [x for x in range(X0, X1) if get(x, y0 + row)]
            rows[row] = (xs[3], xs[-4])

        pixels = lettering(label, compact, space=2) if label == 'MAP Wpn' else lettering(label, glyphs)
        ink = set(center_label(pixels, rows, label))
        dark = rim(ink, rows, ((-1, 0), (0, -1), (-1, -1)))
        light = rim(ink, rows, ((1, 0), (0, 1), (1, 1)))
        for x, y in dark - light:
            put(x, y0 + y, max(4, get(x, y0 + y) - 2))
        for x, y in light - dark:
            put(x, y0 + y, min(13, get(x, y0 + y) + 4))
        for x, y in ink:
            put(x, y0 + y, INK)
    open(out, 'wb').write(d)
    if preview:
        from PIL import Image
        im = Image.new('RGB', (X1 - X0, 16 * 8))
        for y in range(16 * 8):
            for xx in range(X0, X1):
                im.putpixel((xx - X0, y), rgb(clut[get(xx, y)]))
        im.resize((im.width * 4, im.height * 4), Image.Resampling.NEAREST).save(preview)


if __name__ == '__main__':
    make(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
