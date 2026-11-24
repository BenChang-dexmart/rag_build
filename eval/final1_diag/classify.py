"""Offline: rebuild passages of each 'numbers not in quote' drop, guess the quote, reproduce, classify where the missing numbers are."""
import json, re, sys, collections
import os; sys.path.insert(0, os.environ.get('ROOT', '/data/Dexmart/rag')); os.chdir(os.environ.get('ROOT', '/data/Dexmart/rag'))
import mvp4, retrieve, mvp_index
SETS = {'dev':'eval/mvp3_dev.jsonl ai_dev:eval/reason1/ai_dev.jsonl', }
QF = ["eval/proto/dev_proto.jsonl","eval/proto/dev_neg.jsonl","eval/overlap/dev_overlap.jsonl","eval/table/dev_table.jsonl","eval/sel/dev_sel.jsonl","eval/mvp3_dev.jsonl","eval/reason1/ai_dev.jsonl","eval/graph1/dev_g3.jsonl","eval/graph1/dev_g4.jsonl","eval/graph1/dev_g5.jsonl"]
Q = {}
for f in QF:
    for l in open('/data/Dexmart/rag/'+f):
        q = json.loads(l); Q[q['id']] = q['question']
by_id = {c['chunk_id']: c for c in retrieve.load_chunks()}
def rebuild(ids):
    out = []
    for cid in ids:
        if cid.startswith('L'):
            out.append(cid); continue
        m = re.fullmatch(r"(.*:s\d+:c)(\d+)", cid)
        nxt = m and f"{m[1]}{int(m[2]) + 1:0{len(m[2])}d}"
        if cid not in by_id: raise KeyError(cid)
        if m and by_id[cid]['n_chars'] <= mvp4.SHORT and nxt in by_id and nxt not in ids:
            cid = cid + '+' + nxt
        out.append(cid)
    return out
def kind(line):
    if line.startswith('#'): return 'heading'
    if line.startswith('|'):
        return 'table-row'
    if '[原印' in line or line.startswith(('註','Note','※','*')): return 'note'
    return 'prose/caption'
def main(base, sets):
    res = []
    for s in sets:
        for l in open(f'{base}/{s}/matrix.jsonl'):
            r = json.loads(l); fa = r['fact']; t = fa['trace']
            nn = [d for d in t.get('dropped') or [] if str(d['reason']).startswith('numbers not in quote')]
            if not nn: continue
            try:
                ids = rebuild(t['chunk_ids'])
                chunks = [mvp4.passage(c, by_id) for c in ids]
            except KeyError as e:
                print('MISSING chunk', r['id'], e); continue
            for d in nn:
                c = chunks[d['passage'] - 1]
                miss = re.findall(r"'([^']+)'", d['reason'])
                lines = [ln for ln in c['text'].split('\n') if ln.strip()]
                claim_toks = mvp4.num_tokens(d['text']) | {m[0] for m in mvp4.HEX_RX.finditer(d['text'])}
                # guess the quote: the passage line sharing most claim number tokens; ties -> first
                def score(ln):
                    lt = mvp4.num_tokens(mvp_index.ws(ln)) | {m[0] for m in mvp4.HEX_RX.finditer(ln)}
                    return sum(1 for x in claim_toks if mvp4.tok_in(x, lt))
                cand = sorted(lines, key=lambda ln: -score(ln))
                rep = None
                for ln in cand[:6]:
                    qq = mvp_index.ws(ln)
                    got = mvp4.check({'text': d['text'], 'passage': d['passage'], 'quote': qq}, chunks, Q.get(r['id'], ''))
                    if got == d['reason']:
                        rep = qq; break
                where = {}
                for x in miss:
                    hits = []
                    head = f"{c['title']} / {getattr(mvp4, 'shown_section', str)(c.get('section_title') or '')}"
                    if mvp4.tok_in(x, mvp4.num_tokens(head)): hits.append('block-title-line')
                    for ln in lines:
                        if mvp4.tok_in(x, mvp4.num_tokens(mvp_index.ws(ln))) and mvp_index.ws(ln) != rep:
                            hits.append(kind(ln))
                    for j, o in enumerate(chunks):
                        if j != d['passage'] - 1 and mvp4.tok_in(x, mvp4.num_tokens(o['text'] + ' ' + (o.get('section_title') or ''))):
                            hits.append('other-passage'); break
                    if mvp4.tok_in(x.lower(), {mvp4.unit_key(t) for t in mvp4.NUM_UNIT_I.findall(Q.get(r['id'], ''))}): hits.append('question')
                    where[x] = sorted(set(hits)) or ['NOWHERE']
                res.append({'set': s, 'id': r['id'], 'status': fa['status'], 'p': d['passage'], 'cid': ids[d['passage']-1], 'text': d['text'], 'reason': d['reason'], 'quote_reproduced': rep, 'where': where, 'question': Q.get(r['id'])})
    return res
if __name__ == '__main__':
    base = sys.argv[1]; sets = sys.argv[2].split(',')
    out = main(base, sets)
    json.dump(out, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
    for x in out:
        print(x['set'], x['id'], x['status'], 'p', x['p'], x['cid'][:45], '| repro' if x['quote_reproduced'] else '| NO-REPRO', x['where'])
        print('   claim:', x['text'][:150]); print('   quote?:', (x['quote_reproduced'] or '')[:200])
