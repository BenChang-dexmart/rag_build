import json, collections, re
P = {'gate2': '/data/Dexmart/rag/gpu_job/gate2/dev/out/matrix.jsonl', 'dev2': '/data/Dexmart/rag/gpu_job/dev2/out/dev/matrix.jsonl',
     'data1': '/data/Dexmart/rag/gpu_job/data1/out/dev/matrix.jsonl', 'final1': '/data/final1-sealed/run/out/dev/matrix.jsonl'}
D = {k: {json.loads(l)['id']: json.loads(l)['fact'] for l in open(v)} for k, v in P.items()}
def sig(fa): return (fa['status'], tuple(sorted(c['text'] for c in fa.get('claims') or [])), tuple(sorted((d['text'], re.sub(':.*','',str(d['reason']))) for d in fa['trace'].get('dropped') or [])))
for a, b in [('gate2','dev2'), ('dev2','data1'), ('data1','final1'), ('dev2','final1')]:
    same = [i for i in D[a] if i in D[b] and D[a][i]['trace']['chunk_ids'] == D[b][i]['trace']['chunk_ids'] and D[a][i]['trace']['chunk_ids']]
    changed = [i for i in same if sig(D[a][i]) != sig(D[b][i])]
    a2ab = [i for i in same if D[a][i]['status']=='answer' and D[b][i]['status']=='abstain']
    ab2a = [i for i in same if D[a][i]['status']=='abstain' and D[b][i]['status']=='answer']
    nn = lambda fa: sum(str(d['reason']).startswith('numbers') for d in fa['trace'].get('dropped') or [])
    print(f"{a}->{b}: identical retrieval {len(same)}, output changed {len(changed)}, answer->abstain {a2ab}, abstain->answer {ab2a}, nn {sum(nn(D[a][i]) for i in same)}->{sum(nn(D[b][i]) for i in same)}")
