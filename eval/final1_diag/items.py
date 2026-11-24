import json,collections,re
runs={'gate2':{'dev':'/data/Dexmart/rag/gpu_job/gate2/dev/out/matrix.jsonl'},
 'dev2':{s:f'/data/Dexmart/rag/gpu_job/dev2/out/{s}/matrix.jsonl' for s in ['dev','dev_neg','dev_overlap','dev_proto','dev_sel']},
 'data1':{s:f'/data/Dexmart/rag/gpu_job/data1/out/{s}/matrix.jsonl' for s in ['dev','dev_neg','dev_overlap','dev_proto','dev_sel','dev_table']},
 'final1':{s:f'/data/final1-sealed/run/out/{s}/matrix.jsonl' for s in ['dev','dev_neg','dev_overlap','dev_proto','dev_sel','dev_table']}}
D={}
for rn,sets in runs.items():
    for s,f in sets.items():
        for l in open(f):
            r=json.loads(l); fa=r.get('fact') or {}
            D[(rn,s,r['id'])]=fa
def nn(fa): return [d for d in (fa.get('trace') or {}).get('dropped') or [] if str(d.get('reason','')).startswith('numbers not in quote')]
for s in ['dev','dev_neg','dev_overlap','dev_proto','dev_sel','dev_table']:
    ids=sorted({k[2] for k in D if k[1]==s})
    for i in ids:
        row={rn:D.get((rn,s,i)) for rn in runs}
        if any(v and nn(v) for v in row.values()):
            def desc(v):
                if v is None: return '-'
                return f"{v.get('status')}/nn{len(nn(v))}/k{len(v.get('claims') or [])}"
            same = row['final1'] and row['dev2'] and row['final1']['trace']['chunk_ids']==row['dev2']['trace']['chunk_ids'] if row.get('dev2') else None
            ov = len(set(row['final1']['trace']['chunk_ids'])&set(row['dev2']['trace']['chunk_ids'])) if row.get('dev2') and row.get('final1') else None
            ov2 = len(set(row['final1']['trace']['chunk_ids'])&set(row['data1']['trace']['chunk_ids'])) if row.get('data1') and row.get('final1') else None
            print(s,i,' '.join(f"{rn}:{desc(v)}" for rn,v in row.items()),'ov(f1,dev2)',ov,'ov(f1,data1)',ov2)
