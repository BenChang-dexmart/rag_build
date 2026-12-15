"""Helpers: build gold quotes from original corpus_v3/src lines (verbatim, regex = escaped line prefix)."""
import re, json
SRC='/data/Dexmart/rag/corpus_v3/src'
_cache={}
def pages(doc):
    if doc not in _cache:
        t=open(f'{SRC}/{doc}.md',encoding='utf-8').read()
        parts=re.split(r'<!-- page (\d+) -->',t)
        _cache[doc]={int(parts[i]):parts[i+1] for i in range(1,len(parts),2)}
    return _cache[doc]
def _clip(l):
    l=l.rstrip()
    for m in ('[手冊','[中英版','[判讀'):
        if m in l: l=l[:l.index(m)]
    return l
def G(doc,page,rx,n=None):
    """all lines on page matching rx -> gold dicts. page None => unique page."""
    P=pages(doc)
    if page is None:
        hits=[p for p,t in P.items() if any(re.search(rx,l) for l in t.split('\n'))]
        assert len(hits)==1,(doc,rx,hits)
        page=hits[0]
    ls=list(dict.fromkeys(l for l in P[page].split('\n') if re.search(rx,l)))
    assert ls,(doc,page,rx)
    if n is not None: assert len(ls)==n,(doc,page,rx,len(ls),ls)
    out=[]
    for l in ls:
        c=_clip(l)
        out.append(dict(doc_id=doc,page=page,quote=c,regex='^'+re.escape(c)))
    return out
def S(doc,page,rx):
    """sub-line quote: regex given by caller must match once on the page."""
    P=pages(doc)
    if page is None:
        hits=[p for p,t in P.items() if re.search(rx,t,re.M)]
        assert len(hits)==1,(doc,rx,hits); page=hits[0]
    m=re.search(rx,P[page],re.M); assert m,(doc,page,rx)
    return [dict(doc_id=doc,page=page,quote=m.group(0),regex=rx)]
def T(doc,page,heading_rx,n):
    """first n data rows of the table that follows the heading line on that page."""
    L=pages(doc)[page].split('\n'); out=[]
    i=next(k for k,l in enumerate(L) if re.search(heading_rx,l))
    for l in L[i+1:]:
        if l.startswith('|') and not re.match(r'^\|[-: |]+\|$',l) and not re.match(r'^\|\s*Pin\b',l):
            c=_clip(l); out.append(dict(doc_id=doc,page=page,quote=c,regex='^'+re.escape(c)))
            if len(out)==n: break
    assert len(out)==n,(doc,page,heading_rx,len(out))
    return out
