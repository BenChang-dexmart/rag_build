"""DEXRAG_MVP=3 python -m eval.h1.view pack|check|second|arb|merge [--dir DIR] [--list PATH]

The reading of the manual pages that produces hr_list.json (docs/briefs/2026-12-19/fable-h1d.md, sections 3 and 5).

  pack    packs/pNN.jsonl      -> first viewer   writes v1/pNN.jsonl
  second  packs2/qNN.jsonl     -> second viewer  writes v2/qNN.jsonl   (second_key.json: why each page is there; not for viewers)
  arb     packs_arb/r01.jsonl  -> arbiter        writes arb/r01.jsonl
  merge   hr_list.json and audit.json
  check   which answers are there, missing or malformed, at every stage that has packs

Every command is a function of the files before it, so it can be run again at any time; pages already rendered are kept, and
a pack that has answers is never replaced by a different one. second, arb and merge stop while the answers they need are
incomplete. Nothing here classifies a table: the verdicts come from the answer files only."""
import argparse
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

import build_hr
import hr
import lookup_v3
import mvp4

HERE = Path(__file__).parent/'view'
IMAGES = HERE/'img'
BRIEF = Path('/data/Dexmart/rag/docs/briefs/2026-12-19')
PINS = {'h1d-rules.md': 'cd1176bd0e53df2ab97fe23eac9ee791972f9640ebd50e3fcada3d419068e061',
        'h1d-pages.json': '7638296a6c8a768d2bac4e8e28a3ffab9d804dc75def58e7d3abb7cc505f8fec',
        'h1d-expected.json': '90519e43c02778a8ffb5565ccc8c086f88a0915e25991f5e56d3923c06af5aa6'}
PDFS = Path('/data/Dexmart/rag/驅動器手冊2/驅動器手冊')
SEED = 20261221
LIMIT = 45  # pages in one pack
SIZE = 40   # images in one pack, the pages a table runs on to included
LONG = 40   # rows; a longer table shows its first three and those that match WIDE['dip']
QUOTA = dict(listed=20, plain=25, frame=5, outside=10)
REST = 30
STAGES = {'first': ('packs','v1'), 'second': ('packs2','v2'), 'arbiter': ('packs_arb','arb')}

# The population (spec 3.1). WIDE and FRAME as in eval/h1/measure.py at 578ff13.
WIDE = dict(pdo=re.compile(r'PDO|Mapping|映射|對應|Multi[- ]?CMD|1[6A][0-9A-F]{2}h',re.I),
            dip=re.compile(r'SW\s?\d|switch|開關|撥|jumper|跳線|站號|局號|Node[- ]?ID|Slave[- ]?ID|Slave address|從站|CAN[- /]?ID|通訊\s*ID',re.I),
            note=re.compile(r'reserved|only for|僅|適用',re.I))
EXT = re.compile(r'\bonly\b|(?<![極上下權界])限(?![制位流幅定度值])|專用|except|除外|不支援|not support|無此|not available|not applicable|'
                 r'\bDIP\b|dial|rotary|旋鈕|\bJP\d|終端電阻|terminal resist|RPDO|TPDO|\bID\b[^|\n]{0,12}(?:set|設定)|(?:set|設定)[^|\n]{0,12}\bID\b',re.I)
REMARK = re.compile(r'\[(?:中英版不一致|手冊不一致|手冊疑似錯誤|判讀)[^\]]*\]')
FRAME = re.compile(r'Slave\s*ID|Slave address|從站位址(?:\s*\(ID\))?|從站',re.I)  # a message-format table has it as a whole cell
FRAME_HEAD = re.compile(r'RTR|DLC',re.I)


def brief(name):
    raw = (BRIEF/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise SystemExit(f'{name} is not the frozen file')
    return raw.decode()


@cache
def tables():
    """Every engine table: its pages, rows and which part of the population it is in."""
    chunks = list(map(json.loads,build_hr.CHUNKS.read_bytes().splitlines()))
    paths = {(c['doc_id'],f"s{c['section_index']:03}"):' '.join(c['section_path']) for c in chunks}
    out = {}
    for t,tab in build_hr.locate(chunks):
        doc = t['doc_id']
        sl = mvp4.src_lines(doc)
        head = [t['title'],paths.get((doc,t['section']),''),*build_hr.caption(sl,tab['first'])]
        body = '\n'.join(head+[raw for _,_,raw in sl[tab['first']:tab['last']+1]])
        more = '\n'.join(head+[t['header'],*(sl[i][2] for i in tab['rows']),*tab['notes']])
        out[doc,t['table']] = dict(
            doc_id=doc, table=t['table'], title=t['title'], header=t['header'], span=range(t['pages'][0],t['pages'][1]+1),
            rows={i:sl[i][2] for i in tab['rows']},
            wide=any(rx.search(body) for rx in WIDE.values()), ext=bool(EXT.search(REMARK.sub('',more))),
            frame=bool(FRAME_HEAD.search(t['header'])) or
                  any(FRAME.fullmatch(c) for i in tab['rows'] for c in lookup_v3.cells(sl[i][2])))
    return out


def on(k):
    return {(k[0],p) for p in tables()[k]['span']}


@cache
def population():
    """The frozen page lists, after computing them again. view: the 564 pages; judged: the tables on them."""
    T = tables()
    pages = lambda ks: set().union(*map(on,ks))
    pop = {k for k,t in T.items() if t['wide']}
    ext = {k for k,t in T.items() if t['ext'] and not on(k) & pages(pop)}
    view = pages(pop)|pages(ext)
    got = dict(pop_pages=pages(pop),ext_pages=pages(ext),rest_pages=pages(T)-view,pop_tables=pop,ext_tables=ext)
    frozen = json.loads(brief('h1d-pages.json'))
    for name,v in got.items():
        want = {tuple(x) for x in frozen[name]}
        if v != want:
            raise SystemExit(f'{name} differs from h1d-pages.json: missing {sorted(want-v)}, extra {sorted(v-want)}')
    return got | dict(view=view,judged={k for k in T if on(k) & view})


# --- packs ---------------------------------------------------------------------------------------------------------

def image(doc,page):
    return IMAGES/f'{doc}-{page:03}.png'


def render(pages):
    """pdftoppm -r 110 for the pages that have no image yet."""
    todo = sorted(p for p in pages if not image(*p).exists())
    IMAGES.mkdir(parents=True,exist_ok=True)
    (IMAGES/'.gitignore').write_text('*\n')
    docs = json.loads((hr.ROOT/'corpus_v3/docs.json').read_text())['docs']
    pdf = {}
    for doc in sorted({d for d,_ in todo}):
        source = Path(docs[doc]['source_pdf'])
        pdf[doc] = PDFS/source.name
        if source.parts[-3:-1] != PDFS.parts[-2:] or hashlib.sha256(pdf[doc].read_bytes()).hexdigest() != docs[doc]['pdf_sha256']:
            raise SystemExit(f'{pdf[doc]} is not the PDF of corpus_v3/docs.json')

    def one(p):
        out = image(*p)
        part = out.with_name(out.stem+'.part')  # renamed when complete, so an interrupted run leaves no half image
        subprocess.run(['pdftoppm','-r','110','-png','-singlefile','-f',str(p[1]),'-l',str(p[1]),str(pdf[p[0]]),str(part)],check=True)
        os.replace(f'{part}.png',out)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one,todo))
    return len(todo)


def shown(k,every=False):
    """A table as the viewers see it."""
    t = tables()[k]
    rows = list(t['rows'].items())
    if len(rows) > LONG and not every:
        rows = [r for n,r in enumerate(rows) if n < 3 or WIDE['dip'].search(r[1])]
    return dict(table=k[1],title=t['title'],header=t['header'],pages=[t['span'][0],t['span'][-1]],rows_total=len(t['rows']),
                rows=[[i,raw[:80]] for i,raw in rows])


def sheets(pages,keys):
    """One line per page in packs, in document order. A table is listed on the first of these pages it stands on, is never
    cut between two packs, and carries the images of its pages that have no line in the pack."""
    pages = sorted(pages)
    listed = defaultdict(list)
    for k in sorted(keys):
        listed[min(on(k) & set(pages))].append(k)
    blocks,reach = [],None
    for p in pages:
        if reach and p <= reach:
            blocks[-1].append(p)
        else:
            blocks.append([p])
            reach = p
        reach = max([reach,*(max(on(k)) for k in listed[p])])
    extra = lambda ps: {q for p in ps for k in listed[p] for q in on(k)}-set(ps)
    packs = [[]]
    for b in blocks:
        if packs[-1] and len(packs[-1]+b)+len(extra(packs[-1]+b)) > SIZE:
            packs.append([])
        packs[-1] += b
    assert all(len(ps) <= LIMIT for ps in packs)
    out = []
    for ps in packs:
        lines = []
        for p in ps:
            entries = []
            for k in listed[p]:
                more = {str(q[1]):str(image(*q)) for q in sorted(on(k)-set(ps))}
                entries.append(shown(k)|(dict(more_images=more) if more else {}))
            lines.append(dict(doc_id=p[0],page=p[1],image=str(image(*p)),tables=entries))
        out.append(lines)
    return out


def jsonl(lines):
    return ''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in lines)


def put(root,stage,packs,prefix):
    """Write the packs of one stage, unless other packs already have answers."""
    folder,answers = (root/x for x in STAGES[stage])
    new = {f'{prefix}{n:02}.jsonl':jsonl(lines) for n,lines in enumerate(packs,1)}
    folder.mkdir(parents=True,exist_ok=True)
    old = {p.name:p.read_text() for p in folder.glob('*.jsonl')}
    if old != new:
        if any(answers.glob('*.jsonl')):
            raise SystemExit(f'{folder} would change, but {answers} already has answers to it')
        for name in old.keys()-new.keys():
            (folder/name).unlink()
        for name,text in new.items():
            (folder/name).write_text(text)
    answers.mkdir(parents=True,exist_ok=True)
    return {n:len(x) for n,x in zip(new,packs)}


# --- answers -------------------------------------------------------------------------------------------------------

BLANK = dict(pdo=False,note=False,note_at=[],dip=[],uncertain=False,why='',defect='',unresolved=[],whole=False)


def parse(x,k):
    """One verdict line -> (verdict, what is wrong with it)."""
    rows = tables()[k]['rows']
    v = {f:x.get(f,d) for f,d in BLANK.items() if f not in ('unresolved','whole')}
    bad = []
    if v['pdo'] is not False and v['pdo'] not in ('a','b','c','d'):
        bad.append(f"pdo {v['pdo']!r}")
    bad += [f'{f} {v[f]!r}' for f in ('note','uncertain') if not isinstance(v[f],bool)]
    bad += [f'{f} {v[f]!r}' for f in ('why','defect') if not isinstance(v[f],str)]
    dip = [] if v['dip'] == 'none' else list(rows) if v['dip'] == 'all' else v['dip']
    if not isinstance(dip,list) or not all(type(i) is int for i in dip):
        bad.append(f'dip {dip!r}')
        dip = []
    if off := sorted(set(dip)-rows.keys()):
        bad.append(f'dip lines {off} are not rows of the table')
    texts = x.get('dip_text',[])
    if not isinstance(texts,list) or not all(isinstance(s,str) for s in texts):
        bad.append(f'dip_text {texts!r}')
        texts = []
    first = defaultdict(list)
    for i,raw in rows.items():
        first[(lookup_v3.cells(raw) or [''])[0]].append(i)
    unresolved = [s for s in texts if len(first.get(s.strip(),[])) != 1]
    dip = sorted(set(dip)|{first[s.strip()][0] for s in texts if s not in unresolved})
    if v['dip'] != 'all':
        v['dip'] = dip
    return v|dict(unresolved=unresolved,whole=bool(dip) and len(dip) == len(rows)), bad


def answers(root,stage):
    """The verdicts of a stage, what is missing and what is malformed. A pack without answers is only missing."""
    folder,got = (root/x for x in STAGES[stage])
    out = dict(verdicts={},missing={},bad=[],figure_only=[],packs={},unresolved=[],note_at=[])
    for path in sorted(folder.glob('*.jsonl')):
        lines = list(map(json.loads,path.read_text().splitlines()))
        want = [(x['doc_id'],t['table']) for x in lines for t in x.get('tables',[x])]
        seen = {}
        file = got/path.name
        for n,raw in enumerate(file.read_text().splitlines() if file.exists() else [],1):
            at = f'{file.name}:{n}'
            if not raw.strip():
                continue
            try:
                x = json.loads(raw)
                doc = x['doc_id']
                none = [(doc,int(i)) for i in x.get('none',[])]
                one = [(doc,x['table'])] if 'table' in x else []
            except (ValueError,TypeError,KeyError,AttributeError) as e:
                out['bad'].append(f'{at} unreadable: {e!r}')
                continue
            if not none and not one and 'none' not in x and 'figure_only' not in x:
                out['bad'].append(f'{at} has no table, none or figure_only')
            if 'figure_only' in x:
                out['figure_only'].append({f:x.get(f) for f in ('doc_id','page','figure_only')})
            for k in none+one:
                if k not in want:
                    out['bad'].append(f'{at} {k} is not in the pack')
                elif k in seen:
                    out['bad'].append(f'{at} {k} has a second verdict')
                else:
                    v,bad = parse(x,k) if k in one else (dict(BLANK),[])
                    seen[k] = v
                    out['bad'] += [f'{at} {k} {b}' for b in bad]
                    out['unresolved'] += [[*k,s] for s in v['unresolved']]
                    if stage == 'arbiter' and not v['why'].strip():
                        out['bad'].append(f'{at} {k} has no reason')
                    places = v['note_at'] if isinstance(v['note_at'],list) else [v['note_at']]
                    if v['note'] and (not places or any(p not in ('above','below') and p not in tables()[k]['rows'] for p in places)):
                        out['note_at'].append([*k,v['note_at']])
        missing = [k for k in want if k not in seen]
        if missing:
            out['missing'][path.name] = missing
        out['packs'][path.name] = f'{len(want)-len(missing)}/{len(want)}'
        out['verdicts'].update(seen)
    return out


def complete(root,stage):
    """The answers of a stage that is finished, or stop and say what is not."""
    if not (root/STAGES[stage][0]).exists():
        raise SystemExit(f'the {stage} stage has no packs yet')
    a = answers(root,stage)
    if a['missing'] or a['bad']:
        raise SystemExit(f"{stage}: not finished. "+f"Missing {({n:len(ks) for n,ks in a['missing'].items()})}; malformed {a['bad'][:10]}. Run check for the list.")
    return a


def sig(v):
    """What two verdicts are compared on: not the pdo letter, and every row listed is the same as "all"."""
    return bool(v['pdo']), v['note'], 'all' if v['whole'] else tuple(v['dip'])


def same(a,b):
    return sig(a) == sig(b) and not a['unresolved'] and not b['unresolved']


NONE = sig(BLANK)


def extent(k,dip):
    return 'all' if dip == 'all' or dip and len(dip) == len(tables()[k]['rows']) else tuple(dip)


def registered(t):
    """The signature of a registry entry."""
    k = t['doc_id'],t['table']
    return 'pdo' in t['rules'],'note' in t['rules'],extent(k,'all' if 'dip' in t['rules'] else t['station'])


@cache
def references():
    """The expected list and registry version 3, as signatures of the tables they hold."""
    e = {(x['doc_id'],x['table']):x for x in json.loads(brief('h1d-expected.json'))}
    v3 = {(t['doc_id'],t['table']):t for t in build_hr.build(3)['tables']}
    return {k:(x['pdo'],x['note'],extent(k,x['dip'])) for k,x in e.items()},{k:registered(t) for k,t in v3.items()}


# --- stages --------------------------------------------------------------------------------------------------------

def select(v1):
    """What the second viewer reads and why (spec 3.2, 3.3)."""
    P,T = population(),tables()
    e,v3 = references()
    differs = {name:sorted(k for k in v1 if sig(v1[k]) != ref.get(k,NONE)) for name,ref in (('expected',e),('v3',v3))}
    unsure = sorted(k for k,v in v1.items() if v['uncertain'] or v['unresolved'])
    alone = sorted(v1.keys()-{*differs['expected'],*differs['v3'],*unsure})
    stratum = lambda k: ('listed' if sig(v1[k]) != NONE else 'outside' if k not in P['pop_tables'] else
                         'frame' if T[k]['frame'] else 'plain')
    rng = random.Random(SEED)
    sample = {}
    for name,n in QUOTA.items():
        pool = [k for k in alone if stratum(k) == name]
        if len(pool) < n:
            raise SystemExit(f'only {len(pool)} tables to sample for {name}, {n} wanted')
        sample[name] = sorted(rng.sample(pool,n))
    key = dict(seed=SEED,differs_expected=differs['expected'],differs_v3=differs['v3'],unsure=unsure,
               sample=sample,rest_pages=sorted(rng.sample(sorted(P['rest_pages']),REST)))
    return json.loads(json.dumps(key))


def chosen(key):
    """The tables read twice because the first verdict alone does not settle them."""
    return {tuple(k) for name in ('differs_expected','differs_v3','unsure') for k in key[name]}


def second(root):
    v1 = complete(root,'first')['verdicts']
    P = population()
    if v1.keys() != P['judged']:
        raise SystemExit('the first packs are not the whole population')
    key = select(v1)
    sampled = {tuple(k) for ks in key['sample'].values() for k in ks}
    first = lambda k: min(on(k) & P['view'])
    home = {first(k) for k in chosen(key)|sampled}
    rest = {tuple(p) for p in key['rest_pages']}
    keys = {k for k in P['judged'] if first(k) in home}|{k for k in tables() if on(k) & rest}
    packs = sheets(home|rest,keys)
    counts = put(root,'second',packs,'q')
    (root/'second_key.json').write_text(json.dumps(key,ensure_ascii=False,indent=1)+'\n')
    return packs,counts


def compared(root):
    """Both readings, the saved key, and the tables on which they differ."""
    v1,v2 = complete(root,'first'),complete(root,'second')
    key = json.loads((root/'second_key.json').read_text())
    if key != select(v1['verdicts']):
        raise SystemExit('the first verdicts changed after the second packs were made')
    return v1,v2,key,sorted(k for k,v in v2['verdicts'].items() if not same(v1['verdicts'].get(k,BLANK),v))


def arb(root):
    v1,v2,_,cases = compared(root)
    lines = []
    for k in cases:
        pair = [{f:x for f,x in v.items() if f not in ('unresolved','whole')}|(dict(dip_text=v['unresolved']) if v['unresolved'] else {})
                for v in (v1['verdicts'].get(k,BLANK),v2['verdicts'][k])]
        random.Random(f'{SEED}:{k[0]}:{k[1]}').shuffle(pair)
        lines.append(dict(doc_id=k[0])|shown(k,every=True)|
                     dict(images={str(p):str(image(d,p)) for d,p in sorted(on(k))},verdicts=pair))
    return lines,put(root,'arbiter',[lines] if lines else [],'r')


def merge(root,path):
    v1,v2,key,cases = compared(root)
    final = complete(root,'arbiter')
    if final['unresolved']:
        raise SystemExit(f"the arbiter names rows that are not in the table: {final['unresolved']}")
    ruled = final['verdicts']
    if sorted(ruled) != cases:
        raise SystemExit('the arbiter packs are not the present differences; run arb again')
    P,T = population(),tables()
    _,v3 = references()
    twice = chosen(key)
    settled = {k:ruled[k] if k in ruled else v1['verdicts'][k] for k in v1['verdicts'].keys()|ruled.keys()}
    by = lambda k: 'arbiter' if k in ruled else 'v1+v2' if k in twice else 'v1+e'
    entries = [dict(doc_id=k[0],table=k[1],title=T[k]['title'],header=T[k]['header'],pdo=v['pdo'],note=v['note'],note_at=v['note_at'],
                    dip='all' if v['dip'] == 'all' else [dict(line=i,text=T[k]['rows'][i]) for i in v['dip']],by=by(k),why=v['why'])
               for k,v in sorted(settled.items()) if sig(v) != NONE]
    docs = json.loads((hr.ROOT/'corpus_v3/docs.json').read_text())['docs']
    brief('h1d-rules.md')
    raw = json.dumps(dict(version=4,rules_sha256=PINS['h1d-rules.md'],
                          chunks_sha256=hashlib.sha256(build_hr.CHUNKS.read_bytes()).hexdigest(),src_sha256=hr.src_digests(),
                          pdf_sha256={d:x['pdf_sha256'] for d,x in sorted(docs.items())},entries=entries),ensure_ascii=False,indent=1)+'\n'
    path.write_text(raw)
    reg = build_hr.build(4,path)

    # Spec 3.3, one entry per line of its table.
    sampled = {tuple(k) for ks in key['sample'].values() for k in ks}
    rest = {tuple(p) for p in key['rest_pages']}
    sample_pages = {min(on(k) & P['view']) for k in sampled}|rest
    unseen = sorted(k for k in v2['verdicts'] if k not in P['judged'])
    wrong = {k for k in ruled if sig(ruled[k]) != sig(v1['verdicts'].get(k,BLANK))}
    beside = sorted(wrong-sampled-twice-set(unseen))
    near = [k for k in beside if on(k) & sample_pages]
    plain = lambda s: dict(pdo=s[0],note=s[1],dip=s[2])
    changes = [dict(doc_id=k[0],table=k[1],kind='added' if k not in v3 else 'removed' if now == NONE else 'changed',
                    v3=plain(v3.get(k,NONE)),now=plain(now),by=by(k),why=settled[k]['why'])
               for k in sorted(settled.keys()|v3.keys()) if (now := sig(settled[k])) != v3.get(k,NONE)]
    cautious = sorted(k for k,v in ruled.items() if v['why'].strip().startswith('保守列入'))
    held = {(t['doc_id'],t['table']):registered(t) for t in reg['tables']}
    agrees = (held == {k:sig(v) for k,v in settled.items() if sig(v) != NONE} and
              build_hr.dumps(reg) == build_hr.dumps(build_hr.build(4,path)))
    baseless = [x for x in changes if x['by'] == 'v1+e']
    figures = v1['figure_only']+v2['figure_only']+final['figure_only']
    line = lambda value,limit,**more: dict(value=value,limit=limit,ok=value <= limit,**more)
    audit = dict(
        coverage=line(len(P['judged']-v1['verdicts'].keys()),0,pages=len(P['view']),judged=len(v1['verdicts']),
                      population=len(P['pop_tables'] & v1['verdicts'].keys()),extension=len(P['ext_tables'] & v1['verdicts'].keys())),
        sample=line(len(wrong & sampled),1,of=len(sampled),strata=QUOTA,wrong=sorted(wrong & sampled)),
        beside_sample=line(len(near),1,wrong=near,wrong_on_other_pages=[k for k in beside if k not in near]),
        rest=line(sum(sig(settled.get(k,BLANK)) != NONE for k in unseen),0,pages=len(rest),tables=len(unseen),
                  found=[k for k in unseen if sig(settled.get(k,BLANK)) != NONE]),
        changes=line(len(baseless),0,of=len(changes),items=changes),
        cautious=line(len(cautious),10,tables=cautious),
        registry=line(int(not agrees),0,tables=len(reg['tables']),rows=build_hr.registered_rows(reg),total=reg['total']),
        second=dict(tables=len(v2['verdicts']),differ=len(cases),twice=len(twice),by=dict(sorted(Counter(x['by'] for x in entries).items()))),
        list_sha256=hashlib.sha256(raw.encode()).hexdigest(),seed=SEED,
        figure_only=[x for n,x in enumerate(figures) if x not in figures[:n]],
        defects=[dict(doc_id=k[0],table=k[1],stage=s,defect=v['defect']) for s,a in (('first',v1),('second',v2),('arbiter',final))
                 for k,v in sorted(a['verdicts'].items()) if v['defect']],
        note_at=[x for a in (v1,v2,final) for x in a['note_at']])
    (root/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=1)+'\n')
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command',choices=('pack','check','second','arb','merge'))
    parser.add_argument('--dir',type=Path,default=HERE,help='packs, answers and audit.json; the images always stay in eval/h1/view/img')
    parser.add_argument('--list',type=Path,default=hr.ROOT/'hr_list.json')
    parser.add_argument('--seed',type=int,choices=[SEED],default=SEED)
    args = parser.parse_args()
    root = args.dir
    needed = lambda packs: {(x['doc_id'],int(p)) for lines in packs for x in lines
                            for p in [x['page'],*(q for t in x['tables'] for q in t.get('more_images',{}))]}
    if args.command == 'pack':
        P = population()
        packs = sheets(P['view'],P['judged'])
        counts = put(root,'first',packs,'p')
        print(dict(pages=len(P['view']),population=len(P['pop_pages']),extension=len(P['ext_pages']),rest=len(P['rest_pages']),
                   tables=sum(len(x['tables']) for lines in packs for x in lines)))
        print(dict(packs=counts,images=len(needed(packs)),rendered=render(needed(packs))))
    elif args.command == 'second':
        packs,counts = second(root)
        print(dict(packs=counts,tables=sum(len(x['tables']) for lines in packs for x in lines),rendered=render(needed(packs))))
    elif args.command == 'arb':
        lines,counts = arb(root)
        render({(x['doc_id'],int(p)) for x in lines for p in x['images']})
        print(dict(packs=counts))
    elif args.command == 'merge':
        audit = merge(root,args.list)
        print(json.dumps({k:{f:v[f] for f in ('value','limit','ok')} for k,v in audit.items() if isinstance(v,dict) and 'ok' in v}))
        print(audit['registry'],audit['second'],audit['list_sha256'])
    else:
        done = True
        for stage,(folder,_) in STAGES.items():
            if not (root/folder).exists():
                continue
            a = answers(root,stage)
            if stage == 'first' and (want := population()['judged']) != {k for ks in a['missing'].values() for k in ks}|a['verdicts'].keys():
                a['bad'].append(f'the packs do not hold the {len(want)} tables of the population')
            done &= not a['missing'] and not a['bad']
            print(stage,f"{len(a['verdicts'])} verdicts",a['packs'])
            for name,ks in a['missing'].items():
                print('  missing',name,len(ks),ks if len(ks) <= 10 else f'{ks[:10]} …')
            for what in ('bad','unresolved','note_at'):
                for x in a[what]:
                    print(f'  {what}',x)
        sys.exit(not done)


if __name__ == '__main__':
    main()
