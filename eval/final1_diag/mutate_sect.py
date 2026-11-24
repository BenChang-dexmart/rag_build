"""A's by-design cost: replace one claim number by a literal section-title token (09, 26, 0) absent from quote, passage text
and question; and A2 trigger count."""
import json, sys, os, re, collections
sys.path.insert(0, '/data/Dexmart/rag'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mvp4, retrieve, mvp_index, patch
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/qload.py').read())
docs = collections.defaultdict(list)
for c in retrieve.load_chunks(): docs[c['doc_id']].append(c)
V = {'orig': mvp4.check, 'A+C': patch.make(True, False, True), 'A2+C': patch.make('caption', False, True)}
RUNS = {'dev2': ('/data/Dexmart/rag/gpu_job/dev2/out', 'dev,dev_neg,dev_overlap,dev_proto,dev_sel'), 'data1': ('/data/Dexmart/rag/gpu_job/data1/out', 'dev,dev_neg,dev_overlap,dev_proto,dev_sel,dev_table'), 'final1': ('/data/final1-sealed/run/out', 'dev,dev_neg,dev_overlap,dev_proto,dev_sel,dev_table')}
INT = re.compile(r"(?<![0-9A-Za-z.\-_])(\d{1,6})(?![0-9A-Za-z.])")
seen = set(); n = 0; acc = collections.Counter(); ex = []; cap_n = cap_extra = 0; capn = collections.Counter(); cap_acc = collections.Counter()
for run, (base, sets) in RUNS.items():
    for s in sets.split(','):
        for l in open(f'{base}/{s}/matrix.jsonl'):
            r = json.loads(l); q = Q.get(r['id'], '')
            for cl in r['fact'].get('claims') or []:
                if (cl['text'], cl['quote']) in seen: continue
                seen.add((cl['text'], cl['quote']))
                a, b = cl['pages']
                ch = next((c for c in docs[cl['doc_id']] if c['pages'][0] <= b + 1 and c['pages'][-1] >= a - 1
                           and not isinstance(mvp4.check(dict(text=cl['text'], passage=1, quote=cl['quote']), [c], q), str)), None)
                if not ch: continue
                quote = mvp_index.ws(cl['quote'])
                lit = {t for t in patch.section_toks(ch) if re.fullmatch(r"\d+", t)}
                cap = {t for t in patch.caption_toks(ch, quote) if re.fullmatch(r"\d+", t)}
                if patch.caption_toks(ch, quote): cap_n += 1
                body = mvp4.num_tokens(mvp_index.ws(ch['text'])) | mvp4.num_tokens(q) | mvp4.num_tokens(quote)
                for m in INT.finditer(cl['text']):
                    for pool, tag in ((sorted(lit - body), 'sect'), (sorted(cap - body - lit), 'cap')):
                        for v in pool[:2]:
                            if v == m[1]: continue
                            t2 = cl['text'][:m.start(1)] + v + cl['text'][m.end(1):]
                            capn[tag] += 1
                            res = {k: not isinstance(f(dict(text=t2, passage=1, quote=cl['quote']), [ch], q), str) for k, f in V.items()}
                            for k, ok in res.items(): cap_acc[(tag, k)] += ok
                            if tag == 'sect' and res['A+C'] and not res['orig'] and len(ex) < 10:
                                ex.append((r['id'], ch.get('section_title'), m[1] + '->' + v, t2[:120]))
print('kept claims whose quote has a caption line above its table (A2 triggers):', cap_n)
for tag in capn: print(tag, 'mutants', capn[tag], ' '.join(f"{k}={cap_acc[(tag, k)]}" for k in V))
for e in ex: print('A NEW ACCEPT', e)
