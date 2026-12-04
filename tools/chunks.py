"""Chunk bookkeeping for the agent translation run (plan: work/translation/slices/plan.json).

    python tools/chunks.py status            done / pending chunks
    python tools/chunks.py merge <i> [...]   check + merge every part of chunk i
    python tools/chunks.py line <i> [...]    print the parts line for an agent prompt
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slice as sl   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(sl.SL, 'plan.json')
STATUS = os.path.join(sl.SL, 'plan_status.json')


def plan():
    return json.load(open(PLAN))


def status():
    return json.load(open(STATUS)) if os.path.exists(STATUS) else {}


def part_file(ev, start):
    for name in ('%s_%03d.json' % (ev, start), '%s_%d.json' % (ev, start)):
        p = os.path.join(sl.SL, name)
        if os.path.exists(p):
            return p
    return os.path.join(sl.SL, '%s_%03d.json' % (ev, start))


def merge(i):
    st = status()
    parts = plan()[i]
    probs = []
    for ev, start, n in parts:
        p = part_file(ev, start)
        if not os.path.exists(p):
            probs.append('%s missing' % os.path.basename(p))
            continue
        s = json.load(open(p, encoding='utf-8'))
        _, d = sl.load(ev)
        want = [r['id'] for r in d['rows'][start:start + n]]
        miss = [w for w in want if not s['rows'].get(w)]
        if miss:
            probs.append('%s: %d rows missing (%s...)' % (os.path.basename(p), len(miss), miss[0]))
        hard = [x for x in sl.check(p, quiet=True) if 'lines vs' not in x]
        probs += hard
    if probs:
        print('chunk %d NOT merged:' % i)
        for x in probs:
            print('  ', x)
        return False
    for ev, start, n in parts:
        sl.merge(part_file(ev, start))
    st[str(i)] = 'merged'
    json.dump(st, open(STATUS, 'w'), indent=0)
    print('chunk %d merged' % i)
    return True


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'status':
        st = status()
        pl = plan()
        done = [i for i in range(len(pl)) if st.get(str(i)) == 'merged']
        print('%d/%d chunks merged' % (len(done), len(pl)))
        print('pending:', [i for i in range(len(pl)) if i not in done])
    elif c == 'merge':
        for a in sys.argv[2:]:
            merge(int(a))
    elif c == 'line':
        for a in sys.argv[2:]:
            print(a, '; '.join('%s %d %d' % tuple(p) for p in plan()[int(a)]))
