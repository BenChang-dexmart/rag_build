import sys, re, json, hashlib
import os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from siblib import pages, norm
exec(open(os.path.join(HERE,'items_sibling.py'),encoding='utf-8').read())
ED = re.compile(r'\[(中英版不一致|手冊不一致|手冊疑似錯誤|原印|判讀|依 )')
def light(s): return re.sub(r'\s+',' ',re.sub(r'<br\s*/?>',' ',s).replace('|',' ')).strip()
PC={}
def pg(d,p):
    if (d,p) not in PC: PC[(d,p)]=pages(d)[p]
    return PC[(d,p)]
def tok(v,s): return re.search(r'(?<![A-Za-z0-9])'+re.escape(v)+r'(?![A-Za-z0-9])',s) is not None
errs=[]
def quote(d,p,rx,n,iid,must=None):
    lines=pg(d,p).split('\n')
    hits=[i for i,l in enumerate(lines) if re.search(rx,l)]
    if len(hits)!=1: errs.append(f'{iid} {d} p{p} {rx!r}: {len(hits)} hits'); return None
    q=norm('\n'.join(lines[hits[0]:hits[0]+n]))
    m=ED.search(q)
    if m: q=q[:m.start()].rstrip()
    if len(q)>160:
        cut=q[:160]
        if must and must not in cut and must in q:
            i=q.index(must); cut=q[:max(160,i+len(must))]
        q=cut.rstrip()
    return q
out=[]
for k,it in enumerate(I,1):
    iid=f'ds2-{k:03d}'
    gold=[]
    for j,(d,p,rx,n) in enumerate(it['gold']):
        q=quote(d,p,rx,n,iid, it['answer_value'] if j==0 else None)
        if q is None: continue
        gold.append({'doc_id':d,'page':p,'quote':q})
    d,p,rx,n=it['trap']; tq=quote(d,p,rx,n,iid,it['trap_value'])
    if not gold or tq is None: continue
    trap={'doc_id':d,'page':p,'quote':tq}
    av,tv=it['answer_value'],it['trap_value']
    # checks
    for g in [*gold,trap]:
        P=pg(g['doc_id'],g['page'])
        if g['quote'] not in norm(P): errs.append(f'{iid} quote not in norm page {g}')
        if g['quote'] not in light(P) and g['quote'] not in re.sub(r'#+ ','',light(P)): errs.append(f'{iid} quote not in light page {g["doc_id"]} p{g["page"]}: {g["quote"][:60]}')
    g0=gold[0]
    if norm(pg(g0['doc_id'],g0['page'])).count(g0['quote'])!=1: errs.append(f'{iid} gold quote not unique on page')
    if g0['quote']==tq: errs.append(f'{iid} gold==trap')
    if not tok(av,g0['quote']): errs.append(f'{iid} answer {av!r} not in gold')
    if tok(av,tq): errs.append(f'{iid} answer {av!r} in trap')
    if not tok(tv,tq): errs.append(f'{iid} trap_value {tv!r} not in trap')
    if av==tv: errs.append(f'{iid} av==tv')
    out.append({'id':iid,'question':it['q'],'lang':it['lang'],'type':'fact','products':it['products'],
        'expected':it['expected'],'gold':gold,'trap':trap,'answer_value':av,'trap_value':tv,
        'expected_gate':'PASS','notes':it['notes']})
print('\n'.join(errs) or 'ALL CHECKS PASS', len(out))
if not errs:
    path=os.path.join(HERE,'dev_sibling.jsonl')
    with open(path,'w',encoding='utf-8') as f:
        for o in out: f.write(json.dumps(o,ensure_ascii=False)+'\n')
    print(hashlib.sha256(open(path,'rb').read()).hexdigest())
