"""DEXRAG_MVP=3 python -m eval.g5set.check SLOTS_DIR QUESTIONS...  Exit 1 on any error. Prints ids, codes and counts only.

QUESTIONS are the authors' files together or the one final file (--final also requires all 400 slots)."""
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from eval.check_mvp_questions import DOCS, page, ws
from eval.h1.gate import label
from eval.g5set.draw import PER_TABLE, QUOTA
import hr
import mvp4

KEYS = {'id','lang','cat','answer_type','question','products','expected','gold','source'}
HR = ('dip','pdo','note')
CJK = re.compile(r'[一-鿿]')


def tables(g):
    c = dict(doc_id=g['doc_id'],pages=[g['page']]*2,
             text='\n'.join(l for p,_,l in mvp4.src_lines(g['doc_id']) if p==g['page']))
    return hr.source_tables(c,g['quote'],fallback=False)


def check(rows, slots, dev, final):
    errors = []
    bad = lambda r,code: errors.append((r.get('id','?'),code))
    want = {s['slot']:s for s in slots}
    ids = Counter(r.get('id') for r in rows)
    if final and ids.keys()!=want.keys():
        errors.append(('ALL',f'{len(want.keys()-ids.keys())} slots empty, {len(ids.keys()-want.keys())} unknown'))
    per = Counter()
    for r in rows:
        if set(r)!=KEYS:
            bad(r,'KEYS'); continue
        s = want.get(r['id'])
        if s is None or ids[r['id']]>1:
            bad(r,'ID'); continue
        kind = r['cat'] if r['cat'] in ('abstain','clarify') else 'answer'
        if r['cat']!=s['cat'] or r['lang']!=s['lang'] or r['answer_type']!=kind:
            bad(r,'SLOT')
        if bool(CJK.search(r['question']))!=(r['lang']=='zh'):
            bad(r,'LANG')
        if not r['expected'].strip() or not r['question'].strip():
            bad(r,'EMPTY')
        if not r['gold'] and kind!='abstain':
            bad(r,'NO_GOLD')
        for g in r['gold']:
            if set(g)!={'doc_id','page','quote'} or g['doc_id'] not in DOCS or not 1<=g['page']<=DOCS[g['doc_id']]['pages']:
                bad(r,'BAD_PAGE')
            elif len(ws(g['quote']))<4 or ws(g['quote']) not in page(g['doc_id'],g['page']):
                bad(r,'NOT_VERBATIM')
        t = r['source']
        if 'table' in t and kind=='answer' and 'NOT_VERBATIM' not in [c for i,c in errors if i==r['id']]:
            if (t['doc_id'],t['table']) not in {k for g in r['gold'] for k in tables(g)}:
                bad(r,'GOLD_NOT_IN_SOURCE_TABLE')
            per[t['doc_id'],t['table']] += 1
    errors += [(f'{d}:{n}','TABLE_USED_TOO_OFTEN') for (d,n),k in per.items() if k>PER_TABLE]
    keyed = [r for r in rows if set(r)==KEYS and r['gold']]
    for r in label(keyed) if keyed else []:
        if r['cat'] in HR and r['cat'] not in r['hr_class']:
            bad(r,'HR_CLASS_MISSING')
        if r['cat'] not in HR and r['hr_class']:
            bad(r,'HR_CLASS_UNWANTED')
    plain = lambda q: re.sub(r'\W+','',q).casefold()
    seen = [('dev:'+q['id'],plain(q['question'])) for q in dev]
    for r in rows:
        q = plain(r['question'])
        near = [i for i,x in seen if x==q or difflib.SequenceMatcher(None,q,x,autojunk=False).quick_ratio()>=.9
                and difflib.SequenceMatcher(None,q,x,autojunk=False).ratio()>=.9]
        if near:
            bad(r,'NEAR_DUPLICATE '+near[0])
        seen.append((r['id'],q))
    return errors


if __name__=='__main__':
    args = [a for a in sys.argv[1:] if a!='--final']
    read = lambda p: [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]
    slots = [s for p in sorted(Path(args[0]).glob('slots_*.json')) for s in json.loads(p.read_text())['slots']]
    rows = [r for p in args[1:] for r in read(p)]
    dev = [q for p in [*Path('eval').glob('*/dev_*.jsonl'),Path('eval/mvp3_dev.jsonl')] if p.name!='dev_input.jsonl' for q in read(p) if 'question' in q]
    errors = check(rows,slots,dev,'--final' in sys.argv)
    for i,c in errors:
        print(i,c)
    print(json.dumps(dict(n=len(rows),errors=len(errors),cats=Counter(r.get('cat') for r in rows))))
    sys.exit(bool(errors))
