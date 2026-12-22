from scen import *
for u,c,obs in((1,4,'8.4/28.4/39.3 (c4_u1)'),(4,4,'22.0/67.0/110.9'),(8,4,'49.4/76.0/136.9'),(4,1,'34.7/66.4/69.3')):
    r=sim(W,u,c,.5,.05,.05);print(u,c,'sim',round(r['p50'],1),round(r['p95'],1),round(r['max'],1),'span',round(r['span']),'obs',obs)
import collections
r=sim(W,4,4,.5,.05,.05)
print('GPU solo seconds per q: R',sum(w['ret'] for w in W)/44,'P',sum(w['pf']+w['cpf'] for w in W)/44,'D',sum(w['dec']+w['cdec'] for w in W)/44)
for i in ('dsc-014','dn-016','np-020','np-005','np-010'):
    w=next(x for x in W if x['id']==i);print(i,{k:round(v,1) for k,v in w.items() if k!='id'},'sim4',round(r['wall'][i],1),{k:round(v,1) for k,v in r['bd'][i].items()})
# without S1
X=[w for w in W if w['id'] not in S1]
def q(l,x,u=4):
    ps=[]
    for s in range(12):
        y=x[:];random.Random(s).shuffle(y);ps.append(sim(y,u,4,.5,.05,.05,dt=.05)['p95'])
    print(l,min(ps),st.median(ps),max(ps))
q('no S1 p95',X);Y=[w for w in sc(1,1,1,1/1.9) if w['id'] not in S1];q('no S1 + dec/1.9',Y)
Z=sc(.0,.0,1,1/1.9);q('ret0 dec1.9',Z)
q('2 users/host merge+dec1.9',sc(1,.63,1,1/1.9),2);q('2 users merge',sc(1,.63),2)
q('merge',sc(1,.63));q('merge+dec1.9',sc(1,.63,1,1/1.9));q('merge+dec1.6',sc(1,.63,1,1/1.6));q('merge+dec1.9+out.84',sc(1,.63,1,.84/1.9))
