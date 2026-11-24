"""Replay the reconstructed dropped claims through the implemented mvp4.check (A+C)."""
import json, sys, os, re, collections
sys.path.insert(0, '/data/Dexmart/rag'); here = os.path.dirname(os.path.abspath(__file__))
import mvp4, retrieve
exec(open(here + '/qload.py').read())
by_id = {c['chunk_id']: c for c in retrieve.load_chunks()}
seen, cnt, kept = set(), collections.Counter(), []
for run in ['dev2', 'data1', 'final1']:
    for x in json.load(open(f'{here}/{run}_nn.json')):
        if not x['quote_reproduced']: continue
        try: c = mvp4.passage(x['cid'], by_id)
        except KeyError: continue
        r = mvp4.check(dict(text=x['text'], passage=1, quote=x['quote_reproduced']), [c], Q.get(x['id'], ''))
        ok = not isinstance(r, str); key = (x['id'], x['text'], x['quote_reproduced'])
        cnt[('all', ok)] += 1
        if key not in seen: cnt[('unique', ok)] += 1; seen.add(key)
        if ok: kept.append((run, x['id'], x['text'][:80]))
print(dict(cnt)); [print(k) for k in kept]
