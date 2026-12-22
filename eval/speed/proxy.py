import re,json,statistics as st,sys
exec(open('rr.py').read().split("calls=pool.calls()")[0])
calls=pool.calls();stor=pool.stored()
pt={c:retrieve.prefix_text(b,b['text']) for c,b in by.items()}
K={'token':dt,'char':dc,'bytes':{c:len(t.encode()) for c,t in pt.items()},
 'rx':{c:len(re.findall(r"[A-Za-z]+|[^A-Za-z\s]",t)) for c,t in pt.items()}}
res={k:[] for k in K};inf=[]
for i,q in qs.items():
    if i not in stor: continue
    ql=ln(seg[1].format(query=q))+fixed
    pools=[pool.fused(q,f) for f in calls];F=set(pools[0]);rest=list(dict.fromkeys(c for p in pools[1:] for c in p if c not in F))
    it=lambda c,k:(K[k][c],min(2048,dt[c]+ql),c)
    a=padded([it(c,'char') for c in pools[0]],lambda x:x[0]);inf.append(a)
    for k in K: res[k].append(a+padded([it(c,k) for c in rest],lambda x:x[0]))
print('infer',st.mean(inf),{k:round(st.mean(v)) for k,v in res.items()})
print({k:max(v) for k,v in res.items()})
