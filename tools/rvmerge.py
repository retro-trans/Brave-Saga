"""Merge every finished EVENTnnn_rv.json review file once (status in slices/rv_merged.json)."""
import json, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slice as sl
st = os.path.join(sl.SL, 'rv_merged.json')
done = set(json.load(open(st))) if os.path.exists(st) else set()
n = 0
for p in sorted(glob.glob(os.path.join(sl.SL, 'EVENT*_rv.json'))):
    b = os.path.basename(p)
    if b in done:
        continue
    try:
        hard = [x for x in sl.check(p, quiet=True) if 'lines vs' not in x]
    except ValueError:
        print('busy', b); continue
    if hard:
        print('SKIP', b, hard[:2]); continue
    sl.merge(p); done.add(b); n += 1
json.dump(sorted(done), open(st, 'w'))
print('%d new review files merged (%d total)' % (n, len(done)))
