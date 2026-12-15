"""Build rowq_candidates.json (marker rows) and list_candidates.json (entry/pin/model tables). Seed 20261215."""
import re, json, glob, os
SRC='/data/Dexmart/rag/corpus_v3/src'
MARK=re.compile(r'reserved|保留|not supported|不支援|not applicable|不適用|\bN/?A\b',re.I)
def pages(path):
    t=open(path,encoding='utf-8').read()
    parts=re.split(r'<!-- page (\d+) -->',t)
    return {int(parts[i]):parts[i+1] for i in range(1,len(parts),2)}
row,lst=[],[]
for p in sorted(glob.glob(SRC+'/*.md')):
    d=os.path.basename(p)[:-3]
    for pg,txt in pages(p).items():
        lines=txt.split('\n')
        for i,l in enumerate(lines):
            if l.startswith('|') and MARK.search(l) and not re.match(r'^\|[-: |]+\|$',l):
                row.append(dict(doc=d,page=pg,line=i,row=l.strip()[:300]))
            if re.search(r'Number of Entries|number of sub|項目數量|^\|\s*(\S+ )?Pin\s*\||^\|\s*(Connector|Terminal)[^|]*\|\s*Pin|Model Code|型號|Model Name|Ordering|訂購|Part Number',l,re.I) and l.startswith('|'):
                lst.append(dict(doc=d,page=pg,line=i,row=l.strip()[:300]))
json.dump(dict(marker_regex=MARK.pattern,rows=row),open('rowq_candidates.json','w'),ensure_ascii=False,indent=1)
json.dump(dict(rows=lst),open('list_candidates.json','w'),ensure_ascii=False,indent=1)
print(len(row),len(lst))
