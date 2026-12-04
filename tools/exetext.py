"""Fixed-field name tables in SLPS_017.56, drawn by the game's string drawer 0x8003DAA4
(replaced by vwf.UI_ASM, which accepts ASCII).

  unit names    file 0x335D4 (RAM 0x80042DD4), 144 x 22 bytes (11 SJIS chars), en from
                work/glossary/names.json units[].en
  weapon names  file 0x35258 (RAM 0x80044A58), 328 x 22 bytes, en from
                work/translation/en/weapons.json

English is written as ASCII, NUL-terminated and NUL-padded to 22 bytes (max 21 chars) and
must fit the 11-cell field: 132 px in the proportional font.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIELD = 22
TABLES = [
    ('units', 0x335D4, 144),
    ('weapons', 0x35258, 328),
]


def load_en():
    g = json.load(open(os.path.join(ROOT, 'work', 'glossary', 'names.json'), encoding='utf-8'))
    units = {u['id']: u['en'] for u in g['units'] if u.get('en')}
    w = json.load(open(os.path.join(ROOT, 'work', 'translation', 'en', 'weapons.json'), encoding='utf-8'))
    weapons = {r['id']: r['en'] for r in w['rows'] if r.get('en')}
    return {'units': units, 'weapons': weapons}


def patch(exe):
    exe = bytearray(exe)
    glyphs = vwf.load_font()
    en = load_en()
    rep = []
    for name, off, n in TABLES:
        done = 0
        for i in range(n):
            s = en[name].get(i)
            if not s:
                continue
            b = s.encode('ascii')
            assert len(b) < FIELD, (name, i, s)
            wpx = vwf.text_width(s, glyphs)
            assert wpx <= 132, (name, i, s, wpx)
            o = off + i * FIELD
            exe[o:o + FIELD] = b + b'\0' * (FIELD - len(b))
            done += 1
        rep.append('%s: %d/%d names' % (name, done, n))
    return bytes(exe), rep


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read()
    _, rep = patch(d)
    print('\n'.join(rep))
