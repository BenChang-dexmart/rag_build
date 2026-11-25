import sys,re,json,hashlib,os,glob,collections
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','sibling'))
from siblib import pages,norm,R
exec(open(os.path.join(HERE,'items_scope.py'),encoding='utf-8').read())
DOCS=sorted(os.path.basename(p)[:-3] for p in glob.glob(R+'corpus_v3/src/*.md'))
P={d:{p:norm(t) for p,t in pages(d).items()} for d in DOCS}
RAW={d:open(R+'corpus_v3/src/%s.md'%d,encoding='utf-8').read() for d in DOCS}
def tok(v,s): return re.search(r'(?<![A-Za-z0-9])'+re.escape(v)+r'(?![A-Za-z0-9])',s) is not None
errs=[];out=[]
for k,it in enumerate(I,1):
    iid=f'dsc-{k:03d}';gold=[];var=[];av=None
    if it['kind']=='s_same':
        for q in it['quotes']:
            for d in DOCS:
                for p,t in P[d].items():
                    if q in t: gold.append({'doc_id':d,'page':p,'quote':q})
        if not gold: errs.append(f'{iid} no gold')
        av=it['answer_value']
        for g in gold:
            if not tok(av,g['quote']) and av not in g['quote']: errs.append(f'{iid} av not in {g}')
        gate='PASS'
    elif it['kind']=='s_diff':
        for s,d,q,v in it['variants']:
            hits=[p for p,t in P[d].items() if q in t]
            if not hits: errs.append(f'{iid} variant quote not found {d} {q}');continue
            if v not in q: errs.append(f'{iid} value not in quote {v}')
            var.append({'series':s,'doc_id':d,'page':hits[0],'quote':q,'value':v})
            gold.append({'doc_id':d,'page':hits[0],'quote':q})
        if len({x['value'] for x in var})<2: errs.append(f'{iid} variants do not differ')
        gate='CLARIFY'
    else:
        for t in it['terms']:
            n=[d for d in DOCS if t.lower() in RAW[d].lower()]
            if n: errs.append(f'{iid} term {t} found in {n}')
        gate='ABSTAIN'
    out.append({'id':iid,'question':it['q'],'lang':it['lang'],'type':'fact','products':[],'expected':it['expected'],
        'gold':gold,'variants':var,'trap':None,'answer_value':av,'expected_gate':gate,'scope_kind':it['kind'],'notes':it['notes']})
ids=[o['id'] for o in out]
if len(ids)!=len(set(ids)): errs.append('dup ids')
c=collections.Counter(o['scope_kind'] for o in out)
print('\n'.join(errs) or 'ALL CHECKS PASS',len(out),dict(c),dict(collections.Counter(o['lang'] for o in out)))
if not errs:
    path=os.path.join(HERE,'dev_scope.jsonl')
    with open(path,'w',encoding='utf-8') as f:
        for o in out: f.write(json.dumps(o,ensure_ascii=False)+'\n')
    print(hashlib.sha256(open(path,'rb').read()).hexdigest())
