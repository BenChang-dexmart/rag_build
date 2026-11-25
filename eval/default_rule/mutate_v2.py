"""預設有據 v2 acceptance (4): eval/final1_diag/mutate_impl.py with the final1 dev folders replaced by the same six dev
sets of gpu_job/pre1/out (nothing sealed) and mvp4 imported from this checkout. Run twice, DEXRAG_DEFAULT=0 and =1;
the accept counts must be equal."""
import json, sys, os, re, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT); sys.path.insert(0, ROOT + '/eval/final1_diag')
import mvp4, retrieve, mvp_index, patch
exec(open(ROOT + '/eval/final1_diag/qload.py').read())
chunks = retrieve.load_chunks(); docs = collections.defaultdict(list)
for c in chunks: docs[c['doc_id']].append(c)
V = {'orig': mvp4.check}  # here 'orig' is the implemented check (A+C in mvp4.py)
RUNS = {'dev2': ('/data/Dexmart/rag/gpu_job/dev2/out', 'dev,dev_neg,dev_overlap,dev_proto,dev_sel'), 'data1': ('/data/Dexmart/rag/gpu_job/data1/out', 'dev,dev_neg,dev_overlap,dev_proto,dev_sel,dev_table'), 'pre1': ('/data/Dexmart/rag/gpu_job/pre1/out', 'dev,dev_neg,dev_overlap,dev_proto,dev_sel,dev_table')}
INT = re.compile(r"(?<![0-9A-Za-z.\-_])(\d{1,6})(?![0-9A-Za-z.])")
def ints(s): return {int(m[1]) for m in INT.finditer(s)}
def hexvals(s): return {int(m[0][:-1] if m[0][-1] in 'hH' else m[0][2:], 16) for m in mvp4.HEX_RX.finditer(s)}
seen = set(); acc = collections.Counter(); n = collections.Counter(); examples = collections.defaultdict(list); base_ok = 0
for run, (base, sets) in RUNS.items():
    for s in sets.split(','):
        for l in open(f'{base}/{s}/matrix.jsonl'):
            r = json.loads(l); q = Q.get(r['id'], '')
            for cl in r['fact'].get('claims') or []:
                key = (cl['text'], cl['quote'])
                if key in seen: continue
                seen.add(key)
                a, b = cl['pages']
                ch = next((c for c in docs[cl['doc_id']] if c['pages'][0] <= b + 1 and c['pages'][-1] >= a - 1
                           and not isinstance(mvp4.check(dict(text=cl['text'], passage=1, quote=cl['quote']), [c], q), str)), None)
                if not ch: continue
                base_ok += 1
                quote = mvp_index.ws(cl['quote'])
                ptext = ch['text']; sect = ' '.join({ch.get('section_title') or '', *(ch.get('section_headings') or [])})
                sect_vals = {int(x) for x in re.findall(r'\d+', ' '.join(str(t) for t in patch.section_toks(ch))) if len(x) < 7}
                in_q = ints(q) | hexvals(q); in_quote = ints(quote); qhex = hexvals(quote)
                p_ints = ints(ptext) | ints(sect); p_hex = hexvals(ptext) | hexvals(sect)
                for m in INT.finditer(cl['text']):
                    orig = int(m[1])
                    pools = {
                        'a_absent': [v for v in range(orig + 1, orig + 200) if v not in p_ints | p_hex | in_q | in_quote | qhex][:1],
                        'b_other_line_same_passage': sorted(v for v in ints(ptext) - in_quote - in_q - sect_vals - qhex if v != orig)[:2],
                        'b2_section_title_only': sorted(v for v in sect_vals - in_quote - in_q - ints(ptext) if v != orig)[:1],
                        'c_hex_elsewhere_in_passage': sorted(v for v in p_hex - qhex - in_quote - in_q - ints(ptext) - sect_vals if v != orig and v < 10**6)[:2],
                        'd_hex_value_in_quote': sorted(v for v in qhex - in_quote - in_q if v != orig and v < 10**6)[:2],
                    }
                    for cat, vals in pools.items():
                        for v in vals:
                            t2 = cl['text'][:m.start(1)] + str(v) + cl['text'][m.end(1):]
                            n[cat] += 1
                            for k, f in V.items():
                                ok = not isinstance(f(dict(text=t2, passage=1, quote=cl['quote']), [ch], q), str)
                                acc[(cat, k)] += ok
                                if ok and k != 'orig' and not (not isinstance(V['orig'](dict(text=t2, passage=1, quote=cl['quote']), [ch], q), str)) and len(examples[(cat, k)]) < 4:
                                    examples[(cat, k)].append((r['id'], t2[:110], cl['quote'][:110]))
print('kept claims located at HEAD:', base_ok, 'of', len(seen))
for cat in n:
    print(cat, 'mutants', n[cat], ' '.join(f"{k}={acc[(cat, k)]}" for k in V))
for k, v in examples.items():
    print('NEWLY ACCEPTED', k)
    for e in v: print('   ', e)
