"""Closed-loop simulation of run-3156e30's c4_u4 / c4_u8: one GPU shared by the reranker (one search at a time, the engine's
lock) and vLLM (prefill one prompt at a time and it holds up decoding; decoding batched). Work per question = the
single-user run's own times (c4_u1) split by the fitted rates."""
import json,itertools,statistics as st,collections
G=json.load(open('groups.json')); K={k['id']:k for k in json.load(open('tokens.json'))}
PF,DEC=0.319/1000,0.02434
def pct(v,p):
    v=sorted(v);return v[min(len(v)-1,max(0,round(p*len(v)+.5)-1))]
S1={'dsc-014','dn-016','np-020'}
def work():
    out=[]
    for r in G['c4_u1']:
        k=K[r['id']];t=r['t']
        ret=t.get('retrieval_s') or 0; llm=t.get('llm_s') or 0; ctl=t.get('controller_s') or 0
        pf=min(k['pt']*PF,llm); dec=llm-pf
        cpf=min(ctl,.15); 
        out.append(dict(id=r['id'],ret=ret,n=12 if r['id'] in S1 else 1,pf=pf,dec=dec,cpf=cpf,cdec=ctl-cpf))
    return out
def sim(W,users,conc,a=.5,b=.05,leak=.05,fifo=True,cpu=0.0,dt=.02,pol='fifo'):
    # stages: list of (kind, amount)
    todo=collections.deque(W);t=0;act=[];wall={};bd={}
    def start(w):
        s=[]
        if w['ret']>.2:
            for _ in range(w['n']): s.append(['R',w['ret']/w['n']])
        if w['pf']>0: s+= [['P',w['pf']],['D',w['dec']]]
        if w['cpf']>0: s+= [['P',w['cpf']],['D',w['cdec']]]
        return {'w':w,'s':s,'t0':t,'q':t,'run':False,'bd':collections.Counter()}
    waiting=[]
    for _ in range(users):
        if todo: waiting.append(start(todo.popleft()))
    while act or waiting:
        while len(act)<conc and waiting:
            j=waiting.pop(0);j['q']=t;act.append(j);j['bd']['Q']=t-j['t0']
        R=[j for j in act if j['s'][0][0]=='R'];P=[j for j in act if j['s'][0][0]=='P'];D=[j for j in act if j['s'][0][0]=='D']
        vl=bool(P or D);sr=(1-a) if R and vl else 1;sv=a if R and vl else 1
        if R:
            h=next((j for j in R if j['run']),None) or (min(R,key=lambda j:(j['q'])))
            h['run']=True;h['s'][0][1]-=dt*sr
        if P:
            h=next((j for j in P if j['run']),None) or min(P,key=lambda j:j['q']);h['run']=True;h['s'][0][1]-=dt*sv
        for j in D: j['s'][0][1]-=dt*sv/(1+b*(len(D)-1))*(leak if P else 1)
        t+=dt
        for j in list(act):
            j['bd'][j['s'][0][0]]+=dt
            if j['s'][0][1]<=0:
                j['s'].pop(0);j['run']=False;j['q']=t
                if not j['s']:
                    act.remove(j);wall[j['w']['id']]=t-j['t0'];bd[j['w']['id']]=j['bd']
                    if todo: waiting.append(start(todo.popleft()))
    v=list(wall.values())
    return dict(span=t,mean=st.mean(v),p50=pct(v,.5),p95=pct(v,.95),max=max(v),wall=wall,bd=bd)
def show(l,r): print(f"{l:34s} span {r['span']:6.1f} mean {r['mean']:5.1f} p50 {r['p50']:5.1f} p95 {r['p95']:5.1f} max {r['max']:5.1f}")
if __name__=='__main__':
    W=work()
    for g in('c4_u1','c4_u4','c4_u8'):
        v=[r['wall_s'] for r in G[g]];R=G[g];print(g,'OBS span',max(r['ended'] for r in R)-min(r['ended']-r['wall_s'] for r in R),st.mean(v),pct(v,.5),pct(v,.95),max(v))
    show('u1',sim(W,1,4))
    for a in(.35,.5,.65):
        for b in(.0,.1,.25):
            for leak in (.05,.3):
                show(f'u4 a{a} b{b} leak{leak}',sim(W,4,4,a,b,leak))
