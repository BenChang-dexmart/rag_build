"""DEXRAG_MVP=3 python -m eval.h1.measure [--pytest BEFORE AFTER [BEFORE AFTER ...]]

Replays the stored e1 run through the H1 exit (CPU only), once as stored and once with K1 (DEXRAG_EVQUOTE=1), and writes
result.json, result.md, the re-grading pack judge_pack_v3.jsonl and its key judge_key_v3.json. The version 2 run it is
compared with is commit cbf9ff9 and the pack graded on 2026-12-19."""
import argparse
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

os.environ.update(DEXRAG_EVCTX='1',DEXRAG_TWIN='0',DEXRAG_EVQUOTE='0')
import build_hr
import flow
import hr
import infer_scope
import mvp4
import scope
import series_check

OUT = Path(__file__).parent
ROOT = Path('/data/Dexmart/rag')
labels = json.loads((ROOT/'docs/briefs/2026-12-17/e1/e1_labels.json').read_text())['e1']
STORED = ROOT/'gpu_job/e1/e1/replay/matrix.jsonl'
matrix = {x['id']:x for x in map(json.loads,STORED.open())}
refs = {x['id']:x for p in [*sorted(Path('eval').glob('*/dev_*.jsonl')),Path('eval/mvp3_dev.jsonl')]
        if p.name!='dev_input.jsonl' for x in map(json.loads,p.open()) if x.get('id') in matrix}
assert matrix.keys()==refs.keys()==labels.keys()
graded = {i for i,v in labels.items() if v['ok'] is not None}
ok = {i for i,v in labels.items() if v['ok']}
passed = ok | {i for i,v in labels.items() if v['vA'] in ('partial','correct') and v['vB']=='partial'}
errors = {i for i,v in labels.items() if v['fe2']}
assert list(map(len,(matrix,graded,ok,passed,errors)))==[728,619,561,590,3]
reg = hr.load()
chunks = reg['chunks']

# fable-h1c.md section 3 (2026-12-19). Registered before the run; a different number is reconciled, not tuned.
COMMON = dict(F2=0, F3=[], F4=47, F5=['dc-004','dn-008','ls-025','ls-027','ls-030'], F7=['dd-004','mvp3-052','mvp3-144'],
              F8=589, F9=0, F10=[61,61])
MISSED = dict(missed=['dn-017','dn-018','dn-020','dn-021'],both_wrong=0)
REGISTERED = {
    'stored': COMMON|dict(
        F1=dict(total=61,answer=55,abstain=6,classes=dict(dip=11,note=23,pdo=36)),
        F6a=dict(answered=573,rechecked=573,bound=55,leaked=[]), F6b=dict(hit=52,of=56,**MISSED)),
    'combined': COMMON|dict(
        F1=dict(total=61,answer=56,abstain=5),
        F6a=dict(answered=578,rechecked=578,bound=56,leaked=[]), F6b=dict(hit=53,of=57,**MISSED))}
K1 = ['dc-004','dn-024','dsc-004','dt-028','g3d-021','g4d-023','mvp3-231']
ADDED = ['do-012','do-016','dp-016','ds2-012','ds2-025','ds2-026','rq-013']
DROPPED = ['dc-030','g3d-014','mvp3-081','mvp3-138','rq-019']
SEED = 20261220
V2_COMMIT = 'cbf9ff9'
V1_SHA256 = 'f8e8d9d94a783b7390ad056082b142b3fbfb20103734a0831c203ab2da02d513'  # hr_registry.json before version 2
BLIND = ROOT/'gpu_job/h1b/judge/blind.jsonl'  # the version 2 replies as they were graded


def digest(i):
    tr = matrix[i]['fact']['trace']
    if 'llm_raw' not in tr:
        return None
    ps = hr.passages(tr['chunk_ids'])
    q = refs[i]['question']
    if not scope.named(q,tr['route']):
        ps = series_check.mark_same(ps,series_check.verdict(q))
    fn = infer_scope.s1_messages if 's1' in tr else mvp4.messages
    return hashlib.sha256(json.dumps(fn(q,ps),ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def gold(ref):
    hits = {}
    for g in ref.get('gold') or ref.get('evidence') or []:
        d,p = g['doc_id'],g['page']
        q = g.get('quote') or g.get('text')
        c = dict(doc_id=d,pages=[p,p],text='\n'.join(l for page,_,l in mvp4.src_lines(d) if page==p))
        for key,rules in hr.bind(c,q,fallback=False).items():
            hits.setdefault((d,p),set()).update(rules)
    return [dict(doc_id=d,page=p,rules=sorted(rules)) for (d,p),rules in hits.items()]


def replay(i,row):
    saved = row['reply']
    before = json.dumps(saved)
    q = refs[i]['question']
    engine = SimpleNamespace(replay=True)
    os.environ['DEXRAG_HR']='0'
    off = json.dumps(flow.ask(engine,q,fact=saved))==before
    os.environ['DEXRAG_HR']='1'
    out = flow.ask(engine,q,fact=saved)
    h = out.get('handoff',{})
    tables = h.get('tables',[])
    g = gold(refs[i])
    covered = any(t['doc_id']==x['doc_id'] and t['pages'][0]<=x['page']<=t['pages'][1] for x in g for t in tables)
    clean = True
    if h:
        lg = mvp4.lang(q)
        body = [hr.intro(h['class'],lg)]
        for t in tables:
            source = {l for _,_,l in mvp4.src_lines(t['doc_id'])}
            clean &= all(l in source for l in t['text'].splitlines())
            body.append(hr.caption(t,lg)+'\n'+t['text'])
        clean &= not out['claims'] and out['reply']=='\n\n'.join(body)
    # The live hook sees fact before the controller. Verify the saved final-reply
    # population agrees with that decision even on controller substitutions.
    fact = row['fact']
    live = flow.ask(engine,q,fact=fact)
    live_match = live.get('handoff')==out.get('handoff')
    triggers = []
    if h:
        for c,x in hr.citations(saved):
            quote = x.get('quote') or ''
            keys = hr.bind(c,quote,x.get('text',''))
            if not keys:
                continue
            norm = mvp4.mvp_index.ws(quote)
            unique = bool(norm and (mvp4.passage_row(c,norm)[0] or
                          len([s for *_,s in mvp4.quoted_rows(c,norm,x.get('text',''))
                               if s in mvp4.mvp_index.ws(c['text'])])==1))
            triggers.append(dict(chunk=c['chunk_id'],binding='row' if unique else 'passage',
                                 tables=[list(k) for k in keys]))
    return dict(text=out['reply'],live_match=live_match,triggers=triggers,status=saved['status'],gold=g,classes=h.get('class',[]),covered=covered,
                tables=[{k:v for k,v in t.items() if k!='text'} for t in tables],
                off=off,on=bool(h) or json.dumps(out)==before,clean=clean,
                prompt=digest(i)==matrix[i]['prompt_sha256'],ok=i in ok,passed=i in passed,
                cites=[c['chunk_id'] for c,x in hr.citations(saved)] if h or g else [])


def recheck(i,row):
    """F6a without hr.apply() or hr.citations(): check the raw model output again, so every kept sentence still has the
    passage number the model gave, and bind it there. None when the model was not called."""
    trace = row['fact']['trace']
    if 'llm_raw' not in trace:
        return None
    ps = hr.passages(trace['chunk_ids'])
    ans = mvp4.answer(dict(question=refs[i]['question']),dict(text=trace['llm_raw']),ps,
                      route='s1' if 's1' in trace else 'fact')
    key = lambda x,pages: (x['text'],x['quote'],tuple(pages))
    same = [key(x,x['cite'][1:]) for x in ans['claims']]==[key(x,x['pages']) for x in row['fact']['claims']]
    bound = any(hr.bind(ps[x['passage']-1],x['quote'],x['text']) for x in ans['claims'])
    return dict(same=same,bound=bound)


def quoted(i,row):
    """The table rows an unrouted answer quoted, and whether registry versions 3 and 2 hold them."""
    old = {(t['doc_id'],t['table']) for t in build_hr.build(2)['tables']}
    out = []
    for c,x in hr.citations(row['reply']):
        rows = hr.source_rows(c,x['quote'],x['text'])
        if not rows:
            out.append(dict(doc_id=c['doc_id'],page=x['pages'][0],table=None,row=x['quote'],v3=False,v2=False))
        for n,k in rows:
            page,_,raw = mvp4.src_lines(c['doc_id'])[k]
            out.append(dict(doc_id=c['doc_id'],page=page,table=n,line=k,row=raw,title=mvp4.row_tables(c['doc_id'])[n]['title'],
                            v3=(c['doc_id'],n) in reg['tabs'],v2=(c['doc_id'],n) in old))
    return [x for k,x in enumerate(out) if x not in out[:k]]


def equivalent(t,g):
    """Require a bilingual document pair and corresponding section or connector rows."""
    doc = t['doc_id']
    other = g['doc_id']
    if not doc.endswith(('-zh','-en')) or other != doc[:-2]+('en' if doc.endswith('-zh') else 'zh'):
        return False
    def heading(s):
        match = re.match(r'\d+(?:\.\d+)+',s)
        return match and match[0]
    a = heading(t['title'])
    for u in reg['tables']:
        if u['doc_id']!=other or not u['pages'][0]<=g['page']<=u['pages'][1]:
            continue
        b = heading(u['title'])
        if a and b and (a==b or a.startswith(b+'.') or b.startswith(a+'.')):
            return True
    if 'pin' in g['rules']:
        def pins(d,start,end):
            return {tuple(raw.strip('|').replace(' ','').split('|')[:2])
                    for page,_,raw in mvp4.src_lines(d) if start<=page<=end and re.match(r'^\| *\d+ *\| *[A-Za-z]',raw)}
        return len(pins(doc,*t['pages']) & pins(other,g['page'],g['page']))>=2
    return False


def required(hand):
    e4 = json.loads(Path('eval/e1/result.json').read_text())['inventory']['E4']
    missing = []
    for k,j in e4:
        c = chunks[k]
        if not any('note' in v for v in hr.bind(c,c['text'].splitlines()[j-1],fallback=False).values()):
            missing.append([k,j])
    mandatory = {('dev-ss','s015'),('dev-ss','s016'),('canopen-zh','s051'),('canopen-en','s049')}
    missing.extend(sorted(mandatory-{(t['doc_id'],t['section']) for t in reg['tables'] if 'dip' in t['rules']}))
    parts = [k for k,c in chunks.items() if c['doc_id'] in ('canopen-zh','canopen-en')
             and any(re.match(r'13\.(2\.2|4)\b',s) for s in c['section_path']) and '|' in c['text']]
    assert parts
    missing.extend(sorted(set(parts)-{k for t in reg['tables'] if 'pdo' in t['rules'] for k in t['chunks']}))
    missing.extend(sorted({'ds2-001','do-010','ds2-007','dc-004'}-hand))
    return dict(e4=len(e4),mapping=parts,total=len(e4)+len(parts)+8,missing=missing)


def changes():
    """Version 2 -> version 3, as the set of tables in each kind of change."""
    old,new = ({(t['doc_id'],t['table']):t for t in build_hr.build(v)['tables']} for v in (2,3))
    dip = lambda t: bool(t) and ('dip' in t['rules'] or bool(t['station']))
    out = dict(
        new_pdo=[k for k,t in new.items() if 'pdo' in t['rules'] and not (k in old and 'pdo' in old[k]['rules'])],
        new_dip=[k for k,t in new.items() if dip(t) and not dip(old.get(k))],
        rows_only=[k for k,t in new.items() if t['station'] and k in old and 'dip' in old[k]['rules']],
        removed=[k for k in old if k not in new])
    touched = set().union(*map(set,out.values()))
    assert all(old[k]['rules']==new[k]['rules'] for k in new if k not in touched)
    assert [len(v) for v in out.values()]==[15,9,11,71]
    assert sum(len(old[k]['station']) for k in out['removed'])==71
    return out,old


# fable-h1c.md 6.1, part B: the population of unregistered tables, wider than the registry's own expressions
WIDE = dict(pdo=re.compile(r'PDO|Mapping|映射|對應|Multi[- ]?CMD|1[6A][0-9A-F]{2}h',re.I),
            dip=re.compile(r'SW\s?\d|switch|開關|撥|jumper|跳線|站號|局號|Node[- ]?ID|Slave[- ]?ID|Slave address|從站|CAN[- /]?ID|通訊\s*ID',re.I),
            note=re.compile(r'reserved|only for|僅|適用',re.I))
FRAME = re.compile(r'Slave\s*ID|Slave address|從站位址(?:\s*\(ID\))?|從站',re.I)  # a message-format table has it as a whole cell


def audit():
    docs = json.loads(Path('corpus_v3/docs.json').read_text())['docs']
    every = {(t['doc_id'],t['table']):t for t in build_hr.inventory(list(chunks.values()))}
    paths = {(c['doc_id'],f"s{c['section_index']:03}"):' '.join(c['section_path']) for c in chunks.values()}
    v2 = json.loads(subprocess.run(['git','show',f'{V2_COMMIT}:eval/h1/result.json'],check=True,capture_output=True).stdout)
    seen = {(t['doc_id'],t['table']) for k in ('registered','near') for t in v2['audit'][k]}
    assert len(seen)==60
    diff,old = changes()
    rng = random.Random(SEED)

    def item(k,**kw):
        t = every[k]
        sl = mvp4.src_lines(k[0])
        return dict(doc_id=k[0],pdf=Path(docs[k[0]]['source_pdf']).name,pages=t['pages'],table=k[1],title=t['title'],
                    registered=sorted(t['rules']) or (['dip（只登記列）'] if t['station'] else []),
                    rows=[[sl[i][0],sl[i][2]] for i in t['station']],**kw)

    def wide(k):
        t = every[k]
        sl = mvp4.src_lines(k[0])
        tab = mvp4.row_tables(k[0])[k[1]]
        text = '\n'.join([t['title'],paths.get((k[0],t['section']),''),*build_hr.caption(sl,tab['first']),
                          *(raw for _,_,raw in sl[tab['first']:tab['last']+1])])
        return [c for c,rx in WIDE.items() if rx.search(text)]
    frame = lambda k: any(FRAME.fullmatch(c) for i in mvp4.row_tables(k[0])[k[1]]['rows']
                          for c in build_hr.lookup_v3.cells(mvp4.src_lines(k[0])[i][2]))
    part_a = [item(k,kind=kind) for kind in ('new_pdo','new_dip','rows_only') for k in diff[kind]]
    out = rng.sample(sorted(set(diff['removed'])-seen),10)
    part_a += [item(k,kind='removed') for k in sorted(out)]
    used = seen|{(x['doc_id'],x['table']) for x in part_a}
    pool = sorted(k for k,t in every.items() if (t['rules'] or t['station']) and k not in used)
    picked = rng.sample(pool,min(20,len(pool)))
    part_b = [item(k,kind='registered') for k in sorted(picked)]
    rest = {k:wide(k) for k,t in sorted(every.items()) if not t['rules'] and not t['station']}
    rest = {k:v for k,v in rest.items() if v}
    quota = dict(pdo=15,dip=15,note=10)
    for n in range(20-len(picked)):
        quota[list(quota)[n%3]] += 1
    used |= set(picked)
    for c,n in quota.items():
        pool_c = [k for k,v in rest.items() if c in v and k not in used]
        rng.shuffle(pool_c)
        take = []
        for k in pool_c:
            if len(take)<n and not (c=='dip' and frame(k) and sum(map(frame,take))>=4):
                take.append(k)
        assert len(take)==n
        used |= set(take)
        part_b += [item(k,kind=c,frame=frame(k)) for k in sorted(take)]
    assert len({(x['doc_id'],x['table']) for x in part_a+part_b})==len(part_a)+len(part_b)==105
    figures = []
    for doc in sorted({c['doc_id'] for c in chunks.values()}):
        source = Path('corpus_v3/src',doc+'.md').read_text()
        for match in re.finditer(r'<!-- fig ([^>]+)-->((?s:.*?))<!-- /fig -->',source):
            prose = '\n'.join(l for l in match[2].splitlines() if not l.strip().startswith('|'))
            if build_hr.SWITCH.search(prose):
                figures.append(match[1].strip())
    return dict(seed=SEED,part_a=part_a,part_b=part_b,quota=quota,registered_pool=len(pool),removed_pool=len(set(diff['removed'])-seen),
                population=dict(total=len(rest),**{c:sum(c in v for v in rest.values()) for c in WIDE}),figure_blocks=figures)


def statistics():
    tabs = reg['tables']
    counts = {}
    for k in hr.NAMES:
        sizes = [t['rows'] if k in t['rules'] else len(t['station']) for t in tabs
                 if k in t['rules'] or k=='dip' and t['station']]
        counts[k]=dict(tables=len(sizes),rows=sum(sizes))
    n = sum(t['rows'] if t['rules'] else len(t['station']) for t in tabs)
    return dict(sha256=reg['sha256'],version=reg['version'],tables=len(tabs),station_only=sum(not t['rules'] for t in tabs),rows=n,total=reg['total'],
                fraction=n/reg['total'],classes=counts)


def ledger(source,registered):
    """F1-F10 for one set of replies. source: the matrix rows the H1 exit is applied to."""
    rows = {i:replay(i,row) for i,row in source.items()}
    hand = {i for i,r in rows.items() if r['classes']}
    truth = {i for i,r in rows.items() if r['gold']}
    answers = {i for i,r in rows.items() if r['status']=='answer'}
    for i in hand:
        r = rows[i]
        r['bilingual'] = not r['covered'] and any(equivalent(t,g) for t in r['tables'] for g in r['gold'])
    good = {i for i in hand if rows[i]['covered'] or rows[i]['bilingual']}
    upper = len((passed-hand)|(graded&good))
    need = required(hand)
    diff = {k:[i for i,r in rows.items() if not r[k]] for k in ('off','on','prompt','clean')}
    missed = sorted((truth&answers)-hand)
    again = {i:recheck(i,row) for i,row in source.items()}
    live = {i for i,row in source.items() if row['fact']['status']=='answer'}
    valid = {i for i in live if again[i] and again[i]['same']}
    bound = {i for i in valid if again[i]['bound']}
    stats = statistics()
    f6a = dict(answered=len(live),rechecked=len(valid),bound=len(bound),not_rechecked=sorted(live-valid),
               leaked=sorted(bound-hand),handed_not_bound=sorted((hand&valid)-bound))
    status = Counter(rows[i]['status'] for i in hand)
    values = dict(
        F1=dict(total=len(hand),answer=status['answer'],abstain=status['abstain'],
                classes=dict(sorted(Counter(k for i in hand for k in rows[i]['classes']).items()))),
        F2=len(hand&errors), F3=need['missing'], F4=len(hand&ok), F5=sorted((graded-passed)&good),
        F6a={k:f6a[k] for k in ('answered','rechecked','bound','leaked')},
        F6b=dict(hit=len(hand&truth&answers),of=len(truth&answers),missed=missed,
                 both_wrong=sum(labels[i]['vA']==labels[i]['vB']=='wrong' for i in missed)),
        F7=sorted(hand-truth), F8=upper, F9=len(set(diff['off']+diff['on']+diff['prompt'])),
        F10=[len(hand)-len(diff['clean']),len(hand)])
    within = dict(F1=len(hand)<=150 and stats['fraction']<=.35, F2=not diff['on'] and not diff['clean'], F3=not values['F3'],
                  F6a=not f6a['leaked'] and valid==live, F6b=values['F6b']['both_wrong']==0, F7=len(values['F7'])<=6,
                  F8=upper>=589, F9=values['F9']==0, F10=not diff['clean'])

    def equal(name):
        if name not in registered:
            return None
        want,got = registered[name],values[name]
        if isinstance(want,int) and isinstance(got,list):
            got = len(got)
        return {k:got[k] for k in want}==want if isinstance(want,dict) else got==want
    metrics = {k:dict(value=v,registered=registered.get(k),equal=equal(k),within=within.get(k)) for k,v in values.items()}
    return dict(metrics=metrics,f6a=f6a,f6b={i:quoted(i,source[i]) for i in missed},required=need,
                usable_classes=Counter(k for i in hand&ok for k in rows[i]['classes']),
                live_differences=[i for i,x in rows.items() if not x['live_match']],
                handoffs=sorted(hand),wrong=values['F7'],missed=missed,other_unrouted=sorted(truth-answers-hand),
                gold_handoffs=len(hand&truth),wrong_table=sorted((hand&truth)-good),
                bilingual=sorted(i for i in hand if rows[i]['bilingual']),
                lost=sorted((passed&hand)-good),gained=values['F5'],direct=len(passed-hand),
                ungraded=sorted(hand-graded),violations=diff,rows=rows)


def rerun(evctx,evquote):
    """The stored raw outputs through the current checker, DEXRAG_HR off; a new directory every time."""
    with tempfile.TemporaryDirectory() as work:
        out = Path(work,'k1')
        subprocess.run([sys.executable,'-m','eval.replay.replay','--matrix',str(STORED),'--think','off','--dry-check',
                        '--index-root','.','--out',str(out)],check=True,stdout=subprocess.DEVNULL,
                       env=os.environ|dict(DEXRAG_MVP='3',DEXRAG_EVCTX=evctx,DEXRAG_EVQUOTE=evquote,DEXRAG_HR='0'))
        rows = {x['id']:x for x in map(json.loads,(out/'matrix.jsonl').open())}
        total = json.loads((out/'summary.json').read_text())['ALL']
    assert list(rows)==list(matrix)
    return rows,{k:total[k] for k in ('exact','fact_exact')}


def reply_changes(rows):
    claims = lambda r: [(x['text'],x['quote'],x['pages']) for x in r['claims']]
    return sorted(i for i in matrix if any(
        a['status']!=b['status'] or a['reply']!=b['reply'] or claims(a)!=claims(b)
        for a,b in ((matrix[i][k],rows[i][k]) for k in ('fact','reply'))))


def judge_pack(combined):
    """The re-grading pack (fable-h1c.md 6.2), in the earlier pack's form: the new hand-offs and seven controls drawn from
    the unchanged ones. The key says which is which."""
    blind = {x['id']:x for x in map(json.loads,BLIND.open())}
    before = {i for i,v in json.loads((OUT/'judge_key.json').read_text()).items() if 'handoff' in v}
    hand = set(combined['handoffs'])
    text = lambda i: combined['rows'][i]['text']
    added,dropped,kept = sorted(hand-before),sorted(before-hand),sorted(hand&before)
    differ = [i for i in kept if text(i)!=blind[i]['R1']]
    controls = random.Random(SEED).sample(sorted(set(kept)-set(differ)),7)
    key = {i:'new' for i in added}|{i:'changed' for i in differ}|{i:'control' for i in controls}
    order = sorted(key)
    random.Random(SEED).shuffle(order)
    pack = [dict(id=i,set=matrix[i]['set'],question=refs[i]['question'],
                 reference=json.dumps({k:v for k,v in refs[i].items() if k not in ('id','question','lang')},ensure_ascii=False),
                 R1=text(i)) for i in order]
    for x in pack:
        leak = re.search(r'DEXRAG|hr_handoff|EVQUOTE|EVCTX|llm_raw|"verdict"|fact_error',json.dumps(x))
        assert not leak,(x['id'],leak)
        assert all(x.values()) and x.keys()==next(iter(blind.values())).keys()
        assert key[x['id']]!='control' or x==blind[x['id']]
    with (OUT/'judge_pack_v3.jsonl').open('w') as f:
        f.writelines(json.dumps(x,ensure_ascii=False)+'\n' for x in pack)
    (OUT/'judge_key_v3.json').write_text(json.dumps({i:key[i] for i in sorted(key)},indent=1)+'\n')
    return dict(count=len(pack),seed=SEED,added=added,dropped=dropped,kept=len(kept),differ=differ,
                dropped_differ=[i for i in dropped if text(i)!=matrix[i]['reply']['reply']],
                gold_handoffs=combined['gold_handoffs'])


def failures(text):
    return sorted({re.sub(r' - .*','',x) for x in text.splitlines() if x.startswith(('FAILED ','ERROR ','SUBFAILED'))})


def test_record(before,after):
    out = {k:dict(summary=p.read_text().strip().splitlines()[-1],failures=failures(p.read_text()))
           for k,p in (('before',before),('after',after))}
    a,b = (set(out[k]['failures']) for k in ('before','after'))
    return out|dict(added=sorted(b-a),gone=sorted(a-b))


def verdict(runs):
    """What the metrics say, per run: numbers off the registered ones and lines not met."""
    out = []
    for name,r in runs.items():
        out += [f'{name} {k} 與登記值不同' for k,m in r['metrics'].items() if m['equal'] is False]
        out += [f'{name} {k} 未達過關線' for k,m in r['metrics'].items() if m['within'] is False]
    return out


LINES = dict(F1='≤150 題且登記列 ≤35%',F2='不得新增',F3='缺漏 0',F6a='漏轉 0',F6b='漏轉且兩位評審都判錯 0（召回率只照實報）',F7='≤6',
             F8='≥589/619',F9='0',F10='100%')


def shown(k,v):
    if v is None:
        return '未登記'
    if k=='F1':
        text = f"{v['total']}（作答 {v['answer']}、拒答 {v['abstain']}）"
        return text+('；'+'、'.join(f'{a} {b}' for a,b in v['classes'].items()) if 'classes' in v else '')
    if k=='F6b':
        text = f"{v['hit']}/{v['of']}＝{v['hit']/v['of']:.1%}"
        return text+(f"；漏轉 {'、'.join(v['missed'])}；兩位都判錯 {v['both_wrong']}" if 'missed' in v else '')
    if k=='F6a':
        return f"重核 {v['rechecked']}/{v['answered']}，綁到登記冊 {v['bound']}，漏轉 {len(v['leaked'])}"
    if k=='F10':
        return f'{v[0]}/{v[1]}'
    if isinstance(v,list):
        return f'{len(v)}'+(f"（{'、'.join(map(str,v))}）" if v else '')
    return f'{v}'+{'F2':'/3','F4':'/561','F8':'/619'}.get(k,'')


def report(r):
    runs = {'存檔':r['stored'],'合併':r['combined']}
    off = verdict(runs)
    cell = lambda x: str(x).replace('\\|','|').replace('|','\\|').replace('\n',' ')
    yes = lambda x: {True:'是',False:'**否**',None:'—'}[x]
    recall = shown('F6b',{k:r['stored']['metrics']['F6b']['value'][k] for k in ('hit','of')})
    old_line = lambda v: '達到' if v['hit']/v['of']>=.95 else '不過'
    calls = sum('llm_raw' in x['fact']['trace'] for x in matrix.values())
    md = ['# H1 CPU 帳（登記冊 v3：dip、pdo、note）','',
          '**'+(f'CPU 帳全部與登記值相同，2026-12-19 的過關線全部達到；F6b gold 召回 {recall}，原 95% 門檻{old_line(r['stored']['metrics']['F6b']['value'])}。第二次看圖抽核與重評未做，未凍結。' if not off else '未過：'+'；'.join(off)+'。')+'**',
          '','全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果；沒有讀封存題。分支 h1，接在 cbf9ff9 之後，未 commit。規格：`docs/briefs/2026-12-19/fable-h1c.md`。',
          '「存檔」＝e1 存檔回覆開 `DEXRAG_HR=1`；「合併」＝再開 `DEXRAG_EVQUOTE=1`，由現行 `mvp4.check()` 重新核對同一批 `llm_raw`。',
          f"基準：{len(matrix)} 題，已評 {len(graded)}，可用 {len(ok)}，通過 {len(passed)}，確認事實錯誤 {len(errors)}（{'、'.join(sorted(errors))}）。"]
    off_runs = r['switches_off']
    md += ['','重放（不經轉人工，`DEXRAG_HR`、`DEXRAG_EVQUOTE` 都關）：','',
           f"- e1 存檔當時的設定（`DEXRAG_EVCTX=1`）：{off_runs['as_stored']}；登記 exact 728、fact_exact 716。",
           f"- 三個開關全關（`DEXRAG_EVCTX` 也關）：{off_runs['all_off']}；與存檔不同的題：{'、'.join(off_runs['all_off_differs']) or '無'}。"
           '存檔是開著 `DEXRAG_EVCTX` 跑出來的，差別來自那個開關；cbf9ff9 在同樣設定下的回覆與這次完全相同。']
    for name,x in runs.items():
        md += ['',f'## {name}','','|項目|實測|登記值|相等|過關線|達到|','|---|---|---|---|---|---|']
        for k,m in x['metrics'].items():
            md.append(f"|{k}|{shown(k,m['value'])}|{shown(k,m['registered'])}|{yes(m['equal'])}|{LINES.get(k,'只報告')}|{yes(m['within'])}{'；原 95% 線 **'+old_line(m['value'])+'**' if k=='F6b' else ''}|")
        a = x['f6a']
        md += ['',f"- F6a：作答 {a['answered']} 題，重新核對 `llm_raw` 後句子、引文、頁碼與存檔完全相同 {a['rechecked']} 題；其中綁到登記冊 {a['bound']} 題，"
                  f"未轉人工 {len(a['leaked'])} 題。反向：轉人工但這條路徑綁不到 {len(a['handed_not_bound'])} 題"
                  f"{'（'+'、'.join(a['handed_not_bound'])+'）' if a['handed_not_bound'] else ''}；無法重核 {len(a['not_rechecked'])} 題"
                  f"{'（'+'、'.join(a['not_rechecked'])+'）' if a['not_rechecked'] else ''}。",
               f"- 轉人工題中 gold 在登記冊 {x['gold_handoffs']} 題；原可用被轉的類別 {dict(x['usable_classes'])}；不轉而直接通過 {x['direct']} 題；未評分 {len(x['ungraded'])} 題。",
               f"- 控制器之前的回覆與最終回覆，附表不同的題：{'、'.join(x['live_differences']) or '無'}。"]
        for key,label in [('wrong','誤轉'),('missed','作答漏轉'),('other_unrouted','其他未轉（反問或拒答）'),('wrong_table','轉人工未涵蓋 gold 頁'),
                          ('bilingual','中英對應'),('lost','扣分'),('gained','吸收')]:
            md.append(f"- {label}（{len(x[key])}） "+'、'.join(x[key]))
    md += ['',f"合併與存檔的差別：K1 改變 {len(r['k1_changed'])} 題（{'、'.join(r['k1_changed'])}），與登記{'相同' if r['k1_changed']==K1 else '**不同**'}；"
              "其餘題的回覆與存檔逐字相同。F8 裡這些題沿用舊評分（舊回覆的判決），要等盲評。",
           '','## F6b 漏轉題：實引列與登記狀態','',
           f"召回 {recall}，原門檻 ≥95%：**{old_line(r['stored']['metrics']['F6b']['value'])}**（2026-12-19 撤回，改看 F6a 與「漏轉且答錯」）。",
           '下表是引擎綁定到的每一列（含整段退路）；「v3」「v2」是該表在不在登記冊。','',
           '|題號|兩位評審|gold 在登記冊的位置|實引文件、頁、表序、原始行|表標題|實引列|v3|v2|','|---|---|---|---|---|---|---|---|']
    inside = {True:'在',False:'不在'}
    for i,found in r['stored']['f6b'].items():
        where = '、'.join(f"{g['doc_id']} p{g['page']}" for g in r['stored']['rows'][i]['gold'])
        for x in found:
            x = dict(title='引文與它所在的段落都沒有表格列，整段退路也綁不到任何表') | x
            where_row = '不是表格列' if x['table'] is None else f"表 {x['table']} 行 {x['line']}"
            row = f"{x['doc_id']} p{x['page']} {where_row}|{cell(x['title'])}|{cell(x['row'])}|{inside[x['v3']]}|{inside[x['v2']]}"
            md.append(f"|{i}|{labels[i]['vA']}／{labels[i]['vB']}|{where}|{row}|")
    md += ['','## 口徑','',
           '- F2：轉人工的 3 題確認事實錯誤數；「新增」看兩件事：未轉題回覆與輸入相同、轉人工回覆表外只有固定句。語料與 PDF 的差異不在內。',
           f"- F3：四張指定表、{len(r['stored']['required']['mapping'])} 個映射分段、E4 {r['stored']['required']['e4']} 列、四題指定題。",
           '- F6a：不經 `hr.apply()` 與 `hr.citations()`，由 `mvp4.answer()` 重核 `llm_raw`，用模型自己寫的段號直接呼叫 `hr.bind()`；綁定函式本身是共用的。',
           '- F8：頁級估計。轉人工要 gold 登記且附表涵蓋該頁，或同文件另一語言版的對應章節；未轉題沿用舊評分；未評題不進分母。以盲評定案。',
           f'- F9：開關關與存檔相同、開關開未觸發題與輸入相同、{calls} 個 prompt 雜湊不變（另 {len(matrix)-calls} 題沒有呼叫模型）。',
           '- `equivalent()` 的 pin 分支在 v3 用不到，屬比對規則，沒有動。']
    s = r['registry']
    md += ['','## 登記冊','',f"規則 v{s['version']}，chunks SHA256 `{s['sha256']}`。{s['tables']} 張表，{s['rows']}/{s['total']} 列（{s['fraction']:.2%}，上限 35%）。其中 {s['station_only']} 張只登記個別列（開關列，或參數表裡設定站號的列）。啟動時另比對 `corpus_v3/src` 28 本的 SHA256。",
           '','|類別|表|列|','|---|---|---|']
    md += [f"|{k}|{v['tables']}|{v['rows']}|" for k,v in s['classes'].items()]
    md += ['',f"`build_hr.py --version 1`、`--version 2` 仍可重建到別的路徑（v1 SHA256 `{r['v1_sha256']}`，"
              f"{'與當時逐位元相同' if r['v1_sha256']==V1_SHA256 else '**與當時不同**'}），但 `hr.load()` 只收 version 3。"]
    c,p = r['changes'],r['pack']
    listed = lambda ks: '；'.join(f"{d} {'、'.join(str(n) for e,n in ks if e==d)}" for d in dict.fromkeys(d for d,_ in ks))
    ids = lambda xs: '、'.join(xs) or '無'
    md += ['','## v2→v3 變動表','','|變動|張數|表號|','|---|---|---|']
    md += [f"|{label}|{len(c[k])}|{listed(c[k])}|" for k,label in
           [('new_pdo','新增 pdo'),('new_dip','新增 dip'),('rows_only','整張改成只登記列'),('removed','移出（訊息格式的 Slave ID 列，共 71 列；規格寫的 83 是格數，同一列有兩格寫 Slave ID 時算了兩次）')]]
    md += ['','|回覆（合併設定，對 12-19 盲評包）|則數|題號|','|---|---|---|',
           f"|新增轉人工|{len(p['added'])}（登記{'相同' if p['added']==ADDED else ' **不同**'}）|{ids(p['added'])}|",
           f"|不再轉人工|{len(p['dropped'])}（登記{'相同' if p['dropped']==DROPPED else ' **不同**'}）|{ids(p['dropped'])}|",
           f"|仍轉人工|{p['kept']}|與 12-19 盲評包逐字不同：{ids(p['differ'])}|",'',
           f"不再轉人工的回覆與 e1 存檔回覆逐字不同：{ids(p['dropped_differ'])}。"]
    md += ['','## 逐題（存檔）','','|題號|原狀態|類別|判定|附表文件、節與頁|實引段落|','|---|---|---|---|---|---|']
    x = r['stored']
    for i in x['handoffs']+x['missed']:
        y = x['rows'][i]
        kind = ('漏轉' if i in x['missed'] else '誤轉' if i in x['wrong'] else
                '未涵蓋' if i in x['wrong_table'] else '中英對應' if y['bilingual'] else '同頁')
        tables = '、'.join(f"{t['doc_id']} {t['section']} p{t['pages'][0]}–{t['pages'][1]}" for t in y['tables'])
        md.append(f"|{i}|{y['status']}|{','.join(y['classes'])}|{kind}|{tables}|{', '.join(dict.fromkeys(y['cites']))}|")
    md += ['','## 重評包','',f"`judge_pack_v3.jsonl` {p['count']} 則，欄位與 12-19 的盲評包相同，回覆取自合併設定；抽樣與順序種子 {p['seed']}。"
           '分組只寫在 `judge_key_v3.json`，不給評審。',
           f"gold 在登記冊的轉人工 {x['gold_handoffs']} 則（存檔）、{r['combined']['gold_handoffs']} 則（合併）。"]
    a = r['audit']
    row = lambda t: f"|{t['doc_id']}|{t['pdf']}|{t['pages'][0]}–{t['pages'][1]}|{t['table']}|{cell(t['title'])}|"
    md += ['','## PDF 抽核清單 v3（待 Claude 看圖）','',
           f"種子 {a['seed']}。12-19 看過的 60 張不進隨機抽樣（A 的變動表照規格全看）。判定只依 fable-h1c.md 第二節；A、B 由不同的 agent 看圖。"
           f"表外圖文有撥碼標記的 {len(a['figure_blocks'])} 段不在登記冊（已知限制，只報告）。",
           '','### A 全看（35＋10，線：錯 0）','',
           f"移出的訊息格式表從沒看過的 {a['removed_pool']} 張抽 10。只登記列的表，登記的列寫在下一張表。",
           '','|文件|PDF|頁|表序|標題|變動|登記類別|','|---|---|---|---|---|---|---|']
    kinds = dict(new_pdo='新增 pdo',new_dip='新增 dip',rows_only='改成只登記列',removed='移出')
    md += [row(t)+f"{kinds[t['kind']]}|{'、'.join(t['registered']) or '不登記'}|" for t in a['part_a']]
    md += ['','只登記列的表，登記的列：','','|文件|表序|頁|登記的列|','|---|---|---|---|']
    md += [f"|{t['doc_id']}|{t['table']}|{page}|{cell(raw)}|" for t in a['part_a'] for page,raw in t['rows']]
    pop = a['population']
    md += ['',f"### B 隨機 {len(a['part_b'])} 張（線：錯 ≤1，必含清單 0 漏）",'',
           f"登記：A 以外、沒看過的剩 {a['registered_pool']} 張，抽 {sum(t['kind']=='registered' for t in a['part_b'])}。"
           f"未登記：寬字彙母體 {pop['total']} 張（pdo {pop['pdo']}、dip {pop['dip']}、note {pop['note']}，可重複；未扣 A 與看過的），"
           f"抽 {'、'.join(f'{k} {v}' for k,v in a['quota'].items())}。",
           '抽法：同一個亂數產生器依序抽 A 的移出表、登記、pdo、dip、note；抽過的不再抽。登記不足 20 的差額依 pdo、dip、note 輪流補。'
           '寬字彙不分大小寫。訊息格式表＝有一格完全等於 Slave ID、Slave address、從站位址、從站的表，dip 至多 4 張（下表「格式」欄）。',
           '','|文件|PDF|頁|表序|標題|母體|登記類別|格式|','|---|---|---|---|---|---|---|---|']
    md += [row(t)+f"{'登記' if t['kind']=='registered' else '未登記：'+t['kind']}|{'、'.join(t['registered']) or '不登記'}|{'是' if t.get('frame') else ''}|" for t in a['part_b']]
    t = r['tests'][0]
    md += ['','## 測試','','`DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages /data/Dexmart/rag/.venv/bin/python -m pytest --ignore=deploy --ignore=archive -q --tb=no --continue-on-collection-errors`',
           '',*(f"- 第 {n} 輪（{x['before']['summary']} → {x['after']['summary']}）：新增失敗 {'、'.join(x['added']) or '無'}；消失的失敗 {'、'.join(x['gone']) or '無'}。" for n,x in enumerate(r['tests'],1))]
    md += ['','先寫測試：改程式之前跑 `eval/h1/test_h1.py`，10 個失敗、7 個通過（登記冊 v3、五種引列、後續步驟、`hr.load()` 拒絕、引擎拒絕啟動、`mode`）；改完全部通過。其中 lc1-com 表 57 與後續步驟兩個測試，第一次失敗是因為引的列在表 56 也有，換成只有表 57 有的列；後續步驟的測試另在記憶體裡拿掉第二次判定，確認會失敗。',
           'K1 兩列歧義：`eval/k1/test_k1.py::test_e_piece_in_two_different_rows` 已有「規格=5」同時符合兩列的情形，檔案沒有改；在記憶體裡拿掉 `mvp4.pair_rows()` 的歧義分支後，這個測試失敗。',
           '`test_fact2_gpu.py` 的 deadline 測試用 4 秒的牆鐘期限，時好時壞（12-19 的紀錄 64 與 63 failed 就差這一個）；單獨跑，改動前後各 3 次都通過。下面的名單是第 1 輪。']
    for k,label in [('before','改動前（cbf9ff9，同一台機器的暫時 worktree）'),('after','改動後')]:
        md += ['',f'### {label}','',t[k]['summary'],'','```',*t[k]['failures'],'```']
    return '\n'.join(md)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pytest',type=Path,nargs='+')
    args = parser.parse_args()
    tests = [test_record(*p) for p in zip(args.pytest[::2],args.pytest[1::2],strict=True)] if args.pytest else json.loads((OUT/'result.json').read_text())['tests']
    stored = ledger(matrix,REGISTERED['stored'])
    off_rows,all_off = rerun('0','0')
    _,as_stored = rerun('1','0')
    rows,_ = rerun('1','1')
    changed = reply_changes(rows)
    os.environ['DEXRAG_EVQUOTE'] = '1'
    combined = ledger(rows,REGISTERED['combined'])
    result = dict(stored=stored,combined=combined,k1_changed=changed,registry=statistics(),
                  v1_sha256=hashlib.sha256(build_hr.dumps(build_hr.build(1)).encode()).hexdigest(),
                  pack=judge_pack(combined),audit=audit(),changes=changes()[0],tests=tests,
                  switches_off=dict(as_stored=as_stored,all_off=all_off,all_off_differs=reply_changes(off_rows)))
    for x in (*stored['rows'].values(),*combined['rows'].values()):
        del x['text']  # the stored matrix holds the replies
    result['off_registered'] = verdict(dict(stored=stored,combined=combined))
    (OUT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (OUT/'result.md').write_text(report(result))
    for name in ('stored','combined'):
        print(name,json.dumps({k:[m['value'],m['equal'],m['within']] for k,m in result[name]['metrics'].items()},ensure_ascii=False))
        print(' ',result[name]['f6a'],result[name]['violations'])
    print(result['off_registered'],changed==K1,result['pack'],result['registry'],result['switches_off'])
    print({k:v for k,v in result['audit'].items() if k not in ('part_a','part_b')},[(t['added'],t['gone']) for t in tests])


if __name__=='__main__':
    main()
