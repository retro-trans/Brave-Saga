"""Unit status / unit list labels (and the other short lab-screen labels) in English (data only).

These SJIS strings live in the EXE pool 0x8019E000..0x8019F100 and are passed straight to the lab
printer 0x801C3E70 (checked by xref: `lui/addiu a0` + `jal 0x801C3E70`), which draws English
stored as ASCII pairs since 0.5.0 (docs/VWF.md "Lab printer"). So they are rewritten in place,
like tools/labexe.py: the encoded bytes + NUL NUL must fit the original string + its NUL NUL.

Encoding of 'en' (work/translation/en/labstatus.json):
  ASCII            -> pairs, odd runs padded with 0x7F (zero width)
  '|'              -> 81 8F (yen: line break +16 px)        '~' -> 81 96 (＊: line break +12 px)
  %s %d %D %p      -> 2-byte units (%p = +4 px)
  other characters -> their SJIS code (full-width space 　 = +12 px from a 4 px boundary,
                      dashes －, slash ／)
Layout model (lab printer + VWF hook): an English run advances by the proportional widths; the
next Japanese glyph starts at the next 4 px boundary and advances 12 px (digits 8); %p adds 4.
Each row may give 'limit' (px available before the next item drawn at a fixed x) and 'align'
(px where a following %d / dash group must start, as in the Japanese); both are checked.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'translation', 'en', 'labstatus.json')
EXE_BASE = 0x80010000
PAD = 0x7F
FORMATS = ('%s', '%d', '%D', '%p')


def encode(en):
    out = bytearray()
    run = bytearray()

    def flush():
        if len(run) % 2:
            run.append(PAD)
        out.extend(run)
        run.clear()

    i = 0
    while i < len(en):
        ch = en[i]
        if ch == '|':
            flush(); out += b'\x81\x8f'; i += 1
        elif ch == '~':
            flush(); out += b'\x81\x96'; i += 1
        elif en[i:i + 2] in FORMATS:
            flush(); out += en[i:i + 2].encode('ascii'); i += 2
        elif 0x20 <= ord(ch) < 0x7F:
            assert ch != '%', en
            run.append(ord(ch)); i += 1
        else:
            flush(); b = ch.encode('cp932'); assert len(b) == 2, ch; out += b; i += 1
    flush()
    return bytes(out)


def layout(en, glyphs):
    """[(line text, English text width px, x where the first value / dash glyph starts)].
    Full-width spaces and %p are spacing; %d %D %s and other SJIS glyphs are 'values'."""
    res = []
    for seg in en.replace('~', '|').split('|'):
        x = 0
        text_w = 0
        first = None
        ascii_run = False
        i = 0
        while i < len(seg):
            if seg[i:i + 2] == '%p':
                x += 4; i += 2; ascii_run = False; continue
            two = seg[i:i + 2] in ('%d', '%D', '%s')
            ch = seg[i]
            if not two and 0x20 <= ord(ch) < 0x7F:
                x += glyphs[ch][2]; ascii_run = True
                if first is None:
                    text_w = x
                i += 1; continue
            if ascii_run and x % 4:
                x += 4 - x % 4
            ascii_run = False
            if two or ch != '　':
                if first is None:
                    first = x
            x += 0 if two else 12
            i += 2 if two else 1
        res.append((seg, text_w, first))
    return res


def rows():
    return json.load(open(SRC, encoding='utf-8'))['rows']


def patch(exe):
    exe = bytearray(exe)
    glyphs = vwf.load_font()
    n = 0
    for r in rows():
        if not r.get('en'):
            continue
        addr = int(r['addr'], 16)
        assert addr % 2 == 0, r['addr']
        o = addr - EXE_BASE + 0x800
        size = exe.index(b'\0', o) - o
        assert size == r['size'], (r['addr'], size)
        b = encode(r['en'])
        assert len(b) <= size, (r['en'], len(b), size)
        jp = [len(x.replace('%p', '').replace('%d', '').replace('%s', '')) * 12
              for x in exe[o:o + size].decode('cp932').replace('＊', '￥').split('￥')]
        for k, (seg, w, first) in enumerate(layout(r['en'], glyphs)):
            lim = r.get('limit', jp[k] if k < len(jp) else 0)
            assert w <= lim, (r['en'], seg, w, lim)
            al = r.get('align')
            if al is not None and first is not None:
                assert first == al, (r['en'], seg, first, al)
        exe[o:o + size + 2] = b + b'\0' * (size + 2 - len(b))
        n += 1
    return bytes(exe), ['lab status / list labels: %d' % n]


if __name__ == '__main__':
    g = vwf.load_font()
    for r in rows():
        if r.get('en'):
            print(r['addr'], '%2d/%2d' % (len(encode(r['en'])), r['size']), layout(r['en'], g))
    print(patch(open(os.path.join(ROOT, 'work', 'source', 'disc', 'SLPS_017.56'), 'rb').read())[1])
