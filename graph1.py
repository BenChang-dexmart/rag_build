"""Rule based, quote checked entity graph for Reason-1."""
from __future__ import annotations
import argparse, json, re, unicodedata
from pathlib import Path
import mvp4, mvp_index, spec_v3, lookup_v3

ROOT=Path(__file__).resolve().parent
PARTS=ROOT/'eval/graph1/parts'; OUT=ROOT/'index/graph1.jsonl'

def _fold(s: str) -> str:
    s=unicodedata.normalize('NFKC',str(s)).casefold()
    return re.sub(r'[\s\-‐‑‒–—]+','',s)

_NUM_WORDS={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,
            '一':1,'二':2,'兩':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
_NUM_PATTERN=r'(?:\d{1,4}|one|two|three|four|five|six|seven|eight|nine|ten|一|二|兩|两|三|四|五|六|七|八|九|十)'
_INDEX_CACHE={}
_LOADED_EDGES=None
_QUERY_STOPWORDS={'the','and','for','with','does','when','what','that','from','this','have','will','then','which','after','before','into'}
_GRAPH_KINDS={'blink','cause','check','condition','state','behaviour','meaning','param','alarm','protocol'}
_ENTITY_RELS={'indicated_by','means','function','triggers','state_effect','behaviour'}
_REL_ORDER={**{r:0 for r in _ENTITY_RELS},'caused_by':1,'check':2,'reset':3}

def _number(raw):
    raw=unicodedata.normalize('NFKC',raw).casefold()
    return _NUM_WORDS.get(raw,int(raw) if raw.isdigit() else None)

def normalize(s: str, kind: str|None=None) -> str:
    """Normalize numeric entity forms; named entities come from the data index."""
    t=unicodedata.normalize('NFKC',s).strip()
    if kind in ('blink','blink_count') or re.search(r'閃|flash|blink',t,re.I):
        m=re.search(rf'(閃(?:爍)?|flashes?|blinks?)\s*({_NUM_PATTERN})',t,re.I)
        if m and _number(m[2]) is not None:return 'blink:'+str(_number(m[2]))
        m=re.search(rf'({_NUM_PATTERN})\s*(?:閃(?:爍)?|flashes?|blinks?)',t,re.I)
        if m and _number(m[1]) is not None:return 'blink:'+str(_number(m[1]))
    if kind in ('alarm','alarm_code') or re.search(r'AL\s*[- ]?\s*\d+|alarm|警報|報警|錯誤碼|故障碼|\d+\s*號',t,re.I):
        m=re.search(r'(?:AL\s*[- ]?\s*|alarm\s*[- ]?\s*|(?:警報|報警|錯誤碼|故障碼)\s*)(\d{1,4})(?:\s*號)?|(?<![\w])([0-9]{1,4})\s*號',t,re.I)
        if m:return 'alarm:'+str(int(m[1] or m[2]))
    if kind in ('parameter','parameter_number') or re.search(r'\b\d{2}[-.]\d{2}\b',t):
        keys=lookup_v3.keys(t)
        if keys:return 'param:'+str(keys[0]).casefold()
    return _fold(t)

def _values(value):
    if isinstance(value,str):return [value]
    if isinstance(value,(list,tuple,set)):return [str(x) for x in value if x is not None]
    return []

def _normalize_kind(kind, key=''):
    value=str(kind or '').casefold().strip()
    aliases={'behavior':'behaviour','protocol_behavior':'behaviour','function':'meaning',
             'parameter':'param','parameter_number':'param','alarm_code':'alarm',
             'blink_count':'blink','check_item':'check','protection':'condition',
             'protection_condition':'condition'}
    prefix=str(key or '').split(':',1)[0].casefold()
    prefix=aliases.get(prefix,prefix)
    if prefix in _GRAPH_KINDS:return prefix
    value=aliases.get(value,value)
    if value in _GRAPH_KINDS:return value
    return None

def _source_lang(doc_id, quote):
    doc=str(doc_id or '').casefold()
    if re.search(r'(?:^|-)zh(?:-|$)',doc):return 'zh'
    if re.search(r'(?:^|-)en(?:-|$)',doc):return 'en'
    text=str(quote or '')
    cjk=len(re.findall(r'[\u3400-\u9fff]',text)); letters=len(re.findall(r'[A-Za-z]',text))
    return 'zh' if cjk and cjk>=letters else 'en'

def _edge_sources(edge):
    sources=edge.get('sources')
    if isinstance(sources,list):return sources
    return [{'doc_id':edge.get('doc_id',''),'page':edge.get('page'),
             'quote':edge.get('quote',''),'text':edge.get('text',''),
             'lang':edge.get('lang') or _source_lang(edge.get('doc_id'),edge.get('quote',''))}]

def _merge_facts(edges):
    facts=[]; by_key={}
    for edge in edges:
        src=dict(edge.get('src') or {}); dst=dict(edge.get('dst') or {})
        if 'key' not in src or 'key' not in dst:continue
        dst['kind']=_normalize_kind(dst.get('kind'),dst.get('key'))
        key=(src.get('product') or edge.get('product') or '',src.get('key'),edge.get('rel'),dst.get('key'))
        fact=by_key.get(key)
        if fact is None:
            fact={'src':src,'rel':edge.get('rel'),'dst':dst,'sources':[],
                  'aliases':list(dict.fromkeys(_values(edge.get('aliases')))),'text':edge.get('text','')}
            by_key[key]=fact; facts.append(fact)
        else:
            for alias in _values(edge.get('aliases')):
                if alias not in fact['aliases']:fact['aliases'].append(alias)
            if not fact.get('text') and edge.get('text'):fact['text']=edge['text']
        known={(s.get('doc_id'),s.get('page'),s.get('quote'),s.get('text')) for s in fact['sources']}
        for source in _edge_sources(edge):
            item={'doc_id':source.get('doc_id',''),'page':source.get('page'),
                  'quote':source.get('quote',''),'text':source.get('text',''),
                  'lang':source.get('lang') or _source_lang(source.get('doc_id'),source.get('quote',''))}
            sk=(item['doc_id'],item['page'],item['quote'],item['text'])
            if sk not in known:known.add(sk);fact['sources'].append(item)
    return facts

def _preferred_source(fact, lang):
    sources=fact.get('sources') or []
    return next((s for s in sources if s.get('lang')==lang),sources[0] if sources else None)

_PRODUCT_ALIASES={
    'evdr':'ev', 'ever':'ev',
    'm1c':'m1', 'm1e':'m1',
    'oms':'oms',
}

def _product_keys(product):
    """Return normalized product names compatible with one registry value."""
    value=_fold(product)
    value=_PRODUCT_ALIASES.get(value,value)
    if value=='oms':return {'oms','oms1','oms2'}
    return {value} if value else set()

def _product_matches(requested, actual):
    return bool(_product_keys(requested) & _product_keys(actual))

def _hex_token(surface):
    s=_fold(surface)
    digits=s[2:] if s.startswith('0x') else s[:-1] if s.endswith('h') else None
    try:return 'hex:'+str(int(digits,16)) if digits else None
    except ValueError:return None  # ranges like 01~0x0f are not one code

def _entity_index(edges, products=None):
    allowed=list(products or []); index={}
    for edge in edges:
        src=edge.get('src') or {}
        product=src.get('product')
        if allowed and not any(_product_matches(p,product) for p in allowed):continue
        for node_index,node_data in enumerate((src,edge.get('dst') or {})):
            key=node_data.get('key')
            if not key:continue
            node=(key,product)
            suffix=key.split(':',1)[1] if ':' in key else ''
            surfaces=[key,*_values(node_data.get('aliases'))]
            if key.startswith('protocol:') and len(suffix)>=3 and not suffix.isdigit():surfaces.append(suffix)
            if node_index==0:
                surfaces.extend(_values(edge.get('aliases')))
                # Edge text is a search representation; quote remains evidence.
                surfaces.extend(_values(edge.get('text')))
                surfaces.extend(_values([s.get('text','') for s in _edge_sources(edge)]))
            for surface in surfaces:
                folded=unicodedata.normalize('NFKC',str(surface)).casefold().strip()
                if folded:index.setdefault(folded,set()).add(node)
                compact=_fold(surface)
                if compact:index.setdefault(compact,set()).add(node)
                token=_hex_token(surface)
                if token:index.setdefault(token,set()).add(node)
    return index

def _index_for(edges):
    cache_key=id(edges)
    cached=_INDEX_CACHE.get(cache_key)
    if cached is not None and cached[0] is edges:return cached[1]
    index=_entity_index(edges)
    _INDEX_CACHE[cache_key]=(edges,index)
    return index

def valid(r):
    # A node key needs a name after its kind prefix ("protection:" alone names nothing).
    if any(not str((r.get(side) or {}).get('key','')).split(':',1)[-1].strip() for side in ('src','dst')):return False
    try: page=spec_v3.pages(r['doc_id']).get(int(r['page']))
    except (OSError,KeyError,TypeError,ValueError): return False
    return page is not None and mvp4.has(mvp_index.ws(r.get('quote','')),page)

def build():
    global _LOADED_EDGES
    keep=[]; dropped=[]; dropped_kind=0
    for f in sorted(PARTS.glob('*.jsonl')):
        for ln in f.read_text('utf8').splitlines():
            if not ln.strip():continue
            r=json.loads(ln)
            r['dst']=dict(r.get('dst') or {})
            r['dst']['kind']=_normalize_kind(r['dst'].get('kind'),r['dst'].get('key'))
            if r['dst']['kind'] is None:
                dropped.append(r); dropped_kind+=1
                continue
            (keep if valid(r) else dropped).append(r)
    dedup=[]; seen=set()
    for r in keep:
        k=(r['src']['kind'],r['src']['key'],r['src']['product'],r['rel'],r['dst']['kind'],r['dst']['key'],r['doc_id'],r['page'],r['text'])
        if k not in seen:seen.add(k);dedup.append(r)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in dedup),'utf8')
    _LOADED_EDGES=_merge_facts(dedup)
    _INDEX_CACHE.clear()
    from collections import Counter
    a=Counter(x['doc_id'] for x in dedup); b=Counter(x.get('doc_id','unknown') for x in dropped)
    for d in sorted(set(a)|set(b)): print(f'{d}: kept {a[d]}, dropped {b[d]}')
    print(f'total kept {len(dedup)}, dropped {len(dropped)} (kind {dropped_kind})')
    return dedup

def load():
    global _LOADED_EDGES
    if _LOADED_EDGES is None:
        rows=[json.loads(x) for x in OUT.read_text('utf8').splitlines() if x.strip()] if OUT.exists() else []
        _LOADED_EDGES=_merge_facts(rows)
        _index_for(_LOADED_EDGES)
    return _LOADED_EDGES

def link(question, products):
    edges=load(); toks=[]
    q=unicodedata.normalize('NFKC',question)
    patterns=((rf'(?:閃(?:爍)?|flashes?|blinks?)\s*{_NUM_PATTERN}\s*(?:下|次|times?)?|{_NUM_PATTERN}\s*blinks?', 'blink'),
              (r'(?:AL\s*[- ]?\s*\d{1,4}|alarm\s*[- ]?\s*\d{1,4}|(?:警報|報警|錯誤碼|故障碼)\s*\d{1,4}|\d{1,4}\s*號)', 'alarm'),
              (r'\b\d{2}[-.]\d{2}\b','parameter'),
              (r'(?<![\w])(?:0x[0-9a-f]{1,4}|[0-9a-f]{2,4}h)(?![\w])','hex'))
    for pat,kind in patterns:
        for m in re.finditer(pat,q,re.I):
            if kind=='hex':
                token=_hex_token(m.group())
                if token:toks.append(('surface',token))
            else:
                key=normalize(m.group(),kind)
                if ':' in key:toks.append(('key',key))
    for key in lookup_v3.keys(q):toks.append(('key','param:'+str(key).casefold()))
    if not products:
        try:
            import reason
            products=reason.resolve_products(question)
        except Exception:
            products=[]
    prodset=list(products or [])
    index=_index_for(edges)
    found=[]
    indexed_keys={}
    for values in index.values():
        for key,product in values:indexed_keys.setdefault(key,set()).add(product)
    def allowed_product(product):
        return not prodset or any(_product_matches(p,product) for p in prodset)
    def add_nodes(nodes):
        found.extend(key for key,product in nodes if allowed_product(product))
    for typ,val in toks:
        if typ=='key':
            if val in indexed_keys and any(allowed_product(p) for p in indexed_keys[val]):found.append(val)
        else:add_nodes(index.get(val,()))
    compact_text=_fold(q)
    # Generate query substrings once, then use the prebuilt alias/key index.
    # This handles spacing, hyphens and case through _fold without scanning
    # every edge text for every query.
    for start in range(len(compact_text)):
        for end in range(start+3,min(len(compact_text),start+129)+1):
            surface=compact_text[start:end]
            if len(surface)<4 and not re.search(r'\d',surface):continue
            if surface in _QUERY_STOPWORDS:continue
            nodes=index.get(surface)
            if nodes:add_nodes(nodes)
    return list(dict.fromkeys(found))

def pages(question, products, hops=2):
    if not products:return []
    toks=set(link(question,products))
    productset=list(products or [])
    edges=load(); selected=[]; seen_edges=set(); frontier=set(toks)
    def allowed(e):
        return not productset or any(_product_matches(p,e.get('src',{}).get('product')) for p in productset)
    # Relations are traversable in either direction. This lets a query match a
    # destination node (for example, a blink pattern) and reach its source node.
    for depth in range(max(0,min(int(hops),2))+1):
        next_frontier=set()
        for i,e in enumerate(edges):
            if i in seen_edges or not allowed(e):continue
            src=(e.get('src') or {}).get('key'); dst=(e.get('dst') or {}).get('key')
            if src not in frontier and dst not in frontier:continue
            seen_edges.add(i)
            # A directly matched source node is the strongest evidence. A
            # matched destination is one link away from the fact's source.
            fact_hop=depth if src in frontier else depth+1
            selected.append((fact_hop,len(src or '') if src in toks else 0,e))
            if src and src not in frontier:next_frontier.add(src)
            if dst and dst not in frontier:next_frontier.add(dst)
        frontier=next_frontier
        if not frontier:break
    if not selected and re.search(r'\b\d{2}[-.]\d{2}\b',question):
        for r in lookup_v3.lookup(question,lookup_v3.load(),productset or None):
            selected.append((2,0,{'doc_id':r['doc_id'],'page':r['page'],'text':' | '.join(r['row'])}))
    lang='zh' if re.search(r'[\u3400-\u9fff]',question) else 'en'
    by_page={}
    for fact_hop,specificity,e in selected:
        for source in _edge_sources(e):
            if source.get('doc_id') is None or source.get('page') is None:continue
            k=(source['doc_id'],int(source['page']))
            entry=by_page.setdefault(k,{'hop':fact_hop,'specificity':specificity,'facts':set(),'text':source.get('text','') or e.get('text',''),
                                         'lang':source.get('lang') or _source_lang(k[0],source.get('quote',''))})
            entry['hop']=min(entry['hop'],fact_hop)
            entry['specificity']=max(entry['specificity'],specificity)
            entry['facts'].add(id(e))
            if not entry['text']:
                entry['text']=e.get('text','')
    return [(doc,page,by_page[(doc,page)]['text']) for doc,page in sorted(
        by_page,
        key=lambda k:(by_page[k]['hop'], -by_page[k]['specificity'], -len(by_page[k]['facts']),
                      0 if by_page[k]['lang']==lang else 1, k[0], k[1]))]

def chain(question, products, cap=8):
    """Return linked graph facts as an ordered, language-preferred premise chain."""
    if not products:return []
    try:limit=max(0,int(cap))
    except (TypeError,ValueError):limit=0
    if limit==0:return []
    toks=set(link(question,products)); productset=list(products or [])
    edges=_merge_facts(load()); frontier=set(toks); selected=[]; seen=set()
    def allowed(fact):
        actual=(fact.get('src') or {}).get('product')
        return not productset or any(_product_matches(p,actual) for p in productset)
    linked_codes={key for key in toks if key.split(':',1)[0] in ('alarm','blink','signal')}
    # A directly linked blink/signal entity can name its corresponding alarm
    # code in the same fact. Allow that paired code, but do not expand through
    # shared cause/check nodes into other alarm codes.
    for fact in edges:
        if not allowed(fact):continue
        src=(fact.get('src') or {}).get('key');dst=(fact.get('dst') or {}).get('key')
        if src in toks and dst and dst.split(':',1)[0] in ('alarm','blink','signal'):
            linked_codes.add(dst)
        if dst in toks and src and src.split(':',1)[0] in ('alarm','blink','signal'):
            linked_codes.add(src)
    for depth in range(3):
        next_frontier=set()
        for fact in edges:
            if id(fact) in seen or not allowed(fact):continue
            src=(fact.get('src') or {}).get('key');dst=(fact.get('dst') or {}).get('key')
            if src not in frontier and dst not in frontier:continue
            if src and src.split(':',1)[0] in ('alarm','blink','signal') and src not in linked_codes:continue
            seen.add(id(fact));selected.append((depth if src in frontier else depth+1,fact))
            if src and src not in frontier:next_frontier.add(src)
            if dst and dst not in frontier:next_frontier.add(dst)
        frontier=next_frontier
        if not frontier:break
    lang='zh' if re.search(r'[\u3400-\u9fff]',question) else 'en'
    selected.sort(key=lambda pair:(pair[0],
                                   _REL_ORDER.get(pair[1].get('rel'),4),
                                   0 if (_preferred_source(pair[1],lang) or {}).get('lang')==lang else 1))
    if len(selected)>limit:
        chosen=selected[:limit]
        reset=next((pair for pair in selected[limit:] if pair[1].get('rel')=='reset'),None)
        if reset is not None and limit:
            chosen[-1]=reset
            chosen.sort(key=lambda pair:(pair[0],
                                         _REL_ORDER.get(pair[1].get('rel'),4),
                                         0 if (_preferred_source(pair[1],lang) or {}).get('lang')==lang else 1))
        selected=chosen
    result=[]; texts=set()
    for _distance,fact in selected:
        source=_preferred_source(fact,lang)
        if not source:continue
        text=source.get('text') or fact.get('text') or ''
        if not text or text in texts:continue
        texts.add(text)
        result.append({'src':fact.get('src'),'rel':fact.get('rel'),'dst':fact.get('dst'),
                       'doc_id':source.get('doc_id'),'page':source.get('page'),
                       'quote':source.get('quote',''),'text':text,'lang':source.get('lang')})
        if len(result)>=limit:break
    return result

def passages(question,products,chunks,cap=4):
    if not products:return []
    result=[]
    for doc,page,text in pages(question,products):
        c=next((c for c in chunks if c['doc_id']==doc and c.get('pages') and c['pages'][0]<=page<=c['pages'][-1]),None)
        if c:
            p=next((x for x in result if x.get('chunk_id')==c.get('chunk_id')),None)
            if p is None:
                p=dict(c); p['text']=p['text']+'\n[Graph edge] '+text; p['_graph_pages']=[]
                result.append(p)
            if page not in p['_graph_pages']:p['_graph_pages'].append(page)
        if len(result)>=cap:break
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--build',action='store_true');ap.parse_args()
    build()
