"""LABO.BIN/LABOTXT.TXT builder: inserts work/translation/en/labotxt.json (lab and tutorial text).

LABOTXT.TXT is a CRLF text file (916 lines + a final "%%" line). At load (0x801C3240) the
game scans it in 2-byte steps, turns every CRLF into NUL NUL and builds a table of line
pointers, so lines may change length freely; only the LINE COUNT/ORDER is fixed and every
line must have an EVEN byte length. The text is drawn by the LABO printer 0x801C3E70,
which reads 2-byte units; with the lab VWF hook (tools/vwf.py, LAB_ASM) a unit whose first
byte is 0x20..0x7F is a pair of English letters drawn with the proportional Latin font.

Encoding of a translated line (every unit 2 bytes, at an even offset):
  English text    -> ASCII pairs; an odd run is padded with 0x7F (zero-width, not drawn)
  '\\'             -> 81 8F (the original yen line break, +16 px)
  %s %d %D %p     -> kept as 2-byte units (the printer only sees '%' at an even offset)
Rows without an English text, the character grid / spare rows 171..254 and the "%%" end
marker are kept byte for byte.

    python tools/menutext.py check            width report (lists, help pages, messages)
    python tools/menutext.py build <out.TXT>  write the patched LABOTXT.TXT

Library use (build.py):  data = patch_labotxt(data)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vwf   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'source', 'grp', 'LABO', 'LABOTXT.TXT')
JSON = os.path.join(ROOT, 'work', 'translation', 'en', 'labotxt.json')
LINE_COUNT = 917          # 916 CRLF-terminated lines + the empty rest after "%%\r\n"
KEEP = set(range(171, 255)) | {915, 916}     # kanji grid / spare rows, "%%" end marker
PAD = 0x7F
YEN = b'\x81\x8f'
FORMATS = ('%s', '%d', '%D', '%p')
TYPEWRITER_MAX_UNITS = 255   # 0x801C71BF (byte) counts units in typewriter mode
RESWEAK = range(660, 915)    # copied with memcpy(22) at 0x801AF9E4: keep <= 20 bytes (+ NUL NUL)
ROOM_NAMES = range(0, 28, 2)
ROOM_NAME_WIDTH = 88         # room box is 100 px wide, with text starting at x=8

# (first, last, kind, limit px) — limits from docs/MENUS.md; None = compare with the Japanese
GROUPS = [
    (0, 29, 'lab rooms / room help', None),
    (30, 61, 'item names', 135),
    (62, 93, 'item effects', None),
    (94, 144, 'scenario titles', 135),
    (145, 170, 'lab messages', None),
    (255, 293, 'tutorial lists', 135),
    (294, 331, 'tutorial help pages', 250),
    (332, 659, 'attribute names', None),
    (660, 914, 'resist / weak lines', None),
]


def encode(en):
    """English line (with '\\' = line break) -> LABOTXT bytes (even length)."""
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
        if ch == '\\':
            flush()
            out += YEN
            i += 1
        elif en[i:i + 2] in FORMATS:
            flush()
            out += en[i:i + 2].encode('ascii')
            i += 2
        else:
            c = ord(ch)
            if not 0x20 <= c < 0x7F:
                raise ValueError('non-ASCII %r in %r' % (ch, en))
            if ch == '%':
                raise ValueError('stray %% in %r' % en)
            run.append(c)
            i += 1
    flush()
    assert len(out) % 2 == 0
    return bytes(out)


def split_lines(data):
    lines = data.split(b'\r\n')
    if len(lines) != LINE_COUNT:
        raise ValueError('LABOTXT.TXT: expected %d lines, got %d' % (LINE_COUNT, len(lines)))
    return lines


def load_rows(path=JSON):
    return {r['id']: r for r in json.load(open(path, encoding='utf-8'))['rows']}


def patch_labotxt(data, rows=None):
    """Original LABOTXT.TXT bytes -> bytes with every translated row inserted."""
    rows = rows or load_rows()
    lines = split_lines(data)
    orig = list(lines)
    glyphs = vwf.load_font()
    for i in range(LINE_COUNT):
        r = rows.get(i)
        if i in KEEP or not r or not r.get('en'):
            continue
        if i in ROOM_NAMES and vwf.text_width(r['en'], glyphs) > ROOM_NAME_WIDTH:
            raise ValueError(f'Room name on row {i} exceeds {ROOM_NAME_WIDTH} px')
        b = encode(r['en'])
        if len(b) // 2 > TYPEWRITER_MAX_UNITS:
            raise ValueError('line %d: %d units > %d' % (i, len(b) // 2, TYPEWRITER_MAX_UNITS))
        if i in RESWEAK and len(b) > 20:
            raise ValueError('line %d: %d bytes > 20 (copied with a 22-byte memcpy)' % (i, len(b)))
        lines[i] = b
    assert all(lines[i] == orig[i] for i in KEEP)
    assert all(len(x) % 2 == 0 for x in lines)
    out = b'\r\n'.join(lines)
    assert len(out.split(b'\r\n')) == LINE_COUNT
    return out


def report(rows=None):
    """Width check: [(line, kind, segment, px, limit)] for every segment over its limit."""
    rows = rows or load_rows()
    glyphs = vwf.load_font()
    lines = split_lines(open(SRC, 'rb').read())
    over = []
    for first, last, kind, limit in GROUPS:
        for i in range(first, last + 1):
            r = rows.get(i)
            if i in KEEP or not r or not r.get('en'):
                continue
            jsegs = lines[i].decode('cp932', 'replace').split('￥')
            for k, seg in enumerate(r['en'].split('\\')):
                seg_plain = seg.replace('%s', 'XXXXXXXXXX').replace('%d', '0000')
                px = vwf.text_width(seg_plain, glyphs)
                lim = limit if limit else (len(jsegs[k]) * 12 if k < len(jsegs) else 0)
                if px > lim:
                    over.append((i, kind, seg, px, lim))
    return over


def main():
    op = sys.argv[1] if len(sys.argv) > 1 else ''
    data = open(SRC, 'rb').read()
    new = patch_labotxt(data)
    if op == 'check':
        for i, kind, seg, px, lim in report():
            print('line %3d %-22s %3d px > %3d  %s' % (i, kind, px, lim, seg))
        print('file %d -> %d bytes' % (len(data), len(new)))
    elif op == 'build':
        dst = sys.argv[2]
        if os.path.abspath(dst) == os.path.abspath(SRC):
            raise SystemExit('refusing to overwrite the source file')
        open(dst, 'wb').write(new)
        print('wrote', dst, len(new))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
