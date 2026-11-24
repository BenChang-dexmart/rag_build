import json, sys, os, re, collections
sys.path.insert(0, '/data/Dexmart/rag'); sys.path.insert(0, os.path.dirname(__file__))
import mvp4, retrieve, patch
exec(open(os.path.dirname(__file__) + '/qload.py').read())
by_id = {c['chunk_id']: c for c in retrieve.load_chunks()}
V = {'orig': mvp4.check, 'A+C': patch.make(True, False, True), 'A2+C': patch.make('caption', False, True), 'Bb': patch.make(b='byte')}
seen = set(); tot = collections.Counter(); rows = []
for run in ['dev2', 'data1', 'final1']:
    for x in json.load(open(os.path.dirname(__file__) + f'/{run}_nn.json')):
        if not x['quote_reproduced']: continue
        key = (x['id'], x['text'], x['quote_reproduced'])
        try: c = mvp4.passage(x['cid'], by_id)
        except KeyError: tot['chunk absent at HEAD'] += 1; continue
        res = {k: f(dict(text=x['text'], passage=1, quote=x['quote_reproduced']), [c], Q.get(x['id'], '')) for k, f in V.items()}
        res = {k: ('KEPT' if not isinstance(v, str) else re.sub(r':.*', '', v)) for k, v in res.items()}
        uniq = key not in seen; seen.add(key)
        rows.append((run, x['set'], x['id'], x['text'][:90], res))
        for k, v in res.items():
            tot[(k, v, 'all')] += 1
            if uniq: tot[(k, v, 'unique')] += 1
for r in rows: print(r[0], r[1], r[2], {k: v for k, v in r[4].items()}, '|', r[3])
for k in sorted(tot, key=str): print(k, tot[k])
