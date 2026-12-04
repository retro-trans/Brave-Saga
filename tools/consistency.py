"""Unify identical lines: rows with the same speaker and the same Japanese text get the
English of their first occurrence (story order = file order). Short lines (< MIN chars of
Japanese) are left alone so interjections keep natural variety.
    python tools/consistency.py            dry run: list groups that differ
    python tools/consistency.py --apply
"""
import glob, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR = os.path.join(ROOT, 'work', 'translation', 'en', 'events')
MIN = 8
files = sorted(f for f in glob.glob(os.path.join(TR, 'EVENT*.json')) if not f.endswith('.en.json'))
data = {f: json.load(open(f, encoding='utf-8')) for f in files}
first = {}
changes = []
for f in files:
    for r in data[f]['rows']:
        if not r.get('en') or len(r['ja'].replace('\n', '')) < MIN:
            continue
        k = (r['speaker'], r['ja'])
        if k not in first:
            first[k] = r
        elif r['en'] != first[k]['en']:
            changes.append((f, r, first[k]))
print('%d rows differ from their first identical occurrence' % len(changes))
for f, r, src in changes[:15]:
    print(' ', r['id'], '<-', src['id'], '|', r['en'].replace('\n', ' / ')[:60], '=>', src['en'].replace('\n', ' / ')[:60])
if '--apply' in sys.argv:
    touched = set()
    for f, r, src in changes:
        r['en'] = src['en']
        r['note'] = (r.get('note', '') + ' [unified with %s]' % src['id']).strip()
        touched.add(f)
    for f in touched:
        json.dump(data[f], open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('applied to %d files' % len(touched))
