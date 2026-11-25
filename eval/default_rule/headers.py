"""預設有據 (2026-11-25): list the header cells of every table in corpus_v3/src/*.md that match a pattern, with counts and
the manuals that print them. mvp4.DEFAULT_COLUMNS was chosen from:
python3 eval/default_rule/headers.py '預設|预设|出廠|出厂|初始|初值|默認|默认|缺省|default|factory|initial|init|reset'"""
import re, glob, collections, json, sys
sep = re.compile(r"^\|[\s:\-|]+\|\s*$")
cells = collections.Counter(); where = collections.defaultdict(set)
for f in sorted(glob.glob('/data/Dexmart/rag/corpus_v3/src/*.md')):
    L = open(f, encoding='utf-8').read().split('\n')
    for i in range(len(L)-1):
        if L[i].startswith('|') and sep.match(L[i+1]):
            for c in L[i].strip().strip('|').split('|'):
                c = ' '.join(c.split())
                cells[c] += 1; where[c].add(f.split('/')[-1][:-3])
pat = re.compile(sys.argv[1], re.I)
print('header cells total', len(cells), sum(cells.values()))
for c, n in cells.most_common():
    if pat.search(c): print(n, repr(c[:100]), sorted(where[c])[:6])
