"""Sample pages with fixed seed 20261215; max 3 pages per doc-family; output sample_rowq.json / sample_list.json"""
import json, random, collections
SEED=20261215
def fam(d): return d.rsplit('-',1)[0] if d.endswith(('-en','-zh')) else d
for src,out,n in [('rowq_candidates.json','sample_rowq.json',48),('list_candidates.json','sample_list.json',36)]:
    rows=json.load(open(src))['rows']
    pages=sorted({(r['doc'],r['page']) for r in rows})
    rng=random.Random(SEED); rng.shuffle(pages)
    cnt=collections.Counter(); pick=[]
    for d,p in pages:
        if cnt[fam(d)]>=(4 if 'rowq' in src else 6): continue
        cnt[fam(d)]+=1; pick.append((d,p))
        if len(pick)==n: break
    json.dump(dict(seed=SEED,pages=[dict(doc=d,page=p,rows=[r['row'] for r in rows if r['doc']==d and r['page']==p]) for d,p in pick]),open(out,'w'),ensure_ascii=False,indent=1)
    print(out,len(pick))
