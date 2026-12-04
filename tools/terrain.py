"""Battle-map terrain info box, weapon-panel attribute line and item names/help in English
(data only).

The box (shown while moving a unit) is drawn by 0x8003FC20 (mode 2) into a 256x48 4bpp
buffer (*0x8019947C + 0x3000, 128-byte rows) and uploaded to VRAM (384, 96):
  row 0   terrain name     draw_str(buf, ptr_table_0x80044344[id], 11)
  row 16  'evade' label    draw_str(buf + 0x800, *0x80044A10, 3), drawn once at init (0x8003FA8C)
          evade value      3 SJIS glyphs from table 0x800449E8 + '%' via 0x8003D970, 8 px apart
                           at x = 44 (full-width signs/digits; left as is)
  row 32  move cost        draw_str(buf + 0x1000, table_0x80044988[cost], 7)
draw_str (0x8003DAA4) is the resident ui_str since 0.3.0 (tools/vwf.py), so ASCII works:
the strings are rewritten in place as NUL-terminated ASCII, NUL-padded to the field.
Limits: count * 12 px of the proportional font (names 132 px, label 36, cost 84).
Also the weapon panel's attribute line (21 x 22-byte fields at 0x8004669C, 属性：..., looked up by
0x80014A98 and drawn with draw_str count 11 at 0x8003A274 / 0x8003A438). The lab code calls
0x80014A98 too (0x801B00B8, 0x801B0328, 0x801B72E0), where the lab printer reads 2-byte units,
so these strings are padded to an even length with a space (ASCII pairs, docs/VWF.md).
And the item list / item panel (32 names at 0x80043B88 via 0x80014B00, 32 help lines at
0x80043E48 via 0x80014B28, 22-byte fields, draw_str count 11); English taken from the lab
translation (labotxt.json rows 30..93) where the Japanese is the same.
English: work/translation/en/terrain.json.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'translation', 'en', 'terrain.json')
EXE_BASE = 0x80010000
NAME_FIELD = 22
NAME_CELLS = 11


def _put(exe, addr, size, cells, text, glyphs, even=False):
    if even and len(text) % 2:
        text += ' '
    b = text.encode('ascii')
    assert len(b) < size, (text, size)
    w = vwf.text_width(text, glyphs)
    assert w <= cells * 12, (text, w, cells * 12)
    o = addr - EXE_BASE + 0x800
    exe[o:o + size] = b + b'\0' * (size - len(b))
    return w


def patch(exe):
    exe = bytearray(exe)
    glyphs = vwf.load_font()
    j = json.load(open(SRC, encoding='utf-8'))
    widest = 0
    for r in j['names']:
        widest = max(widest, _put(exe, int(r['addr'], 16), NAME_FIELD, NAME_CELLS, r['en'], glyphs))
    for r in j['labels']:
        _put(exe, int(r['addr'], 16), r['size'], r['cells'], r['en'], glyphs)
    for r in j['attributes']:
        widest = max(widest, _put(exe, int(r['addr'], 16), NAME_FIELD, NAME_CELLS, r['en'], glyphs, even=True))
    for r in j['items']:
        widest = max(widest, _put(exe, int(r['addr'], 16), NAME_FIELD, NAME_CELLS, r['en'], glyphs))
    return bytes(exe), ['terrain box: %d names, %d labels; %d attribute lines; %d item names/help lines (widest %d px)'
                        % (len(j['names']), len(j['labels']), len(j['attributes']), len(j['items']), widest)]


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read()
    g = vwf.load_font()
    j = json.load(open(SRC, encoding='utf-8'))
    for r in j['names'] + j['labels'] + j['attributes'] + j['items']:
        print('%-18s %3d px' % (r['en'], vwf.text_width(r['en'], g)))
    print(patch(d)[1])
