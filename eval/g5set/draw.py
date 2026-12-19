"""DEXRAG_MVP=3 python -m eval.g5set.draw OUT.  Draws where the 400 G5 questions come from (no question is written here).

The quotas are QUOTA; every slot is a table (or a prose chunk) drawn by SEED, with spares in order for slots the author
must give back. The registry is the frozen version 4; the connector tables are those of registry version 1's pin rule."""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import build_hr
import hr
import mvp4

SEED = 20261220
AUTHORS = 4
QUOTA = dict(dip=20, pdo=20, note=20, pin=30, sibling=60, multi=40, lookup=120, prose=58, abstain=20, clarify=12)
PER_TABLE = 2


def family(doc):
    return doc.split('-')[0]


def pools():
    chunks = [json.loads(l) for l in build_hr.CHUNKS.read_text().splitlines()]
    v4 = {(t['doc_id'],t['table']):t for t in build_hr.build()['tables']}
    pin = {(t['doc_id'],t['table']) for t in build_hr.build(1)['tables'] if 'pin' in t['rules']}
    every = [t for t,_ in build_hr.locate(chunks)]
    norm = lambda s: re.sub(r'\s+','',s).casefold().strip('|')
    where = defaultdict(set)
    for t in every:
        where[norm(t['header'])].add((family(t['doc_id']),t['section']))
    free = [t for t in every if (t['doc_id'],t['table']) not in v4 and (t['doc_id'],t['table']) not in pin and t['rows']>=3]
    keep = lambda t: {k:t[k] for k in ('doc_id','table','pages','title','header','rows')}
    out = {k:[keep(t)|dict(lines=t['station']) if k=='dip' and t['station'] else keep(t) for t in v4.values()
              if k in t['rules'] or k=='dip' and t['station']] for k in ('dip','pdo','note')}
    out['pdo'] = [t for t in out['pdo'] if 'note' not in v4[t['doc_id'],t['table']]['rules']]
    out['pin'] = [keep(t) for t in every if (t['doc_id'],t['table']) in pin and (t['doc_id'],t['table']) not in v4]
    out['sibling'] = [keep(t) for t in free if norm(t['header']) and len(where[norm(t['header'])])>1]
    out['multi'] = [keep(t) for t in free if t['header'].strip().strip('|').count('|')>=3]
    out['lookup'] = [keep(t) for t in free]
    out['prose'] = [dict(doc_id=c['doc_id'],chunk=c['chunk_id'],pages=[c['pages'][0],c['pages'][-1]],title=c['section_title'])
                    for c in chunks if '|' not in c['text'] and len(c['text'])>=200]
    docs = sorted({c['doc_id'] for c in chunks})
    out['abstain'] = out['clarify'] = [dict(doc_id=d) for d in docs]
    return out


def draw(source, n, rng, used):
    """n slots and n spares: manuals in turn, a table at most PER_TABLE times across all categories."""
    by_doc = defaultdict(list)
    for t in source:
        by_doc[t['doc_id']].append(t)
    for v in by_doc.values():
        rng.shuffle(v)
    docs = sorted(by_doc)
    rng.shuffle(docs)
    got = []
    cap = 1
    key = lambda t: (t['doc_id'],t.get('table',t.get('chunk')))
    while len(got)<2*n:
        before = len(got)
        for d in docs:
            t = next((t for t in by_doc[d] if key(t)==(d,None) or used[key(t)]<cap),None)
            if t and len(got)<2*n:
                used[key(t)] += 1
                got.append(t)
                by_doc[d].append(by_doc[d].pop(by_doc[d].index(t)))
        if len(got)==before:
            cap += 1
            if cap>PER_TABLE:
                break
    if len(got)<n:
        raise SystemExit(f'{len(got)} tables for {n} slots')
    return got[:n],got[n:]


def main(out):
    rng = random.Random(SEED)
    used = Counter()
    source = pools()
    slots, spares = [], {}
    for k,n in QUOTA.items():
        a,b = draw(source[k],n,rng,used)
        slots += [dict(cat=k,source=t) for t in a]
        spares[k] = b
    rng.shuffle(slots)
    for i,s in enumerate(slots):
        s['slot'] = f'G5f-{i+1:03}'
        s['lang'] = 'en' if i%20<7 else 'zh'
    out.mkdir(parents=True)
    for a in range(AUTHORS):
        mine = [s for i,s in enumerate(slots) if i%AUTHORS==a]
        (out/f'slots_{a+1}.json').write_text(json.dumps(dict(slots=mine,spares={k:v[a::AUTHORS] for k,v in spares.items()}),ensure_ascii=False,indent=1))
    print(json.dumps(dict(seed=SEED,list_sha256=hr.load()['list_sha256'],pool={k:len(v) for k,v in source.items()},
                          slots=Counter(s['cat'] for s in slots),spares={k:len(v) for k,v in spares.items()},
                          lang=Counter(s['lang'] for s in slots),docs=Counter(s['source']['doc_id'] for s in slots)),ensure_ascii=False,indent=1))


if __name__=='__main__':
    main(Path(sys.argv[1]))
