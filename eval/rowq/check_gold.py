"""Verify every gold quote regex matches on its page in corpus_v3/src (re.M). Usage: python3 check_gold.py [files...]"""
import sys,re,json,glob,os
SRC='/data/Dexmart/rag/corpus_v3/src'
cache={}
def page(doc,p):
    if doc not in cache:
        t=open(f'{SRC}/{doc}.md',encoding='utf-8').read(); parts=re.split(r'<!-- page (\d+) -->',t)
        cache[doc]={int(parts[i]):parts[i+1] for i in range(1,len(parts),2)}
    return cache[doc].get(p)
here=os.path.dirname(os.path.abspath(__file__))
files=sys.argv[1:] or [f'{here}/dev_rowq.jsonl',f'{here}/dev_list.jsonl']
bad=tot=0
for fn in files:
    n=0
    for line in open(fn,encoding='utf-8'):
        r=json.loads(line); n+=1
        assert r['gold'],r['id']
        for g in r['gold']:
            tot+=1; t=page(g['doc_id'],g['page'])
            ok=t is not None and re.search(g['regex'],t,re.M) is not None
            if ok and g.get('quote') and g['quote'] not in t: ok=False
            if not ok: bad+=1; print('FAIL',r['id'],g['doc_id'],g['page'],g['regex'][:80])
    print(os.path.basename(fn),n,'items')
print('gold quotes checked:',tot,'failed:',bad)
sys.exit(1 if bad else 0)
