"""DEXRAG_MVP=3 python -m eval.h1.attach export OUTDIR
DEXRAG_MVP=3 python -m eval.h1.attach replay QUESTIONS MATRIX

export writes what a hand-off attaches for every registered table, one file each, and index.jsonl: for two readers to hold
against the PDF pages (fix-round 2026-12-21, item 0). left_out are the text lines between the table and the previous
heading or table, and up to the next one, that are not attached.
replay sends the stored fact replies through hr.apply and compares with the stored reply: the same questions are handed
off, with the same classes and tables. Standard output holds counts and question ids only."""
import json
import sys
from pathlib import Path

import hr
import mvp4


def left_out(doc, table):
    sl, t = mvp4.src_lines(doc), mvp4.row_tables(doc)[table]
    _, above, below = hr.surroundings(doc, table)
    rows = {i for _,a,b in hr.LAYOUT.get((doc,table),{}).get('rows',[]) for i in range(a,b+1)}
    out = []
    for lines in (range(t['first']-1,-1,-1), range(hr.last_line(doc,table)+1,len(sl))):
        for i in lines:
            raw = sl[i][2]
            if raw.startswith(('#','|')):
                break
            if raw.strip() and not raw.startswith('<!--') and i not in above+below and i not in rows:
                out.append(i)
    return sorted(out)


def export(out):
    out.mkdir(parents=True)
    docs = json.loads((hr.ROOT/'corpus_v3/docs.json').read_text())['docs']
    index = []
    for (doc,table),t in hr.load()['tabs'].items():
        got = hr.render(t, 'zh')
        sl = mvp4.src_lines(doc)
        _, above, below = hr.surroundings(doc, table)
        lines = lambda xs: [dict(source_line=i+1, page=sl[i][0], text=hr.unmarked(sl[i][2], 'zh')) for i in xs]
        name = f'{doc}_{table:03}.txt'
        entry = dict(doc_id=doc, table=table, pdf=Path(docs[doc]['source_pdf']).name, pages=got['pages'], path=got['path'],
                     long=got['long'], rows=got['rows'], file=name, layout=(doc,table) in hr.LAYOUT,
                     above=lines(above), below=lines(below), left_out=lines(left_out(doc,table)))
        index.append(entry)
        pages = '–'.join(map(str,dict.fromkeys(got['pages'])))
        listed = lambda k: '\n'.join(f"  p{x['page']}: {x['text']}" for x in entry[k]) or '  (none)'
        (out/name).write_text(f"doc_id: {doc}\ntable: {table}\nPDF: {entry['pdf']}\nPDF pages: {pages}\n"
                              f"above:\n{listed('above')}\nbelow:\n{listed('below')}\n\n===== attached =====\n"
                              f"{hr.caption(got,'zh')}\n{got['text']}\n")
    (out/'index.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in index))
    print(len(index))


def replay(questions, matrix):
    read = lambda p: [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]
    asked = {q['id']:q['question'] for q in read(questions)}
    rows = read(matrix)
    key = lambda t: (t['doc_id'],t['pages'],t['section'],t['rows'],t['long'])
    was, now, differ = [], [], []
    for r in rows:
        old, new = r['reply'].get('handoff'), hr.apply(r['fact'], mvp4.lang(asked[r['id']])).get('handoff')
        was += [r['id']]*bool(old)
        now += [r['id']]*bool(new)
        if old and new and (old['class'] != new['class'] or list(map(key,old['tables'])) != list(map(key,new['tables']))):
            differ.append(r['id'])
    print(json.dumps(dict(rows=len(rows), handoffs=[len(was),len(now)], decision_changed=sorted(set(was)^set(now)),
                          class_or_tables_changed=differ)))


if __name__ == '__main__':
    if sys.argv[1] == 'export':
        export(Path(sys.argv[2]))
    else:
        replay(*sys.argv[2:4])
