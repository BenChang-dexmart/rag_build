"""H1. Resolve checked citations against the same source row ids as mvp4."""
import hashlib
import json
import re
from functools import cache
from pathlib import Path

import mvp4

ROOT = Path(__file__).parent
SRC = ROOT/'corpus_v3/src'
VERSION = 4  # the registry version served (build_hr.py)
NAMES = {'dip': ('撥碼與站號','DIP switches and node IDs'),
         'pdo': ('PDO 映射','PDO mapping'),
         'note': ('表內適用註記','table applicability notes')}


def src_digests(src=SRC):
    return {p.stem:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(src.glob('*.md'))}


@cache
def load(path=ROOT/'hr_registry.json', src=SRC):
    """The registry with its chunks, or ValueError when it is not the version, classes and corpus this code serves."""
    registry = json.loads(path.read_text())
    if registry.get('version') != VERSION:
        raise ValueError(f"H1 registry version {registry.get('version')}, not {VERSION}")
    if not registry.get('list_sha256'):
        raise ValueError('H1 registry has no list_sha256: it was not built from hr_list.json')
    unknown = {r for t in registry['tables'] for r in t['rules']}-set(NAMES)
    if unknown:
        raise ValueError(f'H1 registry has unknown class {sorted(unknown)}')
    raw = (ROOT/'index_mvp3/chunks.jsonl').read_bytes()
    if hashlib.sha256(raw).hexdigest() != registry['sha256']:
        raise ValueError('H1 chunks sha256 mismatch')
    want, got = registry.get('src_sha256') or {}, src_digests(src)
    if got != want:
        raise ValueError(f'H1 src sha256 mismatch: {sorted(k for k in want.keys()|got.keys() if want.get(k) != got.get(k))}')
    chunks = {c['chunk_id']:c for c in map(json.loads,raw.splitlines())}
    tabs = {(t['doc_id'],t['table']):t for t in registry['tables']}
    return dict(registry, chunks=chunks, tabs=tabs)


def render(t, lg):
    doc = t['doc_id']
    tab = mvp4.row_tables(doc)[t['table']]
    lines = [raw for _,_,raw in mvp4.src_lines(doc)[tab['first']:tab['last']+1] if raw.startswith('|')]
    text = '\n'.join(lines+tab['notes'])
    short = t['rows'] > 30 or len(text)>2500
    return {k:t[k] for k in ('doc_id','title','pages','section','rows')} | dict(
        text=t['header'] if short else text, long=short)


def passages(ids):
    chunks = load()['chunks']
    hits = [k for k in ids if k in chunks]
    mapping = dict(zip(hits,mvp4.widen(hits,chunks)))
    return [mvp4.passage(mapping.get(k,k),chunks) for k in ids]


def spanning_rows(c,q):
    """An evidence key can quote several consecutive rows without pipe markup."""
    if not q:
        return []
    doc = c['doc_id']
    hits = []
    for n,t in mvp4.row_tables(doc).items():
        lines = []
        for i in t['rows']:
            page,norm,_ = mvp4.src_lines(doc)[i]
            if c['pages'][0]<=page<=c['pages'][-1]:
                lines.append((i,norm))
        body = ' '.join(s for _,s in lines)
        start = body.find(q)
        if start<0 or body.find(q,start+1)>=0:
            continue
        pos = 0
        group = []
        for i,s in lines:
            if pos<start+len(q) and pos+len(s)>start:
                group.append((n,i))
            pos += len(s)+1
        if len(group)>1:
            hits.append(group)
    return hits[0] if len(hits)==1 else []


def source_rows(c, quote, text='', fallback=True):
    """(table, source line) of every table row the quote binds to, registered or not."""
    doc = c['doc_id']
    q = mvp4.mvp_index.ws(quote)
    row = mvp4.passage_row(c,q)[0] if q else None
    if row:
        hits = [(row['table'],i) for i in row['lines']]
    else:
        hits = [(n,i) for i,p,n,_,s in mvp4.quoted_rows(c,q,text) if q and s in mvp4.mvp_index.ws(c['text'])]
        if not hits and not fallback:
            hits = spanning_rows(c,q)
        if len(hits)!=1 and fallback:
            lines = {mvp4.mvp_index.ws(l) for l in c['text'].splitlines() if l.startswith('|')}
            hits = [(n,i) for i,p,n,_,s in mvp4.table_rows(doc)
                    if c['pages'][0]<=p<=c['pages'][-1] and s in lines]
    return hits


def source_tables(c, quote, text='', fallback=True):
    return {(c['doc_id'],n) for n,_ in source_rows(c,quote,text,fallback)}


def bind(c, quote, text='', fallback=True):
    result = {}
    for n,i in source_rows(c,quote,text,fallback):
        key = c['doc_id'],n
        t = load()['tabs'].get(key)
        if t:
            rules = set(t['rules'])
            if i in t['station']:
                rules.add('dip')
            if rules:
                result.setdefault(key,set()).update(rules)
    return result


def citations(reply):
    trace = reply.get('trace',{})
    ps = passages(trace.get('chunk_ids',[]))
    if reply['status']=='abstain':
        for x in trace.get('dropped',[]):
            j = x.get('passage')
            if isinstance(j,int) and 1<=j<=len(ps):
                yield ps[j-1],x
        return
    try:
        original = json.loads(trace.get('llm_raw') or '{}').get('claims') or []
    except (ValueError,TypeError,AttributeError):
        original = []
    for x in reply.get('claims',[]):
        if not x.get('quote') or not x.get('doc_id'):
            continue
        doc = x['doc_id']
        a,b = x['pages'][0],x['pages'][-1]
        found = [p for p in ps if p['doc_id']==doc and p['pages'][0]<=b and p['pages'][-1]>=a
                 and mvp4.has(mvp4.mvp_index.ws(x['quote']),mvp4.mvp_index.ws(p['text']))]
        # Checked output omits the passage ordinal. Recover it only on exact agreement.
        ordinals = {v.get('passage') for v in original if isinstance(v,dict)
                    and v.get('quote')==x['quote'] and v.get('text')==x.get('text')
                    and isinstance(v.get('passage'),int)}
        if len(ordinals)==1:
            j = next(iter(ordinals))
            if 1<=j<=len(ps) and ps[j-1] in found:
                found = [ps[j-1]]
        if not found:
            found = [p for p in load()['chunks'].values() if p['doc_id']==doc and
                     p['pages'][0]<=b and p['pages'][-1]>=a and
                     mvp4.has(mvp4.mvp_index.ws(x['quote']),mvp4.mvp_index.ws(p['text']))]
        for p in found:
            yield p,x


def intro(classes,lg):
    names = ('、' if lg=='zh' else ', ').join(NAMES[k][lg=='en'] for k in classes)
    return (f'這題涉及{names}，需工程人員確認，不直接提供數值，已轉人工。' if lg=='zh' else
            f'This requires engineering review ({names}). No values are given directly. Referred to an engineer.')


def caption(t,lg):
    count = (f"（共 {t['rows']} 列）" if lg=='zh' else f" ({t['rows']} rows)") if t['long'] else ''
    return mvp4.where(lg,t['doc_id'],*t['pages'])+' '+t['title']+count


def apply(reply,lg):
    if reply.get('status') not in ('answer','abstain') or 'handoff' in reply:
        return reply
    selected = {}
    classes = set()
    tabs = load()['tabs']
    for c,x in citations(reply):
        for key,rules in bind(c,x.get('quote') or '',x.get('text','')).items():
            selected[key] = tabs[key]
            classes.update(rules)
    if not selected:
        return reply
    normalize = lambda s: re.sub(r'\s+','',s).casefold()
    for t in list(selected.values()):
        for key,u in tabs.items():
            if len(selected)>=4:
                break
            if (u['doc_id']==t['doc_id'] and normalize(t['header']).strip('|') and
                    normalize(t['header'])==normalize(u['header']) and
                    max(t['pages'][0],u['pages'][0])<=min(t['pages'][1],u['pages'][1])+1):
                selected[key]=u
    tables = [render(t,lg) for t in list(selected.values())[:4]]
    classes = sorted(classes)
    body = [intro(classes,lg)]+[caption(t,lg)+'\n'+t['text'] for t in tables]
    return dict(status='abstain', route='hr_handoff', reply='\n\n'.join(body), claims=[],
                handoff={'class':classes,'tables':tables}, flow={'next':'handoff'},
                timings=reply.get('timings',{}),model=reply.get('model'))
