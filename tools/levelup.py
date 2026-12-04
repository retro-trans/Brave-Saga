"""Battle EXP / level-up windows in English (data only).

Strings 0x8004C318..0x8004C39F (pointer table 0x8004C2EC), drawn only by 0x8004AEA8 (EXP / CP /
level line after an attack) and 0x8004B22C (stats growth on level-up) with draw_str = ui_str,
so they are rewritten in place as ASCII (U+3000 -> SJIS full-width space 81 40, a 12 px step
in 2 bytes). The numbers are drawn afterwards into fixed positions (0x8003DB0C, 16 px cells
that overwrite), so each row is checked: text before the number ends by 'head' px, text after
it starts at or after 'tail' px (layout simulated like ui_str).
English: work/translation/en/levelup.json. ↓ (0x8004C39C, the stats arrow) is kept.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'translation', 'en', 'levelup.json')
EXE_BASE = 0x80010000


def layout(text, glyphs):
    """[(x0, x1, char)] ink spans as ui_str places them (x1 = x0 + advance)."""
    out, x = [], 0
    for ch in text:
        if ch == '　':
            x = (x + 1) & ~1
            x += 12
            continue
        w = vwf.text_width(ch, glyphs)
        out.append((x, x + w, ch))
        x += w
    return out


def encode(text):
    return b''.join(b'\x81\x40' if ch == '　' else ch.encode('ascii') for ch in text)


def check(r, glyphs):
    spans = [s for s in layout(r['en'], glyphs) if s[2] != ' ']
    words, cur = [], [spans[0]]
    for a, b in zip(spans, spans[1:]):
        if b[0] - a[1] >= 8:           # a gap wider than one space ends the head
            words.append(cur); cur = []
        cur.append(b)
    words.append(cur)
    head_end = words[0][-1][1] - 1      # last ink column (advance includes 1 px gap)
    assert head_end <= r['head'], (r['en'], head_end, r['head'])
    if 'tail' in r:
        assert len(words) == 2, r['en']
        assert words[1][0][0] >= r['tail'], (r['en'], words[1][0][0], r['tail'])
        return '%s: head %d px, tail at %d' % (r['addr'], head_end, words[1][0][0])
    assert len(words) == 1, r['en']
    return '%s: %d px' % (r['addr'], head_end)


def patch(exe):
    exe = bytearray(exe)
    glyphs = vwf.load_font()
    rep = []
    for r in json.load(open(SRC, encoding='utf-8'))['rows']:
        b = encode(r['en'])
        assert len(b) < r['size'], (r['en'], len(b), r['size'])
        rep.append(check(r, glyphs))
        o = int(r['addr'], 16) - EXE_BASE + 0x800
        assert exe[o + r['size'] - 1] == 0 and exe[o] >= 0x81, r['addr']   # original SJIS, NUL-ended
        exe[o:o + r['size']] = b + b'\0' * (r['size'] - len(b))
    return bytes(exe), ['level-up windows: %d strings' % len(rep)]


if __name__ == '__main__':
    g = vwf.load_font()
    for r in json.load(open(SRC, encoding='utf-8'))['rows']:
        print(check(r, g), repr(r['en']))
    print(patch(open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read())[1])
