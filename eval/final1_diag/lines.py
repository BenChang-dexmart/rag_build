import json, sys, re
sys.path.insert(0, '/data/Dexmart/rag')
import mvp4, retrieve, mvp_index
by_id = {c['chunk_id']: c for c in retrieve.load_chunks()}
old = {json.loads(l)['chunk_id']: json.loads(l) for l in open('/data/tmp/dx/dev2/index_mvp3/chunks.jsonl')}
def typ(i, ln, lines):
    if i == 0: return 'header-line(title/section｜適用)'
    if ln.startswith('[適用：'): return '[適用] line'
    if '=' in ln and not ln.startswith('|') and '；' in ln: return '欄名=值 line'
    if ln.startswith('#'): return 'heading'
    if ln.startswith('|'):
        nxt = lines[i+1] if i+1 < len(lines) else ''
        return 'table-header-row' if re.fullmatch(r"\|[\s:\-|]+\|\s*", nxt.strip()) else ('table-separator' if re.fullmatch(r"\|[\s:\-|]+\|\s*", ln.strip()) else 'table-row')
    return 'prose/caption/note'
for x in json.load(open(sys.argv[1])):
    c = mvp4.passage(x['cid'], by_id)
    lines = mvp4.block(x['p'], c).split('\n')
    miss = re.findall(r"'([^']+)'", x['reason'])
    out = {}
    for t in miss:
        hits = [typ(i, ln, lines) for i, ln in enumerate(lines) if mvp4.tok_in(t, mvp4.num_tokens(mvp_index.ws(ln))) and mvp_index.ws(ln) != x['quote_reproduced'] and not mvp_index.ws(ln).endswith(x['quote_reproduced'] or '\0')]
        out[t] = sorted(set(hits)) or ['none in cited passage']
    ch = [cid for cid in x['cid'].split('+') if not cid.startswith('L')]
    df = ['absent-before' if cid not in old else ('text-changed' if old[cid]['text'] != by_id[cid]['text'] else 'same') for cid in ch]
    st_old = [old[cid].get('section_title') for cid in ch if cid in old]
    print(x['set'], x['id'], x['cid'].split(':')[-2:], 'DF1:', df, '|', out)
    if x['id'] in ('dt-022', 'dp-026'): print('   header line:', lines[0][:200])
