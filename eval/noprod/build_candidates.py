"""Compute unique / shared-different ids. Verified against corpus_v3/src text scan."""
import json,re,collections,glob,os
R='/data/Dexmart/rag'
rows=[json.loads(l) for l in open(R+'/index/lookup_v3.jsonl')]
ID=re.compile(r'(?<![\d-])\d\d-\d\d(?![\d-])|(?<![0-9A-Za-z])[0-9A-F]{4}h(?![0-9A-Za-z])')
def prod(doc): return doc.split('-')[0]
# text scan: id -> products whose src mentions it
mention=collections.defaultdict(set)
for f in glob.glob(R+'/corpus_v3/src/*.md'):
    d=os.path.basename(f)[:-3]
    for m in ID.findall(open(f,encoding='utf8').read()): mention[m.lower()].add(prod(d))
# lookup: id -> product -> rows (table kind, id in key, parameter-like rows)
tab=collections.defaultdict(lambda: collections.defaultdict(list))
for r in rows:
    if r['kind']!='table': continue
    for k in r['key']:
        if ID.fullmatch(k): tab[k.lower()][prod(r['doc_id'])].append(r)
def sig(rs):  # name+content signature (first doc rows, ignoring lang)
    return rs
uniq={};shared={}
for i,pm in tab.items():
    ps=set(pm)
    if len(ps)==1 and mention[i]==ps: uniq[i]={'product':list(ps)[0],'rows':[(r['doc_id'],r['page'],r['row']) for rs in pm.values() for r in rs]}
    elif len(ps)>=2: shared[i]={p:[(r['doc_id'],r['page'],r['row']) for r in rs] for p,rs in pm.items()}
json.dump(uniq,open('cand_unique.json','w'),ensure_ascii=False,indent=1)
json.dump(shared,open('cand_shared.json','w'),ensure_ascii=False,indent=1)
print(len(uniq),len(shared),collections.Counter(v['product'] for v in uniq.values()))
