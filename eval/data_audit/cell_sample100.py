import json,re,random,bisect
from pathlib import Path
C=Path('/data/tmp/dx/data-audit-codex/corpus_v3')
docs=json.load(open(C/'docs.json'))['docs']
rows=[]
for d in sorted(docs):
    L=(C/f'{d}.md').read_text().split('\n')
    runs=json.load(open(C/f'{d}.md.pagemap.json'))['runs']
    starts=[r[0] for r in runs]
    for i,l in enumerate(L,1):
        if l.startswith('|') and not re.fullmatch(r'\|[\s|:-]+\|',l):
            # skip header row: next line is separator
            if i<len(L) and re.fullmatch(r'\|[\s|:-]+\|',L[i]): continue
            r=runs[bisect.bisect_right(starts,i)-1]
            rows.append(dict(doc=d,line=i,page=r[1],text=l))
random.seed(20261216)
by={}
for r in rows: by.setdefault(r['doc'],[]).append(r)
pick=[]
for d,v in sorted(by.items()): pick+=random.sample(v,min(2,len(v)))
rest=[r for r in rows if r not in pick]
pick+=random.sample(rest,100-len(pick))
pick.sort(key=lambda r:(r['doc'],r['line']))
json.dump(dict(total_rows=len(rows),sample=pick),open('cell_sample100_rows.json','w'),ensure_ascii=False,indent=1)
print(len(rows),len(by),len(pick))
for i,r in enumerate(pick):print(i,r['doc'],r['page'],r['line'],r['text'][:150])
