import json,re,statistics as st,sys
from tok import *
for e in ('eng3156','speed'):
    P=[json.loads(l) for l in open(f'p_{e}.jsonl')]
    F=[n(chat(p['fact'])) for p in P if p['fact']]; C=[n(chat(p['ctl'])) for p in P if p.get('ctl')]
    S=[n(chat(p['fact'])) for p in P if p['fact'] and p['s1']]
    print(e,'fact n',len(F),'mean',st.mean(F),'med',st.median(F),'max',max(F),'ctl',len(C),st.mean(C),'S1',len(S),st.mean(S))
    print('  sys fact',n(P[0]['fact'][0]['content']),'sys ctl',n(P[0]['ctl'][0]['content']))
    print(' out raw',st.mean([n(p['raw']) for p in P if p['raw']]),'ctl out',st.mean([n(json.dumps(p['flow'],ensure_ascii=False)) for p in P if p.get('flow')]))
a=[json.loads(l) for l in open('p_eng3156.jsonl')];b=[json.loads(l) for l in open('p_speed.jsonl')]
print('same fact prompts',sum(x['fact']==y['fact'] for x,y in zip(a,b)),'ctl',sum(x.get('ctl')==y.get('ctl') for x,y in zip(a,b)),len(a))
# validate against vllm counters, windows of groups
G=json.load(open('groups.json'))
T={p['id']:p for p in a}
from datetime import datetime,timezone
v=[]
for l in open('/data/Dexmart/rag/gpu_job/sys1/run-3156e30/diag/vllm.txt'):
    m=re.search(r'INFO 12-21 (\d\d:\d\d:\d\d).*prompt throughput: ([\d.]+).*generation throughput: ([\d.]+).*Running: (\d+).*hit rate: ([\d.]+)',l)
    if m: v.append((datetime.strptime('2026-12-21 '+m[1],'%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp(),float(m[2]),float(m[3]),int(m[4]),float(m[5])))
for g in ('c4_u1','c4_u4','c4_u8','c1_u4','c1_u1'):
    R=G[g];t0=min(r['ended']-r['wall_s'] for r in R);t1=max(r['ended'] for r in R)
    w=[x for x in v if t0<x[0]<=t1+10]
    print(g,'vllm prompt tok/q',sum(x[1] for x in w)*10/44,'gen tok/q',sum(x[2] for x in w)*10/44,'hit',w[0][4],w[-1][4])
ids44=[r['id'] for r in G['c4_u1']]
print('ours: prompt/q',sum((n(chat(T[i]['fact'])) if T[i]['fact'] else 0)+(n(chat(T[i]['ctl'])) if T[i].get('ctl') else 0) for i in ids44)/44,'gen/q',sum((n(T[i]['raw']) if T[i]['raw'] else 0)+(n(json.dumps(T[i]['flow'],ensure_ascii=False)) if T[i].get('flow') else 0) for i in ids44)/44)
