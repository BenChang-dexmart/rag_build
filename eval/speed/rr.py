import os,sys,json,time,statistics as st,glob
os.environ.update({"DEXRAG_MVP":"3","DEXRAG_TWIN":"0","DEXRAG_ROUTE":"rule","HF_HUB_OFFLINE":"1"})
T='/data/tmp/dx/sys1/tmp-speed/';S='/data/tmp/dx/v1fast/eval/v1fast'
sys.path[:0]=['/data/tmp/dx/sys1/speed',S];os.chdir('/data/tmp/dx/sys1/speed')
import pool,retrieve,embed,gpu,infer_scope
from pathlib import Path
from tokenizers import Tokenizer
tok=Tokenizer.from_file(glob.glob('/data/hf-cache/hub/models--mixedbread-ai--mxbai-rerank-large-v2/snapshots/*/tokenizer.json')[0])
seg=embed.CAUSAL['mxbai-rr-large']['segments']
ln=lambda s:len(tok.encode(s,add_special_tokens=False).ids)
fixed=sum(ln(s) for i,s in enumerate(seg) if i not in(1,3))
qs,_,_=pool.tables();_,_,by=pool.engine()
dt={c:ln(seg[3].format(doc=retrieve.prefix_text(b,b['text']))) for c,b in by.items()}
dc={c:len(retrieve.prefix_text(b,b['text'])) for c,b in by.items()}
print('doc tokens mean',st.mean(dt.values()),'max',max(dt.values()),'over 2048',sum(v+fixed+30>2048 for v in dt.values()),'fixed',fixed)
def padded(L,key,b=16):
    o=sorted(L,key=key);return sum(max(x[1] for x in o[s:s+b])*len(o[s:s+b]) for s in range(0,len(o),b))
calls=pool.calls();stor=pool.stored()
tot=dict(cut=[],m_char=[],m_only=[],pairs=[],uniq=[],real=[],now=[],tl=[],uq=[],merge=[],b8=[],b32=[],m_b8=[],shared=[])
rows={}
for i,q in qs.items():
    if i not in stor: continue
    ql=ln(seg[1].format(query=q))+fixed
    pools=[pool.fused(q,f) for f in calls]
    item=lambda c:(dc[c],min(2048,dt[c]+ql),c)
    now=sum(padded([item(c) for c in p],lambda x:x[0]) for p in pools)
    tl=sum(padded([item(c) for c in p],lambda x:x[1]) for p in pools)
    seen=set();uq=0
    for p in pools:
        new=[c for c in p if c not in seen];seen|=set(new);uq+=padded([item(c) for c in new],lambda x:x[0]) if new else 0
    first=pools[0];rest=[c for c in seen if c not in set(first)]
    mg=padded([item(c) for c in first],lambda x:x[1])+padded([item(c) for c in rest],lambda x:x[1])
    m8=padded([item(c) for c in first],lambda x:x[1],8)+padded([item(c) for c in rest],lambda x:x[1],8)
    srest=sorted((item(c) for c in rest),key=lambda x:x[0])
    mc=padded([item(c) for c in first],lambda x:x[0])+padded(srest,lambda x:x[0])
    allp=[item(c) for p in pools[1:] for c in p]
    v=dict(cut=sum(dt[c]+ql>2048 for p in pools for c in p),m_char=mc,m_only=padded([item(c) for c in first],lambda x:x[0])+padded(allp,lambda x:x[0]),pairs=sum(map(len,pools)),uniq=len(seen),real=sum(item(c)[1] for p in pools for c in p),now=now,tl=tl,uq=uq,merge=mg,m_b8=m8,shared=ql*sum(map(len,pools)),
      b8=sum(padded([item(c) for c in p],lambda x:x[0],8) for p in pools),b32=0)
    rows[i]=v
    for k in v: tot[k].append(v[k])
print(len(rows),{k:round(st.mean(v)) for k,v in tot.items()})
print('uniq range',min(tot['uniq']),max(tot['uniq']))
json.dump({'rows':rows,'dt':dt,'dc':dc,'fixed':fixed},open(T+'rr.json','w'))
