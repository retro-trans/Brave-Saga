"""Place the GitHub credit and version in the logo's lower-right space.

The title background is TITLE.BIN/BS_L.TIM (256x256, 16bpp), drawn with a
+30 px vertical offset. The proportional 12px bitmap text is right-aligned
beneath SAGA, above the Start prompt.

    python tools/title_credit.py <version> <title_dir_out>
"""
import os
import struct
import sys

from vwf import load_font

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'source', 'grp', 'TITLE')


def tim_pixels(d):
    """16bpp TIM: returns (offset of pixel data, width, height)."""
    flags = struct.unpack_from('<I', d, 4)[0]
    assert flags & 7 == 2 and not flags & 8, 'expect 16bpp without CLUT'
    bnum, x, y, w, h = struct.unpack_from('<IHHHH', d, 8)
    return 20, w, h


TITLE_Y = 30          # BS_L is drawn 30 px lower than its own rows.
CREDIT_RIGHT = 255    # Screen x of the rightmost ink pixel beneath SAGA.
CREDIT_TOP = 173      # Screen y of the first line's bitmap cell.
LINE_STEP = 11
START_PROMPT_TOP = 195


def make(version, outdir):
    """Draw the credit into the title background BS_L.TIM (x 0..255) + BS_R.TIM (x 256..319)."""
    tl = bytearray(open(os.path.join(SRC, 'BS_L.TIM'), 'rb').read())
    tr = bytearray(open(os.path.join(SRC, 'BS_R.TIM'), 'rb').read())
    lo, lw, lh = tim_pixels(tl)
    ro, rw, rh = tim_pixels(tr)
    assert (lw, rw) == (256, 64)

    def addr(x, y):
        return (tl, lo + (y * lw + x) * 2) if x < 256 else (tr, ro + (y * rw + x - 256) * 2)

    def put(x, y, v):
        t, o = addr(x, y)
        struct.pack_into('<H', t, o, v)

    def get(x, y):
        t, o = addr(x, y)
        return struct.unpack_from('<H', t, o)[0]

    lines = ('github.com/retro-trans', 'v%s' % version)
    font = load_font()
    for line_index, text in enumerate(lines):
        glyphs = [font[ch] for ch in text]
        width = sum(advance for _, _, advance in glyphs[:-1]) + glyphs[-1][1]
        height = len(glyphs[0][0])
        y0 = CREDIT_TOP - TITLE_Y + line_index * LINE_STEP
        x0 = CREDIT_RIGHT - width + 1
        # Verify the glyph bounding box and one-pixel margin against the retail art.
        assert 1 <= x0 and CREDIT_RIGHT + 1 < lw + rw and 1 <= y0 and y0 + height < min(lh, rh)
        for y in range(y0 - 1, y0 + height + 1):
            for x in range(x0 - 1, CREDIT_RIGHT + 2):
                assert get(x, y) & 0x7FFF == 0, 'background not empty at %d,%d' % (x, y)
        x = x0
        for rows, glyph_width, advance in glyphs:
            for yy, row in enumerate(rows):
                for xx in range(glyph_width):
                    if row & (0x8000 >> xx):
                        assert y0 + yy + TITLE_Y < START_PROMPT_TOP
                        put(x + xx, y0 + yy, 0xFFFF)
            x += advance
    if os.environ.get('BS_TITLE_MARKS'):
        for y in range(150, 240, 10):
            put(318, y, 0xFFFF)
            put(250, y, 0xFFFF)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, 'BS_L.TIM'), 'wb').write(tl)
    open(os.path.join(outdir, 'BS_R.TIM'), 'wb').write(tr)
    return ' '.join(lines)


if __name__ == '__main__':
    print(make(sys.argv[1], sys.argv[2]))
