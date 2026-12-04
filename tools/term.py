"""Add glossary terms: python tools/term.py "ja=en=note" ["ja=en=note" ...]  (skips existing ja)"""
import json, os, sys
P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'glossary', 'names.json')
g = json.load(open(P, encoding='utf-8'))
have = {t['ja'] for t in g['terms']}
n = 0
for a in sys.argv[1:]:
    ja, en, note = (a.split('=', 2) + [''])[:3]
    if ja not in have:
        g['terms'].append({'ja': ja, 'en': en, 'note': note}); have.add(ja); n += 1
json.dump(g, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('%d terms added (%d total)' % (n, len(g['terms'])))
