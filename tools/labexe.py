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
from pathlib import Path
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import menutext   # noqa: E402
import vwf        # noqa: E402
from masm import assemble  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'translation', 'en', 'exe_strings.json')
BASE_MAP = Path(ROOT) / 'work' / 'translation' / 'en' / 'base_map.en.json'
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


def patch_base_map(exe):
    """Translate the location and render the base's three floor numbers in Latin."""
    labels = json.loads(BASE_MAP.read_text(encoding='utf-8'))
    name = labels['base_name']
    floor = labels['floor_label']
    prefix, separator, suffix = floor.partition('%d')
    if not separator or suffix:
        raise ValueError('The floor label needs one trailing %d')

    glyphs = vwf.load_font()
    name_width = vwf.text_width(name, glyphs)
    if name_width > 124 or max(vwf.text_width(prefix + n, glyphs) for n in '123') > 66:
        raise ValueError('A base map label exceeds its window')

    exe = bytearray(exe)
    for addr, original, label in [
        (0x8019E3F4, '8140814082758260827182728aee926e814081408140', name),
        (0x8019E424, '91e625648a4b9177', prefix + '1'),
    ]:
        offset = addr - EXE_BASE + 0x800
        original = bytes.fromhex(original) + b'\0\0'
        encoded = menutext.encode(label) + b'\0\0'
        if exe[offset:offset + len(original)] != original or len(encoded) > len(original):
            raise ValueError(f'Unexpected base map text slot at 0x{addr:08X}')
        exe[offset:offset + len(original)] = encoded.ljust(len(original), b'\0')

    x = (232 - name_width // 2 + 2) & ~3
    position = 0x801A2208 - EXE_BASE + 0x800
    if struct.unpack_from('<I', exe, position)[0] != 0x240500AC:
        raise ValueError('Unexpected VARS Base heading position')
    struct.pack_into('<I', exe, position, 0x24050000 | x)

    # Keep every glyph in the proportional Latin renderer. The old %d path
    # draws full-width digits, which can produce a broken digit after Latin text.
    address = 0x801A2240
    offset = address - EXE_BASE + 0x800
    original = bytes.fromhex('''
        1c80023c 476e4290 00000000 01004324 1000a3af 1a80043c
        24e48424 20000524 9e000624 21380000 9c0f070c 00000000
    ''')
    code, _ = assemble(f'''
        lui     v0, 0x801c
        lbu     v0, 0x6e47(v0)
        lui     a0, 0x801a
        addiu   a0, a0, -0x1bdc
        addiu   v0, v0, 0x31
        sb      v0, {len(prefix)}(a0)
        addiu   a1, zero, 0x20
        addiu   a2, zero, 0x9e
        move    a3, zero
        nop
        jal     0x801c3e70
        nop
    ''', base=address)
    if len(code) != len(original) or exe[offset:offset + len(original)] != original:
        raise ValueError('Unexpected base map floor renderer')
    exe[offset:offset + len(code)] = code
    return bytes(exe)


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
    return patch_base_map(exe), ['lab printer EXE strings: %d' % n, 'base map location and floor labels']


if __name__ == '__main__':
    g = vwf.load_font()
    for addr, size, en in rows():
        print('%08X %3d/%3d %s' % (addr, len(menutext.encode(en.replace('|', YEN_KEY))), size,
                                   ' / '.join('%s (%d px)' % (s, vwf.text_width(s, g)) for s in en.split('|'))))
    print(patch(open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read())[1])
