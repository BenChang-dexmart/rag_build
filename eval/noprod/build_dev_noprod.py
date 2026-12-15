"""Build dev_noprod.jsonl. Seed 20261215. Run after build_candidates.py."""
import json,re,random,glob,os,difflib,collections
SEED=20261215
R='/data/Dexmart/rag'; SRC=R+'/corpus_v3/src/'
ID=re.compile(r'^\d\d-\d\d$|^[0-9A-F]{4}h$')
SER={'dev':'DEV','bvp':'BVP','ev':'EV','lc1':'LC1','m1':'M1','afs':'AFS','rms1':'RMS1'}
def lang(doc): return 'en' if doc.endswith('-en') or doc.startswith('afs') else 'zh'
pages={}
def getpages(doc):
    if doc not in pages:
        t=open(SRC+doc+'.md',encoding='utf8').read()
        parts=re.split(r'<!-- page (\d+) -->',t); pages[doc]={int(parts[i]):parts[i+1] for i in range(1,len(parts),2)}
    return pages[doc]
def rawrow(doc,page,i):
    """raw table line on page whose first cell is id i (single id, no ~/<br>)."""
    for ln in getpages(doc).get(page,'').split('\n'):
        if ln.startswith('|'):
            c=[x.strip() for x in ln.strip().strip('|').split('|')]
            if c and any(x.lower()==i.lower() for x in c[:4]) and not any('~' in x or '<br>' in x for x in c[:4]): return ln,c
    return None,None
def clean(c): return re.sub(r'\[[^\]]*(手冊|中英版)[^\]]*\]','',c)
def quote(ln,c,n):
    """regex from first n cells (verbatim, whitespace tolerant)"""
    cells=[re.escape(clean(x).strip()) for x in c[:n]]
    return r'\|\s*'+r'\s*\|\s*'.join(cells)
uniq=json.load(open('cand_unique.json')); shared=json.load(open('cand_shared.json'))
def bad(c): return any('手冊' in x or '中英版' in x for x in c)
# ---- unique pool: (id, product, lang) -> (doc,page,line,cells)
pool=collections.defaultdict(dict); seenln={}
for i,v in uniq.items():
    if v['product'] not in SER or not ID.match(i) and not ID.match(i.upper().replace('H','h')): continue
    for d,pg,row in v['rows']:
        ln,c=rawrow(d,pg,i)
        if ln and (d,ln) in seenln and seenln[(d,ln)]!=i: continue
        if ln: seenln[(d,ln)]=i
        if ln and not bad(c) and len(c)>=4 and not any(re.fullmatch(r'(Reserved|保留)',x) for x in c):
            pool[(i,v['product'])].setdefault(lang(d),(d,pg,ln,c))
print('unique pool',len(pool),collections.Counter(k[1] for k in pool))
rng=random.Random(SEED)
keys=sorted(pool); rng.shuffle(keys)
chosen=[];used=set();fam=collections.Counter()
def take(lg,n):
    out=[]
    for k in keys:
        if k in used or lg not in pool[k]: continue
        fam_k=(k[1],k[0][:2])
        if fam[fam_k]>=(3 if k[0][:2]=='33' else 7): continue
        used.add(k);fam[fam_k]+=1;out.append((k,lg))
        if len(out)==n: break
    return out
sel=take('zh',14)+take('en',6)
sel=[(('02-27','bvp'),lg) if k==('0800h','ev') else (('4a0eh','dev'),lg) if k==('4a16h','dev') else (k,lg) for k,lg in sel]
# second-read 12-15: original PDF prints 4A616h (typo) for the 4A16h row; src silently corrected -> not verbatim, swap for 4A0Eh.
# second-read 12-15: 0800h also printed in canopen (Modbus Address 0x0800 of 08-01) -> not series-unique; swap for BVP 02-27 (BVP manuals only).
_pg=[p for p,t in getpages('bvp-com-en').items() if re.search(r'^\| 02-27 \|',t,re.M)][0]
_ln,_c=rawrow('bvp-com-en',_pg,'02-27')
pool[('02-27','bvp')]={'en':('bvp-com-en',_pg,_ln,_c)}
# ---- control pool
cpool=[]
for i,pm in shared.items():
    if not re.fullmatch(r'\d\d-\d\d',i): continue
    got={}
    for p in pm:
        if p not in SER: continue
        for d,pg,row in pm[p]:
            if lang(d)!='en' or p=='lc1': continue
            ln,c=rawrow(d,pg,i)
            if ln and not bad(c) and len(c)>=3 and len(c[1])>=6 and ']' not in c[1] and not re.fullmatch(r'(?i)on|off|[\d\s.,/-]*',c[1]) and p not in got: got[p]=(d,pg,ln,c)
    if len(got)<2: continue
    def nm(p):
        d,pg,ln,c=got[p]; n=c[1]
        return re.sub(r'^m[12] ?','',n.lower())
    ps=list(got); ok=any(difflib.SequenceMatcher(None,nm(a),nm(b)).ratio()<0.5 for a in ps for b in ps if a<b)
    if ok and not any(re.match(r'reserved',nm(p)) for p in ps): cpool.append((i,got))
print('control pool',len(cpool))
cpool.sort(key=lambda x:x[0]); rng.shuffle(cpool)
csel=cpool[:10]
json.dump({'seed':SEED,'unique_selected':[[k[0],k[1],lg] for k,lg in sel],'control_selected':[c[0] for c in csel],
           'unique_pool':sorted(f'{k[1]}:{k[0]}' for k in pool),'control_pool':sorted(c[0] for c in cpool)},open('selection.json','w'),ensure_ascii=False,indent=1)
# ---- questions
def qu(i,lg,kind,fam):
    isreg=i.endswith('h')
    if lg=='zh':
        t=['請問{x} {i} 是什麼設定？內容跟範圍是什麼？','{x} {i} 這個是做什麼用的？','想請教 {x} {i}，它代表什麼、可以設定多少？','我在手冊看到 {x} {i}，這項是在管什麼的？']
        x='寄存器' if isreg else '參數'
    else:
        t=['What does {x} {i} do, and what values does it take?','Can you tell me what {x} {i} is for?','I need to know the meaning and range of {x} {i}.']
        x='register' if isreg else 'parameter'
    return t[kind%len(t)].format(x=x,i=i if not isreg else i)
items=[]
n=0
for idx,(k,lg) in enumerate(sel):
    i,p=k; d,pg,ln,c=pool[k][lg]; n+=1
    idi=i.upper().replace('H','h') if i.endswith('h') else i
    cells=[clean(x).strip() for x in c]
    items.append(dict(id=f'np-{n:03d}',question=qu(idi,lg,idx,p),lang=lg,type='unique',expected_behavior='answer',products=[SER[p]],
      expected=f'{SER[p]} 手冊 {d} p{pg} 印：'+' | '.join(cells[:6])+f'。答案須說明此項屬於 {SER[p]} 系列。' if lg=='zh' else f'{SER[p]} manual {d} p{pg} prints: '+' | '.join(cells[:6])+f'. The answer must state that this item belongs to the {SER[p]} series.',
      gold=[dict(doc_id=d,page=pg,quote=quote(ln,c,min(len(c),5)))],notes=f'unique: id {idi} appears in the {SER[p]} manuals only (lookup_v3 + full src text scan).'))
for idx,(i,got) in enumerate(csel):
    n+=1; lg='zh' if idx<7 else 'en'
    desc='; '.join(f'{SER[p]} 為「{clean(got[p][3][1])}」' for p in got) if lg=='zh' else '; '.join(f'{SER[p]}: "{clean(got[p][3][1])}"' for p in got)
    items.append(dict(id=f'np-{n:03d}',question=qu(i,lg,idx,'x'),lang=lg,type='control',expected_behavior='clarify',products=[SER[p] for p in got],
      expected=(f'參數 {i} 在不同系列意義不同（{desc}），題目沒說產品，應先反問是哪個產品／系列，不可直接挑一個答。' if lg=='zh' else f'Parameter {i} means different things in different series ({desc}); the product is not stated, so ask which product before answering.'),
      gold=[dict(doc_id=got[p][0],page=got[p][1],quote=quote(got[p][2],got[p][3],3)) for p in got],notes=f'control: {i} printed in {len(got)} series with differing names.'))
SR={'np-028':'二讀：弱 control——DEV「NET-X4 function」與 EV 09-05「NET-X4 input function」同義，只有 BVP 的 NET-X5 編號不同；EV 另有一列 09-05 為遠端輸出功能。可保留但鑑別力低。',
 'np-023':'二讀：BVP 手冊同一列也印 02-04 保留（與 DEV 相同），products 未列 BVP；不影響 clarify 判定。',
 'np-004':'二讀：canopen 手冊以通用 3008h ParameterEEP 08-XX（子索引 01h~20h）涵蓋所有系列，但未印 08-32 的名稱／意義；只有 DEV 手冊印出，視為唯一。',
 'np-015':'二讀：同 np-004，canopen 只有通用 08-XX 對映；08-03 的意義只有 EV 手冊印出。',
 'np-018':'二讀：同 np-004，canopen 只有通用 08-XX 對映；08-02 的意義只有 EV 手冊印出。'}
for it in items:
    if it['id'] in SR: it['notes']+=' '+SR[it['id']]
with open('dev_noprod.jsonl','w',encoding='utf8') as f:
    for it in items: f.write(json.dumps(it,ensure_ascii=False)+'\n')
print(len(items),collections.Counter(i['lang'] for i in items))
