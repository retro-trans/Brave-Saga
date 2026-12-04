"""FONT12.GRP (SYSDATA): 1536 glyphs, 32 bytes each, 16 rows x 16 bit.
Row pairs are stored swapped: glyph row 2k is the big-endian u16 at +4k+2,
row 2k+1 is the u16 at +4k. Bit 15 = leftmost pixel. Glyphs are 12x12 drawn
inside the 16x16 cell.
"""
import sys
from PIL import Image, ImageDraw

def rows(d, g):
    out = []
    b = g * 32
    for k in range(8):
        out.append(d[b + 4*k + 2] << 8 | d[b + 4*k + 3])
        out.append(d[b + 4*k] << 8 | d[b + 4*k + 1])
    return out

def sheet(d, path, cols=32, scale=2):
    n = len(d) // 32
    nr = (n + cols - 1) // cols
    cw = 18
    img = Image.new('L', (cols*cw + 40, nr*cw), 30)
    dr = ImageDraw.Draw(img)
    for g in range(n):
        gx, gy = 40 + (g % cols) * cw, (g // cols) * cw
        if g % cols == 0:
            dr.text((0, gy + 3), '%03X' % g, fill=160)
        for r, w in enumerate(rows(d, g)):
            for x in range(16):
                if w >> (15 - x) & 1:
                    img.putpixel((gx + x, gy + r), 255)
    img = img.resize((img.width*scale, img.height*scale), Image.NEAREST)
    img.save(path)

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    sheet(d, sys.argv[2])
