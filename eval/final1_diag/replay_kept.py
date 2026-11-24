"""Re-check claims KEPT by an older run against the current (330d4c9) chunks, passage = the retrieved chunk holding the quote."""
import json, re, sys, collections
sys.path.insert(0, '/data/Dexmart/rag')
import mvp4, retrieve, mvp_index
exec(open('/data/Dexmart/rag/eval/final1_diag/qload.py').read())
by_id = {c['chunk_id']: c for c in retrieve.load_chunks()}
docs = collections.defaultdict(list)
for c in by_id.values(): docs[c['doc_id']].append(c)
base, sets = sys.argv[1], sys.argv[2].split(',')
cnt = collections.Counter(); bad = []
for s in sets:
    for l in open(f'{base}/{s}/matrix.jsonl'):
        r = json.loads(l); fa = r['fact']
        for cl in fa.get('claims') or []:
            if cl.get('quote') is None: continue
            # candidate passages: current chunks of that doc overlapping the cited pages (+ old ids if still present)
            a, b = cl['pages']
            cands = [c for c in docs[cl['doc_id']] if c['pages'][0] <= b + 1 and c['pages'][-1] >= a - 1]
            ok = None; reasons = []
            for c in cands:
                got = mvp4.check({'text': cl['text'], 'passage': 1, 'quote': cl['quote']}, [c], Q.get(r['id'], ''))
                if not isinstance(got, str): ok = c['chunk_id']; break
                reasons.append(got)
            if ok: cnt['still kept'] += 1
            else:
                rs = sorted(set(re.sub(r':.*', '', x) for x in reasons)) or ['no chunk']
                cnt['now dropped: ' + '/'.join(rs)] += 1
                bad.append((s, r['id'], cl['text'][:120], cl['quote'][:160], sorted(set(reasons))[:3]))
print(dict(cnt))
for x in bad: print(x)
