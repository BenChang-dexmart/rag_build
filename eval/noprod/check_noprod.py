"""Verify every gold quote regex matches on its page in corpus_v3/src, plus structure rules."""
import json,re,sys,collections
SRC='/data/Dexmart/rag/corpus_v3/src/'
cache={}
def page(doc,p):
    if doc not in cache:
        parts=re.split(r'<!-- page (\d+) -->',open(SRC+doc+'.md',encoding='utf8').read())
        cache[doc]={int(parts[i]):parts[i+1] for i in range(1,len(parts),2)}
    return cache[doc].get(p,'')
items=[json.loads(l) for l in open('/data/Dexmart/rag/eval/noprod/dev_noprod.jsonl')]
bad=0
LEAK=re.compile(r'\b(DEV|BVP|EV|LC1|M1|M2|AFS|RMS1|OMS1|OMS2|OMX|OMJ1E|EVDR|BVP\w*)\b|DEV-|-N0',re.I)
for it in items:
    for g in it['gold']:
        n=len(re.findall(g['quote'],page(g['doc_id'],g['page'])))
        if n<1: bad+=1; print('FAIL quote',it['id'],g)
    if LEAK.search(it['question']): bad+=1; print('FAIL leak',it['id'],it['question'])
    if it['type']=='control' and len(set(it['products']))<2: bad+=1; print('FAIL control products',it['id'])
    if it['type']=='unique' and len(it['products'])!=1: bad+=1; print('FAIL unique products',it['id'])
c=collections.Counter((i['type'],i['lang']) for i in items)
print(len(items),dict(c),'gold quotes',sum(len(i['gold']) for i in items),'FAILS',bad)
sys.exit(1 if bad else 0)
