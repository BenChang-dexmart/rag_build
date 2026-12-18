"""DEXRAG_MVP=3 python -m eval.h1.measure [--pytest BEFORE AFTER]

Replays the stored e1 run through the H1 exit (CPU only), once as stored and once with K1 (DEXRAG_EVQUOTE=1), and writes
result.json, result.md, the blind pack judge_pack.jsonl and its key judge_key.json."""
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

# fable-next-h1.md, H1b table (2026-12-19). Registered before the run; a different number is reconciled, not tuned.
REGISTERED = {
    'stored': dict(
        F1=dict(total=59,answer=53,abstain=6,classes=dict(dip=15,note=23,pdo=30)), F2=0, F3=[], F4=45,
        F5=['dc-004','dn-008','ls-025','ls-027','ls-030'], F6a=[],
        F6b=dict(hit=49,of=55,missed=['dn-017','dn-018','dn-020','dn-021','ds2-012','ds3-014'],both_wrong=0),
        F7=['dd-004','mvp3-052','mvp3-081','mvp3-144'], F8=589, F9=0, F10=[59,59]),
    'combined': dict(F1=dict(total=59,answer=54,abstain=5), F6b=dict(hit=50,of=56), F7=4, F8=589)}
K1 = ['dc-004','dn-024','dsc-004','dt-028','g3d-021','g4d-023','mvp3-231']
PACK_SEED = 20261219
V1_SHA256 = 'f8e8d9d94a783b7390ad056082b142b3fbfb20103734a0831c203ab2da02d513'  # hr_registry.json before version 2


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
    """The table rows an unrouted answer quoted, and whether a registry version holds them."""
    old = {(t['doc_id'],t['table']) for t in build_hr.build(1)['tables']}
    out = []
    for c,x in hr.citations(row['reply']):
        rows = hr.source_rows(c,x['quote'],x['text'])
        if not rows:
            out.append(dict(doc_id=c['doc_id'],page=x['pages'][0],table=None,row=x['quote'],v2=False,v1=False))
        for n,k in rows:
            page,_,raw = mvp4.src_lines(c['doc_id'])[k]
            out.append(dict(doc_id=c['doc_id'],page=page,table=n,line=k,row=raw,title=mvp4.row_tables(c['doc_id'])[n]['title'],
                            v2=(c['doc_id'],n) in reg['tabs'],v1=(c['doc_id'],n) in old))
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


def audit():
    seed = 20261217
    rng = random.Random(seed)
    docs = json.loads(Path('corpus_v3/docs.json').read_text())['docs']
    def sample(pool):
        return [dict(doc_id=t['doc_id'],pdf=Path(docs[t['doc_id']]['source_pdf']).name,pages=t['pages'],
                     table=t['table'],title=t['title'],rules=sorted(set(t['rules'])|({'dip'} if t['station'] else set())) or t.get('marks'))
                for t in rng.sample(pool,30)]
    near = [t for t in build_hr.inventory(list(chunks.values())) if t['marks'] and not t['rules'] and not t['station']]
    figures = []
    for doc in sorted({c['doc_id'] for c in chunks.values()}):
        source = Path('corpus_v3/src',doc+'.md').read_text()
        for match in re.finditer(r'<!-- fig ([^>]+)-->((?s:.*?))<!-- /fig -->',source):
            prose = '\n'.join(l for l in match[2].splitlines() if not l.strip().startswith('|'))
            if build_hr.DIP.search(prose):
                figures.append(match[1].strip())
    return dict(seed=seed,registered=sample(reg['tables']),near=sample(near),figure_blocks=figures)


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
        F2=len(hand&errors), F3=need['missing'], F4=len(hand&ok), F5=sorted((graded-passed)&good), F6a=f6a['leaked'],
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


def combined_matrix():
    """The stored raw outputs through the current checker with K1 on; a new directory every time."""
    with tempfile.TemporaryDirectory() as work:
        out = Path(work,'k1')
        subprocess.run([sys.executable,'-m','eval.replay.replay','--matrix',str(STORED),'--think','off','--dry-check',
                        '--index-root','.','--out',str(out)],check=True,stdout=subprocess.DEVNULL,
                       env=os.environ|dict(DEXRAG_MVP='3',DEXRAG_EVQUOTE='1',DEXRAG_HR='0'))
        rows = {x['id']:x for x in map(json.loads,(out/'matrix.jsonl').open())}
    assert list(rows)==list(matrix)
    return rows


def reply_changes(rows):
    claims = lambda r: [(x['text'],x['quote'],x['pages']) for x in r['claims']]
    return sorted(i for i in matrix if any(
        a['status']!=b['status'] or a['reply']!=b['reply'] or claims(a)!=claims(b)
        for a,b in ((matrix[i][k],rows[i][k]) for k in ('fact','reply'))))


def judge_pack(combined,changed):
    """Blind replies in the E pack's form (id, set, question, reference, R1). The reference is never cut: the E pack
    cut it at 1,500 characters."""
    key = {}
    for group,ids in (('handoff',combined['handoffs']),('k1_changed',changed)):
        for i in ids:
            key.setdefault(i,[]).append(group)
    order = sorted(key)
    random.Random(PACK_SEED).shuffle(order)
    pack = [dict(id=i,set=matrix[i]['set'],question=refs[i]['question'],
                 reference=json.dumps({k:v for k,v in refs[i].items() if k not in ('id','question','lang')},ensure_ascii=False),
                 R1=combined['rows'][i]['text']) for i in order]
    for x in pack:
        leak = re.search(r'DEXRAG|hr_handoff|EVQUOTE|EVCTX|llm_raw|k1_changed|"verdict"|fact_error',json.dumps(x))
        assert not leak,(x['id'],leak)
        assert all(x.values())
    with (OUT/'judge_pack.jsonl').open('w') as f:
        f.writelines(json.dumps(x,ensure_ascii=False)+'\n' for x in pack)
    (OUT/'judge_key.json').write_text(json.dumps({i:key[i] for i in sorted(key)},indent=1)+'\n')
    return dict(count=len(pack),seed=PACK_SEED,handoff=len(combined['handoffs']),k1_changed=len(changed),
                header_only=[sum(f(t['long'] for t in combined['rows'][i]['tables']) for i in combined['handoffs']) for f in (any,all)],
                other_edition=[i for i in combined['bilingual'] if not {t['doc_id'] for t in combined['rows'][i]['tables']}
                               & {g['doc_id'] for g in refs[i].get('gold') or refs[i].get('evidence')}],
                both=sorted(i for i,v in key.items() if len(v)==2))


def failures(text):
    return sorted({re.sub(r' - .*','',x) for x in text.splitlines() if x.startswith(('FAILED ','ERROR '))})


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
    if k=='F10':
        return f'{v[0]}/{v[1]}'
    if isinstance(v,list):
        return f'{len(v)}'+(f"（{'、'.join(map(str,v))}）" if v else '')
    return f'{v}'+{'F2':'/3','F4':'/561','F8':'/619'}.get(k,'')


def report(r):
    runs = {'存檔':r['stored'],'合併':r['combined']}
    off = verdict(runs)
    cell = lambda x: str(x).replace('|','\\|').replace('\n',' ')
    yes = lambda x: {True:'是',False:'**否**',None:'—'}[x]
    recall = shown('F6b',{k:r['stored']['metrics']['F6b']['value'][k] for k in ('hit','of')})
    old_line = lambda v: '達到' if v['hit']/v['of']>=.95 else '不過'
    calls = sum('llm_raw' in x['fact']['trace'] for x in matrix.values())
    md = ['# H1 CPU 帳（登記冊 v2：dip、pdo、note）','',
          '**'+(f'CPU 帳全部與登記值相同，2026-12-19 的過關線全部達到；F6b gold 召回 {recall}，原 95% 門檻{old_line(r['stored']['metrics']['F6b']['value'])}。盲評與看圖抽核未做，未凍結。' if not off else '未過：'+'；'.join(off)+'。')+'**',
          '','全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果；沒有讀封存題。基底 34e5e6b，未 commit。',
          '「存檔」＝e1 存檔回覆開 `DEXRAG_HR=1`；「合併」＝再開 `DEXRAG_EVQUOTE=1`，由現行 `mvp4.check()` 重新核對同一批 `llm_raw`。',
          f"基準：{len(matrix)} 題，已評 {len(graded)}，可用 {len(ok)}，通過 {len(passed)}，確認事實錯誤 {len(errors)}（{'、'.join(sorted(errors))}）。"]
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
           '下表是引擎綁定到的每一列（含整段退路）；「v2」「v1」是該表在不在登記冊。','',
           '|題號|兩位評審|gold 在登記冊的位置|實引文件、頁、表序、原始行|表標題|實引列|v2|v1|','|---|---|---|---|---|---|---|---|']
    inside = {True:'在',False:'不在'}
    for i,found in r['stored']['f6b'].items():
        where = '、'.join(f"{g['doc_id']} p{g['page']}" for g in r['stored']['rows'][i]['gold'])
        for x in found:
            x = dict(title='引文與它所在的段落都沒有表格列，整段退路也綁不到任何表') | x
            where_row = '不是表格列' if x['table'] is None else f"表 {x['table']} 行 {x['line']}"
            row = f"{x['doc_id']} p{x['page']} {where_row}|{cell(x['title'])}|{cell(x['row'])}|{inside[x['v2']]}|{inside[x['v1']]}"
            md.append(f"|{i}|{labels[i]['vA']}／{labels[i]['vB']}|{where}|{row}|")
    md += ['','## 口徑','',
           '- F2：轉人工的 3 題確認事實錯誤數；「新增」看兩件事：未轉題回覆與輸入相同、轉人工回覆表外只有固定句。語料與 PDF 的差異不在內。',
           f"- F3：四張指定表、{len(r['stored']['required']['mapping'])} 個映射分段、E4 {r['stored']['required']['e4']} 列、四題指定題。",
           '- F6a：不經 `hr.apply()` 與 `hr.citations()`，由 `mvp4.answer()` 重核 `llm_raw`，用模型自己寫的段號直接呼叫 `hr.bind()`；綁定函式本身是共用的。',
           '- F8：頁級估計。轉人工要 gold 登記且附表涵蓋該頁，或同文件另一語言版的對應章節；未轉題沿用舊評分；未評題不進分母。以盲評定案。',
           f'- F9：開關關與存檔相同、開關開未觸發題與輸入相同、{calls} 個 prompt 雜湊不變（另 {len(matrix)-calls} 題沒有呼叫模型）。',
           '- `equivalent()` 的 pin 分支在 v2 用不到，屬比對規則，沒有動。']
    s = r['registry']
    md += ['','## 登記冊','',f"規則 v{s['version']}，chunks SHA256 `{s['sha256']}`。{s['tables']} 張表，{s['rows']}/{s['total']} 列（{s['fraction']:.2%}，上限 35%）。其中 {s['station_only']} 張只因站號／局號名稱列而登記（例如 Modbus 訊息格式表）。",
           '','|類別|表|列|','|---|---|---|']
    md += [f"|{k}|{v['tables']}|{v['rows']}|" for k,v in s['classes'].items()]
    md += ['',f"v1 重建：`build_hr.py --version 1 --out PATH` 的 SHA256 是 `{r['v1_sha256']}`，與換版前的 `hr_registry.json` "
              f"{'逐位元相同' if r['v1_sha256']==V1_SHA256 else '**不同**'}。"
              '操作員否決、還原 v1 時，`hr.NAMES` 也要加回 `pin` 一行，否則第一題接線腳位會 KeyError。']
    md += ['','## 逐題（存檔）','','|題號|原狀態|類別|判定|附表文件、節與頁|實引段落|','|---|---|---|---|---|---|']
    x = r['stored']
    for i in x['handoffs']+x['missed']:
        y = x['rows'][i]
        kind = ('漏轉' if i in x['missed'] else '誤轉' if i in x['wrong'] else
                '未涵蓋' if i in x['wrong_table'] else '中英對應' if y['bilingual'] else '同頁')
        tables = '、'.join(f"{t['doc_id']} {t['section']} p{t['pages'][0]}–{t['pages'][1]}" for t in y['tables'])
        md.append(f"|{i}|{y['status']}|{','.join(y['classes'])}|{kind}|{tables}|{', '.join(dict.fromkeys(y['cites']))}|")
    p = r['pack']
    md += ['','## 盲評包','',f"`judge_pack.jsonl` {p['count']} 則：轉人工 {p['handoff']}＋K1 改變 {p['k1_changed']}，重複 {len(p['both'])}（{'、'.join(p['both'])}）只列一次。"
           f"回覆取自合併設定，順序種子 {p['seed']}；分組在 `judge_key.json`，不給評審。欄位照 E 盲評檔（只有一則回覆，欄名 R1）。"
           f"轉人工回覆中 {p['header_only'][0]} 則至少有一張附表、{p['header_only'][1]} 則所有附表，因超過 30 列或 2,500 字而依規格只印標題、表頭、列數與頁碼；"
           '評審在回覆裡看不到答案列，要用頁碼對 gold 判斷。'
           f"靠中英對應才算涵蓋的 {len(x['bilingual'])} 題中，{len(p['other_edition'])} 題附表的文件不在答案鍵的 gold 裡（{'、'.join(p['other_edition'])}），"
           '評審無法只憑盲評包確認。'
           'E 盲評檔的 reference 在 1,500 字截斷，本包沒有截斷。']
    audit_data = r['audit']
    md += ['','## PDF 抽核清單 v2（待 Claude 看圖）','',
           f"種子 {audit_data['seed']}。未登記樣本：表內、前五後四行或章節有 dip、pdo、note 標記而未登記的表；「類」欄是附近出現的標記。允許誤判 ≤1/60，必含 0 漏。",
           f"表外圖文有撥碼標記的 {len(audit_data['figure_blocks'])} 段（只報告）。"]
    for k,label in [('registered','登記'),('near','附近有標記，未登記')]:
        md += ['',f'### {label}（{len(audit_data[k])}）','','|文件|PDF|頁|表序|標題|類|','|---|---|---|---|---|---|']
        md += [f"|{t['doc_id']}|{t['pdf']}|{t['pages'][0]}–{t['pages'][1]}|{t['table']}|{cell(t['title'])}|{','.join(t['rules'])}|" for t in audit_data[k]]
    t = r['tests']
    md += ['','## 測試','','`DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages /data/Dexmart/rag/.venv/bin/python -m pytest --ignore=deploy --ignore=archive -q --tb=no --continue-on-collection-errors`',
           '',f"新增失敗：{'、'.join(t['added']) or '無'}。消失的失敗：{'、'.join(t['gone']) or '無'}。"]
    md += ['','先寫測試：換登記冊之前，`test_pin_table_is_answered`（ls-006 仍被轉人工，KeyError pin）與 `test_registry_versions`（version 1）失敗，換成 v2 後通過。',
           '`hr.py` 除了 `NAMES`，另把 `bind()` 拆成 `source_rows()` 加登記冊篩選，供 F6b 列出未登記的實引列；判定不變。',
           '`test_fact2_gpu.py` 的 deadline 測試時好時壞：本次改動前後都失敗，K1 的紀錄有一次通過（63 failed）。']
    for k,label in [('before','改動前（K1 之後、H1b 之前）'),('after','改動後')]:
        md += ['',f'### {label}','',t[k]['summary'],'','```',*t[k]['failures'],'```']
    return '\n'.join(md)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pytest',type=Path,nargs=2)
    args = parser.parse_args()
    tests = test_record(*args.pytest) if args.pytest else json.loads((OUT/'result.json').read_text())['tests']
    stored = ledger(matrix,REGISTERED['stored'])
    rows = combined_matrix()
    changed = reply_changes(rows)
    os.environ['DEXRAG_EVQUOTE'] = '1'
    combined = ledger(rows,REGISTERED['combined'])
    result = dict(stored=stored,combined=combined,k1_changed=changed,registry=statistics(),
                  v1_sha256=hashlib.sha256(build_hr.dumps(build_hr.build(1)).encode()).hexdigest(),
                  pack=judge_pack(combined,changed),audit=audit(),tests=tests)
    for x in (*stored['rows'].values(),*combined['rows'].values()):
        del x['text']  # the stored matrix and judge_pack.jsonl hold the replies
    result['off_registered'] = verdict(dict(stored=stored,combined=combined))
    (OUT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (OUT/'result.md').write_text(report(result))
    for name in ('stored','combined'):
        print(name,json.dumps({k:[m['value'],m['equal'],m['within']] for k,m in result[name]['metrics'].items()},ensure_ascii=False))
        print(' ',result[name]['f6a'],result[name]['violations'])
    print(result['off_registered'],changed==K1,result['pack'],result['registry'],result['v1_sha256'])


if __name__=='__main__':
    main()
