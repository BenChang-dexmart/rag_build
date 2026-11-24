import json,sys,collections,re,glob,os
runs={'gate2':'/data/Dexmart/rag/gpu_job/gate2/dev/out','gpu1':'/data/Dexmart/rag/gpu_job/gpu1/dev/out','dev2':'/data/Dexmart/rag/gpu_job/dev2/out','data1':'/data/Dexmart/rag/gpu_job/data1/out','final1':'/data/final1-sealed/run/out'}
for name,base in runs.items():
    files=[base+'/matrix.jsonl'] if os.path.exists(base+'/matrix.jsonl') else sorted(glob.glob(base+'/dev*/matrix.jsonl'))
    for f in files:
        rows=[json.loads(l) for l in open(f)]
        c=collections.Counter(); items=collections.Counter()
        for r in rows:
            fa=r.get('fact') or {}
            for d in (fa.get('trace') or {}).get('dropped') or fa.get('dropped') or []:
                reason=re.sub(r':.*','',str(d.get('reason')))
                c[reason]+=1
        st=collections.Counter((r.get('fact') or {}).get('status') for r in rows)
        print(name, f.split('/')[-2], len(rows), dict(c), dict(st))
