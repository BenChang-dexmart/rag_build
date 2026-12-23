import json,re,statistics as st
from pathlib import Path
from datetime import datetime
R=Path('/data/Dexmart/rag/gpu_job/sys1/run-3156e30')
req={r['request_id']:r for r in map(json.loads,open(R/'diag/req.jsonl')) if r.get('timings')}
print(len(req))
def pct(v,p):
    v=sorted(v);return v[min(len(v)-1,max(0,round(p*len(v)+.5)-1))]
G={}
for g in ('c1_u1','c4_u1','c1_u4','c4_u4','c4_u8'):
    rows=[json.loads(x) for x in open(R/f'out/groups/{g}.jsonl')]
    G[g]=rows
    miss=[r['id'] for r in rows if r['request_id'] not in req]
    print(g,len(rows),'missing',miss)
    cols={k:[] for k in('wall','queue','retr','llm','ctl','other')}
    for r in rows:
        q=req.get(r['request_id'])
        if not q: continue
        t=q['timings'];l=q['latency_ms']
        r['t']=t; r['q']=l['queue_ms']/1000
        r['end']=datetime.fromisoformat(q['ts_end'].replace('Z','+00:00')).timestamp()
        vals=(r['wall_s'],r['q'],t.get('retrieval_s',0),t.get('llm_s',0),t.get('controller_s',0) or 0)
        for k,v in zip(cols,vals+(vals[0]-sum(vals[1:]),)): cols[k].append(v)
    print({k:(round(st.mean(v),2),round(pct(v,.5),2),round(pct(v,.95),2),round(max(v),2)) for k,v in cols.items()})
    t0=min(r['ended']-r['wall_s'] for r in rows);t1=max(r['ended'] for r in rows);print('span',round(t1-t0,1),'per q',round((t1-t0)/len(rows),2))
a={r['id']:r for r in G['c4_u1']};b={r['id']:r for r in G['c4_u4']}
for i in sorted(b,key=lambda i:-b[i]['wall_s']):
    x,y=a[i],b[i]
    f=lambda r:' '.join(f"{v:6.1f}" for v in (r['wall_s'],r['t'].get('retrieval_s',0),r['t'].get('llm_s',0),r['t'].get('controller_s') or 0))
    print(i,y['status'],f(x),'|',f(y))
json.dump({g:G[g] for g in G},open('groups.json','w'),ensure_ascii=False)
v=open(R/'diag/vllm.txt').read()
