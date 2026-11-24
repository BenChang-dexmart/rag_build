import json, sys, os, re
root = sys.argv[1]; sys.path.insert(0, root); os.chdir(root)
import mvp4, retrieve
exec(open('/data/Dexmart/rag/eval/final1_diag/qload.py').read())
by_id = {c['chunk_id']: c for c in retrieve.load_chunks()}
for x in json.load(open(sys.argv[2])):
    if not x['quote_reproduced']: continue
    ids = x['cid'].split('+')
    if not all(i in by_id or i.startswith('L') for i in ids):
        print(x['id'], 'chunk absent in this index', x['cid']); continue
    try: c = mvp4.passage(x['cid'], by_id)
    except KeyError as e: print(x['id'], 'missing', e); continue
    got = mvp4.check({'text': x['text'], 'passage': 1, 'quote': x['quote_reproduced']}, [c], Q.get(x['id'], ''))
    print(x['set'], x['id'], '|', got if isinstance(got, str) else 'KEPT', '| final1:', x['reason'])
