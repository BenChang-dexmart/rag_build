import json,statistics as st,numpy as np
from tok import *
P=[json.loads(l) for l in open('p_eng3156.jsonl')]
D=[]
for p in P:
    p['pt']=n(chat(p['fact'])) if p['fact'] else 0; p['ot']=n(p['raw']) if p['raw'] else 0
    p['ct']=n(chat(p['ctl'])) if p.get('ctl') else 0; p['co']=n(json.dumps(p['flow'],ensure_ascii=False,indent=1)) if p.get('flow') else 0
def fit(X,y,l):
    X=np.array(X,float);y=np.array(y,float);b,*_=np.linalg.lstsq(X,y,rcond=None);r=y-X@b
    print(l,b,'per ktok; resid med',np.median(abs(r)),'max',abs(r).max(),'R2',1-(r@r)/((y-y.mean())@(y-y.mean())));return b
A=[p for p in P if p['raw']]
fit([[1,p['pt']/1000,p['ot']/1000] for p in A],[p['fact_t']['llm_s'] for p in A],'fact llm: const, prefill, out')
b=fit([[p['pt']/1000,p['ot']/1000] for p in A],[p['fact_t']['llm_s'] for p in A],'no const')
C=[p for p in P if p.get('ctl') and p['timings'].get('controller_s')]
fit([[1,p['ct']/1000,p['co']/1000] for p in C],[p['timings']['controller_s'] for p in C],'ctl')
print('prefill s',st.mean(p['pt']/1000*b[0] for p in A),'gen s',st.mean(p['ot']/1000*b[1] for p in A))
# quad
fit([[1,p['pt']/1000,(p['pt']/1000)**2,p['ot']/1000] for p in A],[p['fact_t']['llm_s'] for p in A],'quad')
json.dump([{k:p.get(k) for k in('id','set','pt','ot','ct','co','timings','fact_t','s1','gate','calls')} for p in P],open('tokens.json','w'))
# whitespace
def comp(s):
    try:return json.dumps(json.loads(s),ensure_ascii=False)
    except Exception:return s
def comp2(s):
    try:return json.dumps(json.loads(s),ensure_ascii=False,separators=(',',':'))
    except Exception:return s
print('out',sum(p['ot'] for p in A),'one-line',sum(n(comp(p['raw'])) for p in A),'compact',sum(n(comp2(p['raw'])) for p in A))
s=[p for p in A if p['s1']];print('S1 out',[p['ot'] for p in s],[n(comp2(p['raw'])) for p in s])
