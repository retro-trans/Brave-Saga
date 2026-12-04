"""EXE strings drawn by the lab printer (0x801C3E70) in English (data only).

Rows of work/translation/en/exe_strings.json whose string (or, for a format-string tail, the
whole format string: `full_*` fields) is passed straight to the lab printer by the lab code
(checked by xref: `lui/addiu a0` followed by `jal 0x801C3E70`). Since 0.5.0 that printer draws
English stored as ASCII pairs (tools/menutext.encode, docs/VWF.md "Lab printer"), so the strings
are rewritten in place: encoded bytes + NUL NUL fit in the original length + its NUL NUL, at the
same even address. '|' in the JSON = the yen line break (81 8F).
Other exe_strings rows (library 0x801CFxxx renderers, level-up window -> tools/levelup.py) are not
touched here; see docs/MENUS.md section 6.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import menutext   # noqa: E402
import vwf        # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'translation', 'en', 'exe_strings.json')
EXE_BASE = 0x80010000
# string address -> (caller of the lab printer that loads it, x, y) — from the disassembly
LAB_ROWS = {
    '8019E3C8': '801A208C', '8019E40C': '801A2228', '8019E5A8': '801A748C', '8019E7A0': '801ACAB8',
    '8019E7C0': '801ACADC', '8019E7FC': '801ACB28', '8019E8D4': '801AF988', '8019E8F4': '801AFC20',
    '8019E97E': '801B09A8', '8019EA50': '801B3B54', '8019EA82': '801B3BB8', '8019EAA6': '801B3C10',
    '8019EAC0': '801B3C34', '8019EB4C': '801B6D84', '8019EB6C': '801B6DA8', '8019EFD0': '801BE3D8',
    '8019F05C': '801BE834',
}
YEN_KEY = chr(92)   # menutext.encode's line-break character
LINE_MIN = 240   # a lab message line may use the box width even where the Japanese line was short


def rows():
    out = []
    for r in json.load(open(SRC, encoding='utf-8'))['rows']:
        if r['addr'] not in LAB_ROWS:
            continue
        if 'full_en' in r:
            addr = int(r['full_off'], 16) - 0x800 + EXE_BASE
            out.append((addr, r['full_bytes'], r['full_en']))
        else:
            out.append((int(r['addr'], 16), r['bytes'], r['en']))
    return out


def patch(exe):
    exe = bytearray(exe)
    glyphs = vwf.load_font()
    n = 0
    for addr, size, en in rows():
        assert addr % 2 == 0
        o = addr - EXE_BASE + 0x800
        assert exe[o + size:o + size + 2] == b'\0\0' and exe[o] >= 0x81, hex(addr)
        jp = exe[o:o + size].decode('cp932', 'replace').split('￥')
        for k, seg in enumerate(en.split('|')):
            px = vwf.text_width(seg.replace('%s', 'X' * 10).replace('%d', '00'), glyphs)
            lim = max(LINE_MIN, len(jp[k]) * 12 if k < len(jp) else 0)
            assert px <= lim, (en, seg, px, lim)
        b = menutext.encode(en.replace('|', YEN_KEY))
        assert len(b) <= size, (en, len(b), size)
        exe[o:o + size + 2] = b + b'\0' * (size + 2 - len(b))
        n += 1
    return bytes(exe), ['lab printer EXE strings: %d' % n]


if __name__ == '__main__':
    g = vwf.load_font()
    for addr, size, en in rows():
        print('%08X %3d/%3d %s' % (addr, len(menutext.encode(en.replace('|', YEN_KEY))), size,
                                   ' / '.join('%s (%d px)' % (s, vwf.text_width(s, g)) for s in en.split('|'))))
    print(patch(open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read())[1])
