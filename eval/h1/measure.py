"""DEXRAG_MVP=3 python -m eval.h1.measure [--out DIR] [--pytest BEFORE AFTER [BEFORE AFTER ...]]

Replays the stored e1 run through the H1 exit (CPU only) with the registry built from hr_list.json (version 4), once as
stored and once with K1 (DEXRAG_EVQUOTE=1), and writes result.json, result.md, the re-grading pack judge_pack_v4.jsonl and
its key judge_key_v4.json. The numbers are held against the lines of docs/briefs/2026-12-19/fable-h1d.md section 4.1 only:
the list was not known beforehand, so no value is registered. The version 3 run it is compared with is commit 578ff13."""
import argparse
import hashlib
import json
import math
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
matrix = {x['id']:x for x in map(json.loads,map(infer_scope.as_now,STORED.open()))}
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

K1 = ['dc-004','dn-024','dsc-004','dt-028','g3d-021','g4d-023','mvp3-231']
SEED = 20261221
V3_COMMIT = '578ff13'
V1_SHA256 = 'f8e8d9d94a783b7390ad056082b142b3fbfb20103734a0831c203ab2da02d513'  # hr_registry.json before version 2
BLIND = [ROOT/f'gpu_job/{x}/judge/blind.jsonl' for x in ('h1b','h1c')]  # the replies as they were graded, the later last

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
    return dict(text=out['reply'],served=live['reply'],live_match=live_match,triggers=triggers,status=saved['status'],gold=g,classes=h.get('class',[]),covered=covered,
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
    """The table rows an unrouted answer quoted, and whether registry versions 4 and 3 hold them."""
    old = {(t['doc_id'],t['table']) for t in build_hr.build(3)['tables']}
    out = []
    for c,x in hr.citations(row['reply']):
        rows = hr.source_rows(c,x['quote'],x['text'])
        if not rows:
            out.append(dict(doc_id=c['doc_id'],page=x['pages'][0],table=None,row=x['quote'],v4=False,v3=False))
        for n,k in rows:
            page,_,raw = mvp4.src_lines(c['doc_id'])[k]
            out.append(dict(doc_id=c['doc_id'],page=page,table=n,line=k,row=raw,title=mvp4.row_tables(c['doc_id'])[n]['title'],
                            v4=(c['doc_id'],n) in reg['tabs'],v3=(c['doc_id'],n) in old))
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
    """Version 3 -> version 4: tables added, tables removed, and tables with other classes or other rows."""
    old,new = ({(t['doc_id'],t['table']):t for t in r['tables']} for r in (build_hr.build(3),reg))
    side = lambda t: t and dict(title=t['title'],rules=t['rules'],station=t['station'])
    return [dict(doc_id=k[0],table=k[1],kind='新增' if k not in old else '移出' if k not in new else '改列或改類',
                 v3=side(old.get(k)),v4=side(new.get(k)))
            for k in sorted(old.keys()|new.keys()) if k not in old or k not in new
            or any(old[k][f]!=new[k][f] for f in ('rules','station'))]


def statistics():
    tabs = reg['tables']
    counts = {}
    for k in hr.NAMES:
        sizes = [t['rows'] if k in t['rules'] else len(t['station']) for t in tabs
                 if k in t['rules'] or k=='dip' and t['station']]
        counts[k]=dict(tables=len(sizes),rows=sum(sizes))
    n = build_hr.registered_rows(reg)
    return dict(sha256=reg['sha256'],list_sha256=reg['list_sha256'],version=reg['version'],tables=len(tabs),station_only=sum(not t['rules'] for t in tabs),rows=n,total=reg['total'],
                fraction=n/reg['total'],classes=counts)


def ledger(source):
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

    metrics = {k:dict(value=v,within=within.get(k)) for k,v in values.items()}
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


def judge_pack(combined,out):
    """The re-grading pack (fable-h1d.md 4.1), in the earlier packs' form: the new hand-offs, those that read otherwise
    than when they were graded, replies no longer handed off that are not the stored ones, and seven controls drawn from
    the unchanged hand-offs. A hand-off is shown as it is served: the hook sees the reply before the controller, which for
    do-017 attaches one table where the graded reply had two (h1c-verdict.md). The key says which is which."""
    blind = {x['id']:x for p in BLIND for x in map(json.loads,map(infer_scope.as_now,p.open()))}
    before = set(json.loads(subprocess.run(['git','show',f'{V3_COMMIT}:eval/h1/result.json'],check=True,capture_output=True).stdout)['combined']['handoffs'])
    hand = set(combined['handoffs'])
    text = lambda i: combined['rows'][i]['served' if i in hand & set(combined['live_differences']) else 'text']
    added,dropped,kept = sorted(hand-before),sorted(before-hand),sorted(hand&before)
    differ = [i for i in kept if i not in blind or text(i)!=blind[i]['R1']]
    back = [i for i in dropped if text(i)!=matrix[i]['reply']['reply']]
    key = {i:'control' for i in random.Random(SEED).sample(sorted(set(kept)-set(differ)),7)}
    key |= {i:'changed' for i in differ}|{i:'dropped' for i in back}|{i:'new' for i in added}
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
    with (out/'judge_pack_v4.jsonl').open('w') as f:
        f.writelines(json.dumps(x,ensure_ascii=False)+'\n' for x in pack)
    (out/'judge_key_v4.json').write_text(json.dumps({i:key[i] for i in sorted(key)},indent=1)+'\n')
    gold_handoffs = combined['gold_handoffs']
    return dict(count=len(pack),seed=SEED,added=added,dropped=dropped,kept=len(kept),differ=differ,dropped_differ=back,
                gold_handoffs=gold_handoffs,handoff_ok_line=math.ceil(gold_handoffs*95/100))


def failures(text):
    return sorted({re.sub(r' - .*','',x) for x in text.splitlines() if x.startswith(('FAILED ','ERROR ','SUBFAILED'))})


def test_record(before,after):
    out = {k:dict(summary=p.read_text().strip().splitlines()[-1],failures=failures(p.read_text()))
           for k,p in (('before',before),('after',after))}
    a,b = (set(out[k]['failures']) for k in ('before','after'))
    return out|dict(added=sorted(b-a),gone=sorted(a-b))


def verdict(runs):
    """The lines not met, per run."""
    return [f'{name} {k} 未達過關線' for name,r in runs.items() for k,m in r['metrics'].items() if m['within'] is False]


LINES = dict(F1='≤150 題且登記列 ≤35%',F2='不得新增',F3='缺漏 0',F6a='漏轉 0',F6b='漏轉且兩位評審都判錯 0（召回率只照實報）',F7='≤6',
             F8='≥589/619',F9='0',F10='100%')


def shown(k,v):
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
    md = ['# H1 CPU 帳（登記冊 v4：dip、pdo、note）','',
          '**'+(f'過關線全部達到；F6b gold 召回 {recall}，原 95% 門檻{old_line(r['stored']['metrics']['F6b']['value'])}。盲評未做，未凍結。' if not off else '未過：'+'；'.join(off)+'。')+'**',
          '','全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果；沒有讀封存題。規格：`docs/briefs/2026-12-19/fable-h1d.md` 第四節；名單在看圖前不知道，所以只比線，沒有登記值。',
          '「存檔」＝e1 存檔回覆開 `DEXRAG_HR=1`；「合併」＝再開 `DEXRAG_EVQUOTE=1`，由現行 `mvp4.check()` 重新核對同一批 `llm_raw`。',
          f"基準：{len(matrix)} 題，已評 {len(graded)}，可用 {len(ok)}，通過 {len(passed)}，確認事實錯誤 {len(errors)}（{'、'.join(sorted(errors))}）。"]
    off_runs = r['switches_off']
    md += ['','重放（不經轉人工，`DEXRAG_HR`、`DEXRAG_EVQUOTE` 都關）：','',
           f"- e1 存檔當時的設定（`DEXRAG_EVCTX=1`）：{off_runs['as_stored']}；登記 exact 728、fact_exact 716。",
           f"- 三個開關全關（`DEXRAG_EVCTX` 也關）：{off_runs['all_off']}；與存檔不同的題：{'、'.join(off_runs['all_off_differs']) or '無'}。"
           '存檔是開著 `DEXRAG_EVCTX` 跑出來的，差別來自那個開關；cbf9ff9 在同樣設定下的回覆與這次完全相同。']
    for name,x in runs.items():
        md += ['',f'## {name}','','|項目|實測|過關線|達到|','|---|---|---|---|']
        for k,m in x['metrics'].items():
            md.append(f"|{k}|{shown(k,m['value'])}|{LINES.get(k,'只報告')}|{yes(m['within'])}{'；原 95% 線 **'+old_line(m['value'])+'**' if k=='F6b' else ''}|")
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
           '下表是引擎綁定到的每一列（含整段退路）；「v4」「v3」是該表在不在登記冊。','',
           '|題號|兩位評審|gold 在登記冊的位置|實引文件、頁、表序、原始行|表標題|實引列|v4|v3|','|---|---|---|---|---|---|---|---|']
    inside = {True:'在',False:'不在'}
    for i,found in r['stored']['f6b'].items():
        where = '、'.join(f"{g['doc_id']} p{g['page']}" for g in r['stored']['rows'][i]['gold'])
        for x in found:
            x = dict(title='引文與它所在的段落都沒有表格列，整段退路也綁不到任何表') | x
            where_row = '不是表格列' if x['table'] is None else f"表 {x['table']} 行 {x['line']}"
            row = f"{x['doc_id']} p{x['page']} {where_row}|{cell(x['title'])}|{cell(x['row'])}|{inside[x['v4']]}|{inside[x['v3']]}"
            md.append(f"|{i}|{labels[i]['vA']}／{labels[i]['vB']}|{where}|{row}|")
    md += ['','## 口徑','',
           '- F2：轉人工的 3 題確認事實錯誤數；「新增」看兩件事：未轉題回覆與輸入相同、轉人工回覆表外只有固定句。語料與 PDF 的差異不在內。',
           f"- F3：四張指定表、{len(r['stored']['required']['mapping'])} 個映射分段、E4 {r['stored']['required']['e4']} 列、四題指定題。",
           '- F6a：不經 `hr.apply()` 與 `hr.citations()`，由 `mvp4.answer()` 重核 `llm_raw`，用模型自己寫的段號直接呼叫 `hr.bind()`；綁定函式本身是共用的。',
           '- F8：頁級估計。轉人工要 gold 登記且附表涵蓋該頁，或同文件另一語言版的對應章節；未轉題沿用舊評分；未評題不進分母。以盲評定案。',
           f'- F9：開關關與存檔相同、開關開未觸發題與輸入相同、{calls} 個 prompt 雜湊不變（另 {len(matrix)-calls} 題沒有呼叫模型）。',
           '- `equivalent()` 的 pin 分支在 v3、v4 用不到，屬比對規則，沒有動。']
    s = r['registry']
    md += ['','## 登記冊','',f"版本 {s['version']}，由 `hr_list.json`（SHA256 `{s['list_sha256']}`）建成，chunks SHA256 `{s['sha256']}`。{s['tables']} 張表，{s['rows']}/{s['total']} 列（{s['fraction']:.2%}，上限 35%）。其中 {s['station_only']} 張只登記個別列（開關列，或參數表裡設定站號的列）。啟動時另比對 `corpus_v3/src` 28 本的 SHA256。",
           '','|類別|表|列|','|---|---|---|']
    md += [f"|{k}|{v['tables']}|{v['rows']}|" for k,v in s['classes'].items()]
    md += ['',f"`build_hr.py --version 1`、`2`、`3` 仍可重建到別的路徑（v1 SHA256 `{r['v1_sha256']}`，"
              f"{'與當時逐位元相同' if r['v1_sha256']==V1_SHA256 else '**與當時不同**'}），但 `hr.load()` 只收 version 4。"]
    c,p = r['changes'],r['pack']
    ids = lambda xs: '、'.join(xs) or '無'
    held = lambda t: '—' if t is None else '、'.join(t['rules']) or f"dip 列 {'、'.join(map(str,t['station']))}"
    md += ['','## v3→v4 變動表','',f"共 {len(c)} 張。每一項的依據（兩位一致或裁決理由）在 `eval/h1/view/audit.json`。",'',
           '|變動|文件|表序|標題|v3|v4|','|---|---|---|---|---|---|']
    md += [f"|{x['kind']}|{x['doc_id']}|{x['table']}|{cell((x['v4'] or x['v3'])['title'])}|{held(x['v3'])}|{held(x['v4'])}|" for x in c]
    md += ['','|回覆（合併設定，對 v3）|則數|題號|','|---|---|---|',
           f"|新增轉人工|{len(p['added'])}|{ids(p['added'])}|",
           f"|不再轉人工|{len(p['dropped'])}|{ids(p['dropped'])}|",
           f"|仍轉人工|{p['kept']}|與已評版本逐字不同：{ids(p['differ'])}|",'',
           f"不再轉人工的回覆與 e1 存檔回覆逐字不同：{ids(p['dropped_differ'])}。"]
    md += ['','## 逐題（存檔）','','|題號|原狀態|類別|判定|附表文件、節與頁|實引段落|','|---|---|---|---|---|---|']
    x = r['stored']
    for i in x['handoffs']+x['missed']:
        y = x['rows'][i]
        kind = ('漏轉' if i in x['missed'] else '誤轉' if i in x['wrong'] else
                '未涵蓋' if i in x['wrong_table'] else '中英對應' if y['bilingual'] else '同頁')
        tables = '、'.join(f"{t['doc_id']} {t['section']} p{t['pages'][0]}–{t['pages'][1]}" for t in y['tables'])
        md.append(f"|{i}|{y['status']}|{','.join(y['classes'])}|{kind}|{tables}|{', '.join(dict.fromkeys(y['cites']))}|")
    md += ['','## 重評包','',f"`judge_pack_v4.jsonl` {p['count']} 則，欄位與先前的盲評包相同，回覆取自合併設定，轉人工以服務實際送出的為準；抽樣與順序種子 {p['seed']}。"
           '分組只寫在 `judge_key_v4.json`，不給評審。已評版本＝h1b 盲評包，h1c 盲評包有同一題時以 h1c 為準。',
           f"gold 在登記冊的轉人工 {x['gold_handoffs']} 則（存檔）、{p['gold_handoffs']} 則（合併）；handoff_ok 線 {p['handoff_ok_line']} 則。"]
    md += ['','## 測試','']
    if not r['tests']:
        return '\n'.join(md+['這次沒有附測試紀錄（`--pytest`）。'])+'\n'
    t = r['tests'][0]
    md += ['`DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages /data/Dexmart/rag/.venv/bin/python -m pytest --ignore=deploy --ignore=archive -q --tb=no --continue-on-collection-errors`',
           '',*(f"- 第 {n} 輪（{x['before']['summary']} → {x['after']['summary']}）：新增失敗 {'、'.join(x['added']) or '無'}；消失的失敗 {'、'.join(x['gone']) or '無'}。" for n,x in enumerate(r['tests'],1))]
    for k,label in [('before','改動前'),('after','改動後')]:
        md += ['',f'### {label}','',t[k]['summary'],'','```',*t[k]['failures'],'```']
    return '\n'.join(md)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    parser.add_argument('--pytest',type=Path,nargs='+',default=[])
    args = parser.parse_args()
    tests = [test_record(*p) for p in zip(args.pytest[::2],args.pytest[1::2],strict=True)]
    stored = ledger(matrix)
    off_rows,all_off = rerun('0','0')
    _,as_stored = rerun('1','0')
    rows,_ = rerun('1','1')
    changed = reply_changes(rows)
    os.environ['DEXRAG_EVQUOTE'] = '1'
    combined = ledger(rows)
    result = dict(stored=stored,combined=combined,k1_changed=changed,registry=statistics(),
                  v1_sha256=hashlib.sha256(build_hr.dumps(build_hr.build(1)).encode()).hexdigest(),
                  pack=judge_pack(combined,args.out),changes=changes(),tests=tests,
                  switches_off=dict(as_stored=as_stored,all_off=all_off,all_off_differs=reply_changes(off_rows)))
    for x in (*stored['rows'].values(),*combined['rows'].values()):
        del x['text'],x['served']  # the stored matrix holds the replies
    result['off_line'] = verdict(dict(stored=stored,combined=combined))
    (args.out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    old = args.out/'result.md'  # the pipeline check was written by hand and stays
    kept = re.search(r'^## v4 管線驗證$.*',old.read_text(),re.M|re.S) if old.exists() else None
    old.write_text(report(result)+('\n'+kept[0] if kept else ''))
    for name in ('stored','combined'):
        print(name,json.dumps({k:[m['value'],m['within']] for k,m in result[name]['metrics'].items()},ensure_ascii=False))
        print(' ',result[name]['f6a'],result[name]['violations'])
    print('gold hand-offs',stored['gold_handoffs'],combined['gold_handoffs'])
    print(result['off_line'],changed==K1,result['pack'],result['registry'],result['switches_off'])
    print([(t['added'],t['gone']) for t in tests])


if __name__=='__main__':
    main()
