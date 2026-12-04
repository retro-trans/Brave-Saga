"""Translation slices for agents (80 consecutive rows of one event file).

    python tools/slice.py show  EVENT001 0 80 [ctx]   -> work/translation/slices/EVENT001_000.src.txt
                                                       (rows with ids, speaker (EN), Japanese; ctx rows
                                                        of context before/after, marked '~')
    python tools/slice.py check work/translation/slices/EVENT001_000.json
    python tools/slice.py merge work/translation/slices/EVENT001_000.json

Slice result file (written by the translating agent), UTF-8 JSON:
    {"rows": {"EVENT001:0038": "English line 1\\nline 2", ...},
     "notes": {"EVENT001:0038": "decision / uncertainty"}}
check: every id in range present, one '\\n'-separated line per original line or fewer
(narration 'head' rows keep line 1 as the box's first line), ASCII only, each line
<= window width, no more than 3 text lines, glossary names in speaker slots untouched.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script   # noqa: E402
import vwf      # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SL = os.path.join(ROOT, 'work', 'translation', 'slices')


def load(ev):
    p = os.path.join(script.TR, ev + '.json')
    return p, json.load(open(p, encoding='utf-8'))


def show(ev, start, count, ctx=8):
    _, d = load(ev)
    rows = d['rows']
    nm = script.names()
    os.makedirs(SL, exist_ok=True)
    out = []
    lo, hi = max(0, start - ctx), min(len(rows), start + count + ctx)
    for i in range(lo, hi):
        r = rows[i]
        mark = '~' if (i < start or i >= start + count) else ' '
        sp = r['speaker']
        spk = (nm.get(sp) or sp) if sp else ('(narration head)' if r.get('head') else '(no name)')
        out.append('%s %4d %s  [%s]' % (mark, i, r['id'], spk))
        for ln in r['ja'].split('\n'):
            out.append('        ja| ' + ln)
        if r.get('en'):
            for ln in r['en'].split('\n'):
                out.append('        en| ' + ln)
    p = os.path.join(SL, '%s_%03d.src.txt' % (ev, start))
    open(p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(p, '%d rows (+context)' % min(count, len(rows) - start))


def check(path, quiet=False):
    s = json.load(open(path, encoding='utf-8'))
    ev = os.path.basename(path).split('_')[0]
    _, d = load(ev)
    byid = {r['id']: r for r in d['rows']}
    g = vwf.load_font()
    probs = []
    for rid, en in s['rows'].items():
        r = byid.get(rid)
        if r is None:
            probs.append('%s: unknown id' % rid)
            continue
        if not en:
            continue
        try:
            script.enc_en(en.replace('\n', ' '))
        except Exception as e:
            probs.append('%s: not encodable (%s)' % (rid, e))
            continue
        rr = dict(r, en=en)
        for p in script.fit_problems(rr, g):
            probs.append('%s: %s' % (rid, p))
        if en.count('\n') != r['ja'].count('\n'):
            probs.append('%s: %d lines vs %d in Japanese (allowed if it fits; check)' % (
                rid, en.count('\n') + 1, r['ja'].count('\n') + 1))
    if not quiet:
        print('%d rows, %d problems' % (len(s['rows']), len(probs)))
        for p in probs:
            print(' ', p)
    return probs


def merge(path):
    s = json.load(open(path, encoding='utf-8'))
    ev = os.path.basename(path).split('_')[0]
    p, d = load(ev)
    n = 0
    for r in d['rows']:
        if r['id'] in s['rows'] and s['rows'][r['id']]:
            r['en'] = s['rows'][r['id']]
            if s.get('notes', {}).get(r['id']):
                r['note'] = s['notes'][r['id']]
            n += 1
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('merged %d rows into %s' % (n, p))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'show':
        show(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 8)
    elif c == 'check':
        check(sys.argv[2])
    elif c == 'merge':
        merge(sys.argv[2])
