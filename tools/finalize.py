"""Final text pass: re-merge every review file, then corpus-wide normalizations.
    python tools/finalize.py [--dry]"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slice as sl
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dry = '--dry' in sys.argv
if not dry:
    for p in sorted(glob.glob(os.path.join(sl.SL, 'EVENT*_rv.json'))):
        hard = [x for x in sl.check(p, quiet=True) if 'lines vs' not in x]
        if hard:
            print('SKIP', os.path.basename(p), hard[:1]); continue
        sl.merge(p)
g = json.load(open(os.path.join(ROOT, 'work', 'glossary', 'names.json'), encoding='utf-8'))
names = set()
for sec in ('speakers', 'units', 'terms'):
    for e in g[sec]:
        for w in re.findall(r"[A-Z][A-Za-z']+", e.get('en', '')):
            names.add(w)
names |= {'I', "I'm", "I'll", "I've", "I'd"}

def stutter(m):
    pre, word = m.group(1), m.group(2)
    if word in names or not word.lower().startswith(pre.lower()):
        return m.group(0)
    return pre + '-' + word[0].lower() + word[1:]

RULES = [
    (re.compile(r'Mr\. Katori'), 'Katori'),
    (re.compile(r"Legendra's Braves"), 'Braves of Legendra'),
    (re.compile(r'\b(\w+), shara\b'), r'\1-shara'),
    (re.compile(r'(?<=[^\s\n])\{F7\}(?=[A-Za-z])'), '{F7} '),
]
STUT = re.compile(r"\b([A-Z][a-z]{0,2})-([A-Z][A-Za-z']*)")
total = 0
for f in sorted(glob.glob(os.path.join(ROOT, 'work', 'translation', 'en', 'events', 'EVENT*.json'))):
    if f.endswith('.en.json'):
        continue
    d = json.load(open(f, encoding='utf-8')); ch = 0
    for r in d['rows']:
        en = r.get('en', '')
        new = en
        for rx, rep in RULES:
            new = rx.sub(rep, new)
        new = STUT.sub(stutter, new)
        if new != en:
            if total < 8:
                print(r['id'], repr(en[:50]), '->', repr(new[:50]))
            r['en'] = new; ch += 1; total += 1
    if ch and not dry:
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('%d rows normalized%s' % (total, ' (dry run)' if dry else ''))
