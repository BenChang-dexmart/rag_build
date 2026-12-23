import random,copy,statistics as st,sys
from sim import *
W=work()
def sc(ret=1,rs1=None,pf=1,dec=1,f=None):
    o=[]
    for w in W:
        w=dict(w);s=w['id'] in S1
        w['ret']*=(rs1 if (s and rs1 is not None) else ret);w['pf']*=pf;w['cpf']*=pf;w['dec']*=dec;w['cdec']*=dec
        if w['ret']<=.2: w['ret']=0
        if w['pf']==0:w['pf']=.001
        if w['cpf']==0 and w['cdec']>0:w['cpf']=.001
        o.append(w)
    return o
def run(l,ww,users=4,conc=4,**k):
    r=sim(ww,users,conc,.5,.05,.05,**k)
    ps=[]
    for s in range(12):
        x=ww[:];random.Random(s).shuffle(x);q=sim(x,users,conc,.5,.05,.05,dt=.05,**k);ps.append((q['p95'],q['p50'],q['mean']))
    u=sim(ww,1,1,.5,.05,.05,dt=.05)
    print(f"{l:44s} u1 p95 {u['p95']:5.1f} | u4 p50 {r['p50']:5.1f} p95 {r['p95']:5.1f} max {r['max']:5.1f} | 12 orders p95 {min(p[0] for p in ps):.1f}-{st.median(p[0] for p in ps):.1f}-{max(p[0] for p in ps):.1f}")
if __name__=='__main__':
    run('base',sc())
    run('S1 rerank x0.8',sc(rs1=.8));run('S1 rerank x0.5',sc(rs1=.5));run('S1 rerank ->2.3s',sc(rs1=.175))
    run('all retrieval 0',sc(ret=0,rs1=0))
    run('prefill x0.8',sc(pf=.8));run('prefill x0.5',sc(pf=.5));run('prefill 0',sc(pf=0))
    run('retrieval 0 + prefill 0',sc(ret=0,rs1=0,pf=0))
    run('decode x0.84',sc(dec=.84));run('decode x0.6',sc(dec=.6));run('decode x0.5',sc(dec=.5))
    run('ret x.7 dec x.5',sc(ret=.8,rs1=.7,dec=.5))
    run('ret x.5 pf x.5 dec x.5',sc(.5,.5,.5,.5))
    run('ret 0 pf.5 dec .5',sc(0,0,.5,.5))
    for c in(1,2,3): run(f'base conc {c}',sc(),conc=c)
    run('2 users',sc(),users=2,conc=4)
    run('3 users',sc(),users=3,conc=4)
