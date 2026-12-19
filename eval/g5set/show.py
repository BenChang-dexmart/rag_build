"""DEXRAG_MVP=3 python -m eval.g5set.show SLOTS_FILE SLOT [SPARE_INDEX]   the slot's table or text as the corpus prints it,
with the other tables that have the same header; SPARE_INDEX shows the n-th spare of that category instead.
DEXRAG_MVP=3 python -m eval.g5set.show --grep REGEX [DOC]                lines of the manuals, with document and page."""
import json
import re
import sys
from pathlib import Path

import build_hr
import mvp4

norm = lambda s: re.sub(r'\s+','',s).casefold().strip('|')


def lines(doc, a, b):
    for p,_,raw in mvp4.src_lines(doc)[a:b+1]:
        if raw.strip():
            yield f'p{p}  {raw}'


if sys.argv[1]=='--grep':
    docs = sys.argv[3:] or sorted(p.stem for p in Path('corpus_v3/src').glob('*.md'))
    for d in docs:
        for p,_,raw in mvp4.src_lines(d):
            if re.search(sys.argv[2],raw,re.I):
                print(d,f'p{p}',raw[:400])
    sys.exit()
data = json.loads(Path(sys.argv[1]).read_text())
slot = next(s for s in data['slots'] if s['slot']==sys.argv[2])
t = data['spares'][slot['cat']][int(sys.argv[3])] if len(sys.argv)>3 else slot['source']
print(slot['slot'],slot['cat'],slot['lang'],json.dumps(t,ensure_ascii=False))
if 'table' in t:
    tab = mvp4.row_tables(t['doc_id'])[t['table']]
    print('\n'.join(lines(t['doc_id'],max(0,tab['first']-6),tab['last']+4)))
    if t.get('lines'):
        print('only these rows count for the dip class:',*[mvp4.src_lines(t['doc_id'])[i][2] for i in t['lines']],sep='\n')
    v4 = {(x['doc_id'],x['table']) for x in build_hr.build()['tables']}
    chunks = [json.loads(l) for l in build_hr.CHUNKS.read_text().splitlines()]
    same = [x for x,_ in build_hr.locate(chunks) if norm(x['header']) and norm(x['header'])==norm(t['header'])
            and (x['doc_id'],x['table'])!=(t['doc_id'],t['table'])]
    print('same header:',*[f"{x['doc_id']} table {x['table']} p{x['pages'][0]}-{x['pages'][1]} {x['title']}"
                            +(' [hand-off list]' if (x['doc_id'],x['table']) in v4 else '') for x in same[:40]],sep='\n')
elif 'chunk' in t:
    c = next(json.loads(l) for l in build_hr.CHUNKS.read_text().splitlines() if json.loads(l)['chunk_id']==t['chunk'])
    print(c['text'])
