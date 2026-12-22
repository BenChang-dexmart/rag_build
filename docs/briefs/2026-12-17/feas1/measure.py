"""Run from feas1 with DEXRAG_MVP=3 python -m eval.feas1.measure."""
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

import lookup_v3 as lu

BASE = Path('/data/tmp/dx/cand3')
ROOT = Path('/data/Dexmart/rag')
GPU = ROOT/'gpu_job'
OUT = Path(__file__).parent
GROUPS = 'rowq list table default sibling sibling2 cond overlap'.split()
LABELS = ['覆蓋','多值未決','無鍵','無紀錄']
MAP = {
    '預設':['預設','預設值','初始值','出廠值','Default','Default Function','預設功能','Description [Default]','說明 (預設功能)','說明 [預設功能]'],
    '範圍':['範圍','設定範圍','設定範圍[單位]','範圍[單位]','Range','Range [Unit]','Setting Range','Default range','預設最小值','預設最大值','最小值','最大值'],
    '單位':['單位','Unit','範圍[單位]','Range [Unit]','Scope [Unit]'],
    '建議':['建議值','建議設定','Recommended'],
    '設定':['設定值','Setting Value']}
PAT = {'範圍':'範圍|range|最[小大]|minimum|maximum','預設':'預設|初始值|出廠|default|out of the box',
       '單位':r'單位|\bunits?\b','建議':'建議值|建議設定|recommended value','設定':'設定值|setting value'}

def role(h):
    return next((k for k,v in MAP.items() if h in v),None)

def want(q):
    return next((k for k,p in PAT.items() if re.search(p,q,re.I)),None)

def absent(q,rs):
    k=want(q)
    return bool(k and not any(h in MAP[k] for r in rs for h in r['h']))

def keep(route,series):
    return not route or not series or bool(set(route).intersection(series))

def read(f):
    return [json.loads(s) for s in f.read_text().splitlines() if s.strip()]

def flat(t):
    return re.sub(r'(?:<br>|[|\s])+',' ',t).strip()

def rows(lines):
    path={}
    h=None
    page=0
    caption=''
    for i,line in enumerate(lines):
        if m:=re.match(r'<!-- page (\d+)',line):
            page=int(m[1])
            continue
        if line.startswith('#'):
            level=len(line)-len(line.lstrip('#'))
            path={j:t for j,t in path.items() if j<level}
            path[level]=line.lstrip('# ').strip()
            caption=''
        if not line.startswith('|'):
            h=None
            if line.strip() and not line.startswith(('#','<!--')):
                caption=line.strip()
            continue
        if i+1<len(lines) and lu.SEP.match(lines[i+1]):
            h=lu.cells(line)
            prev=['']*len(h)
            title=' / '.join([*path.values(),caption]).strip(' /')
            continue
        if not h or lu.SEP.match(line):
            continue
        v=lu.cells(line)
        if not any(v):
            continue
        # Empty leading cells represent merged row labels. Never propagate missing answers.
        raw=v.copy()
        for j in range(min(len(prev),len(v))):
            if v[j]:
                break
            v[j]=prev[j]
        prev=v
        keys={k for j,c in enumerate(v) if j==0 or (j<len(h) and
              any(w in h[j] for w in lu.KEY_HEAD) and lu.bare(c)) for k in lu.keys(c)}
        for header in h:
            keys.update(lu.keys(header))
        yield dict(h=h,v=v,raw=flat(' '.join(raw)),line=line,title=title,page=page,keys=keys)

def record(r):
    return f"[{r['doc']} p{r['page']}｜{r['title']}｜{','.join(r['series'])}] "+'；'.join(
        f'{h}={v}' for h,v in zip(r['h'],r['v']))

def catalog():
    chunks=read(BASE/'index_mvp3/chunks.jsonl')
    assert len(chunks)==1842
    reg=json.loads((BASE/'corpus_v3/product_registry.json').read_text())['products']
    chapters=reg['canopen']['product_chapters']
    src=defaultdict(list)
    for f in (BASE/'corpus_v3/src').glob('*.md'):
        for r in rows(f.read_text().splitlines()):
            src[f.stem,tuple(r['h']),r['raw']].append(r)
    byid=defaultdict(list)
    bykey=defaultdict(list)
    for c in chunks:
        doc=c['doc_id']
        fam=c['product_id']
        top=(c['section_path'] or [''])[0]
        series=[] if fam in ('canopen','cia402','omx') else [fam]
        if fam=='canopen':
            series=sorted({f for n,fs in chapters.items() if re.search(
                rf'(?<![a-zA-Z0-9]){re.escape(n)}(?![a-zA-Z0-9])',top) for f in fs})
        cid=c['chunk_id']
        byid[cid]
        lo,hi=c['pages']
        for r in rows(c['text'].splitlines()):
            matches=[s for s in src[doc,tuple(r['h']),r['raw']] if lo<=s['page']<=hi]
            if len(matches)==1:
                r=matches[0].copy()
            else:
                r['page']=lo if lo==hi else f'{lo}-{hi}'
            r.update(doc=doc,series=series,cid=cid,pages=(lo,hi),
                     title=' / '.join(dict.fromkeys(c['section_path']+[r['title']])).strip(' /'))
            byid[cid].append(r)
            for k in r['keys']:
                bykey[k].append(r)
    for x in read(BASE/'index/lookup_v3.jsonl'):
        byid[x['id']]
        if x['kind']!='table':
            continue
        related=[r for k in x['key'] for r in bykey[k] if r['doc']==x['doc_id']
                 and r['pages'][0]<=x['page']<=r['pages'][1] and r['h']==x['header']]
        series=sorted({s for r in related for s in r['series']})
        if not series and x['product'] not in ('canopen','cia402','omx'):
            series=[x['product']]
        line='| '+' | '.join(x['row'])+' |'
        byid[x['id']].append(dict(doc=x['doc_id'],cid=x['id'],series=series,h=x['header'],
            v=x['row'],raw=flat(line),line=line,title=x['section'],page=x['page'],
            pages=(x['page'],x['page']),keys=set(x['key'])))
    return byid,bykey,chunks

def goldmatch(g,r):
    if r['doc']!=g['doc_id']:
        return False
    p=g.get('page')
    if p and isinstance(p,int) and (not r['pages'][0]<=p<=r['pages'][1] or
            isinstance(r['page'],int) and p!=r['page']):
        return False
    if g.get('regex'):
        return bool(re.search(g['regex'],r['line']))
    quote=flat(g.get('quote',''))
    return bool(quote and (quote in r['raw'] or quote in flat(' '.join(r['v']))))

def compatible(q,r):
    for key,value in re.findall(r'(\d{2}-\d{2})[^=。\n/]{0,40}=\s*(\d+)\b',r['title']):
        match=re.search(re.escape(key)+r'\s*(?:=|設為?|為)\s*(\d+)\b',q)
        if match and value!=match[1]:
            return False
    for sub in re.findall(r'(?:sub[- ]?index|子索引)\s*[:=]?\s*([0-9A-F]+h)',q,re.I):
        for h,v in zip(r['h'],r['v']):
            if re.fullmatch('sub[- ]?index|子索引',h,re.I) and re.fullmatch('[0-9A-F]+h',v,re.I) and sub.lower()!=v.lower():
                return False
    for rev in re.findall(r'([A-Z])\s*版',q):
        if re.search(r'[A-Z]\s*版',r['title']) and not re.search(rev+r'\s*版',r['title']):
            return False
    for key,val in re.findall(r'(\d\d-\d\d)\s*(?:=|設為?|為)\s*(\d+)\b',q):
        for h,v in zip(r['h'],r['v']):
            if key in h and v.isdigit() and v!=val:
                return False
    return True

def contains(t,a):
    return bool(a and re.search(r'(?<![a-zA-Z0-9.])'+re.escape(flat(str(a)))+r'(?![a-zA-Z0-9.])',flat(t)))

def evaluate(x,pool,route,v2=False,oracle=False):
    q=x['question']
    gold=x.get('gold') or []
    a=x.get('answer_value')
    t=x.get('trap_value') or x.get('distractor_value')
    k=want(q)
    initial=[{j for j,g in enumerate(gold) if goldmatch(g,r)} for r in pool]
    before=set().union(*initial)
    selected=[(r,m) for r,m in zip(pool,initial) if keep(route,r['series'])]
    after=set().union(*(m for r,m in selected))
    selected=[(r,m) for r,m in selected if not v2 or compatible(q,r)]
    no_key=v2 and not lu.keys(q)
    missing=not no_key and absent(q,[r for r,m in selected])
    goldkeys=set().union(*(r['keys'] for r,m in selected if m))
    if oracle:
        no_key=bool(after and not goldkeys)
        selected=[(r,m) for r,m in selected if goldkeys & r['keys']]
    targets=[]
    for r,m in selected:
        if k:
            targets.extend((v,m,r) for h,v in zip(r['h'],r['v']) if h in MAP[k])
        elif x.get('column'):
            targets.extend((v,m,r) for h,v in zip(r['h'],r['v']) if h==x['column'])
        else:
            targets.append((None,m,r))
    found=set().union(*(m for v,m,r in targets))
    def hit(v,m,r):
        if not a:
            return bool(m)
        return contains(v,a) if v is not None else any(contains(z,a) for z in r['v'])
    trap=any(contains(v,t) if v is not None else any(contains(z,t) for z in r['v'])
             for v,m,r in targets)
    if not k and not x.get('column') and t:
        trap |= any(contains(r['raw'],t) for v,m,r in targets)
    complete=bool(found) and (bool(a) or len(found)==len(gold))
    ok=complete and not trap and all(hit(*item) for item in targets)
    label=('無鍵' if no_key else '無紀錄' if not found else '覆蓋' if ok else '多值未決')
    return dict(label=label,records=len(selected),targets=len(targets),gold=len(gold),
                before=sorted(before),lost=sorted(before-after),found=sorted(found),
                absent=missing,false_absent=bool(a and missing),trap=trap,
                counterexample=next((r['cid'] for v,m,r in targets if not hit(v,m,r)),None))

def judges():
    folder=GPU/'run3/judge'
    scores={}
    refs={}
    for stem,b in [('judge','new_sets'),('rest_1','rest_1'),('rest_2','rest_2')]:
        blind={r['id']:r for r in read(folder/(b+'_blind.jsonl'))}
        refs.update(blind)
        for side in 'AB':
            for r in read(folder/f'{stem}_{side}.jsonl'):
                for xy in 'XY':
                    name=r['id'],blind[r['id']]['reply_'+xy]
                    scores.setdefault(name,set())
                    if r[xy]['verdict']=='correct' and not r[xy]['fact_error']:
                        scores[name].add(side)
    return {k for k,v in scores.items() if len(v)==2},refs

def main():
    assert os.getenv('DEXRAG_MVP')=='3'
    from retrieve import Analyzer,DEFAULT
    analyzer=Analyzer(DEFAULT)
    byid,bykey,chunks=catalog()
    matrix={r['id']:r for f in (GPU/'run2/out').glob('*/matrix.jsonl') for r in read(f)}
    good,refs=judges()
    data={}
    questions={x['id']:x for g in GROUPS+['unstated','proto','scope']
               for x in read(next((BASE/'eval').glob('*/dev_'+g+'.jsonl')))}
    bydoc=defaultdict(list)
    for cid,rs in byid.items():
        if not cid.startswith('L'):
            for r in rs:
                bydoc[r['doc']].append(r)
    for i,run in matrix.items():
        g=run['set'].removeprefix('dev_')
        if i in questions:
            x=questions[i]
        elif i in refs:
            x=dict(refs[i].get('reference') or {},question=refs[i]['question'])
        else:
            continue
        ids=((run.get('fact') or {}).get('trace') or {}).get('chunk_ids',[])
        q=x['question']
        keys=lu.keys(q)
        route=sorted(set(analyzer.route(q))-{'canopen','cia402','omx'})
        pool=[r for cid in ids for r in byid.get(cid,[])]
        branch=[r for key in keys for r in bykey[key]]
        global_gold=[(j,r) for j,gold in enumerate(x.get('gold') or [])
                     for r in bydoc[gold['doc_id']] if goldmatch(gold,r)]
        all_lost=sorted({j for j,r in global_gold}-{j for j,r in global_gold if keep(route,r['series'])})
        data[i]=dict(global_lost=all_lost,global_found=len({j for j,r in global_gold}),group=g,route=route,keys=keys,ids=ids,unknown=[c for c in ids if c not in byid],
            claim_loss=sorted({r['cid'] for r in pool if not keep(route,r['series']) and
                any(c.get('doc_id')==r['doc'] and flat(c.get('quote') or '') and
                    flat(c['quote']) in r['raw'] for c in run['reply'].get('claims',[]))}),
            correct=(i,run['reply']['reply']) in good and run['reply']['status']=='answer',
            role=want(q),value=bool(x.get('answer_value')),
            oracle=evaluate(x,pool,route,oracle=True),V1=evaluate(x,pool,route),V2=evaluate(x,branch,route,True))
    core={i:d for i,d in data.items() if d['group'] in GROUPS}
    assert len(core)==276 and len(matrix)==729
    assert not any(d['unknown'] for d in data.values())
    assert all(matrix[i]['reply']['reply'] in (b['reply_X'],b['reply_Y']) for i,b in refs.items())
    report(data,core,chunks,byid,len(matrix),len(refs))


def report(data,core,chunks,byid,total,judged):
    import csv
    index={(c['doc_id'],c['section_index'],int(c['chunk_id'].split(':c')[-1])):c['chunk_id'] for c in chunks}
    with (OUT/'audit.tsv').open() as f:
        audits=list(csv.DictReader(f,delimiter='\t'))
    for a in audits:
        a['chunks']=[]
        for ref in a['refs'].split():
            doc,section,seq=ref.split('/')
            for n in seq.split(','):
                a['chunks'].append(index[doc,int(section),int(n)])
        a['gate']=bool(int(a['gate']))
        if a['basis'] in ('bind','out','unknown'):
            a['design']=a['basis']=='bind'
            if a['design']:
                assert all(byid[c] for c in a['chunks'])
        else:
            for v in ('V1','V2'):
                b=data[a['id']][v]
                cleared=(a['basis']=='negative' and b['absent'] and b['records']>0 or
                         a['basis']=='positive' and b['label']=='覆蓋' and not b['trap'])
                a[v]='清除' if cleared else ('無鍵' if b['label']=='無鍵' else '未清')
    assert len(audits)==25 and sum(r['gate'] for r in audits)==7
    lines=['# cand3 表格列紀錄離線量測','','4fd4f2f，CPU，未經人工核對。未生成新回覆。','']
    def ids(seq):
        return '、'.join(sorted(seq)) or '無'
    def table(head,rows):
        lines.extend(['','|'+'|'.join(head)+'|','|'+'---|'*len(head)])
        lines.extend('|'+'|'.join(str(v).replace('|','／') for v in row)+'|' for row in rows)
        lines.append('')
    def counts(v,items):
        c=Counter(x[v]['label'] for x in items)
        return {k:c[k] for k in LABELS}
    result=dict(n=len(core),headers=MAP,patterns=PAT,audit=audits)
    for v in ('V1','V2'):
        groups={g:counts(v,[x for x in core.values() if x['group']==g]) for g in GROUPS}
        allcounts=counts(v,core.values())
        losses=[i for i,x in core.items() if x[v]['lost']]
        errors=[i for i,x in core.items() if x[v]['false_absent']]
        matched=sum(bool(x[v]['before']) for x in core.values())
        covered=[i for i,x in core.items() if x[v]['label']=='覆蓋']
        cleared=[a['id'] for a in audits if a.get(v)=='清除']
        values=sum(core[i]['value'] for i in covered)
        result[v]=dict(counts=allcounts,groups=groups,series_loss=losses,false_absent=errors,
                       matched=matched,covered=covered,value_hits=values,cleared=cleared)
        lines.append('## '+v+(' 存檔候選全體' if v=='V1' else ' 確定性查表'))
        table(['題組',*LABELS],[[g,*c.values()] for g,c in [*groups.items(),('總計',allcounts)]])
        lines.extend([f"覆蓋 {len(covered)}（值命中 {values}，整列代理 {len(covered)-values}）。{ids(covered)}",
                      f"篩前能定位 gold 的 {matched} 題，系列誤刪 {len(losses)} 題（{ids(losses)}）。",
                      f"有 answer_value 卻判未載明 {len(errors)} 題（{ids(errors)}）。",
                      f"16 題清除 {len(cleared)}，剩 {16-len(cleared)}（清除 {ids(cleared)}）。",''])
    result['oracle']=counts('oracle',core.values())
    result['global_matches']=sum(bool(x['global_found']) for x in core.values())
    result['global_loss']=[i for i,x in core.items() if x['global_lost']]
    lines.extend([f"另掃全庫，{result['global_matches']} 題有 gold 列，系列誤刪 {len(result['global_loss'])} 題（{ids(result['global_loss'])}）。",
        '按 diag_b 設計 C 另算同鍵競爭上限。評分時給 V1 已命中的 gold 列鍵，只比同鍵列。角色拒答仍看原候選，此上限不計入 V1 實測。'])
    table(LABELS,[result['oracle'].values()])
    lines.extend(['## 複核及錯題帳',
        '依 diag_a 的引用重查現行段。成立指機制與位置仍相符，未知保留原分層。負題只在有候選且正確拒答時清除，正題要保留答案且排除錯值，釐清題須能釐清。無紀錄或只移走錯值不算。'])
    table(['題號','類','複核','現行引用／補查','條件位置與修正','V1','V2'],
          [[a['id'],a['class'],a['status'],'、'.join(a['chunks']),a['location'],a['V1'],a['V2']] for a in audits if 'V1' in a])
    lines.append('封存只看 diag_a 與 verdict 指出的段。涵蓋指原文資訊能綁回列，未證實抽得到鍵、排掉競爭列或已答對。')
    table(['題號','類','複核','現行引用','條件位置與限制','設計'],
          [[a['id'],a['class'],a['status'],'、'.join(a['chunks']),a['location'],'涵蓋' if a['design'] else '不涵蓋'] for a in audits if 'design' in a])
    gate=[a for a in audits if a['gate']]
    left=[a['id'] for a in gate if not a['design']]
    result['gate']=dict(n=400,confirmed=[a['id'] for a in gate],remaining=left,rate=len(left)/400)
    lines.extend(['## 估計及判斷',
        f"依 2026-12-17-gate4-verdict，G3 重跑加 G4 確認 7/400。理想消除 {7-len(left)} 題後剩 {ids(left)}，即 {len(left)}/400 = {len(left)/400:.2%}。未達 ≤0.5% 所需的最多 2 題。若另解決 079 才剛好 2/400，現有引用不足以給它抵扣。未計新增錯答。舊守門與單評 G4 題不入分母。",
        'V2 無法由封存引用證實題面含鍵。上述為合併設計的樂觀估計，未作封存實測。','## 回答率代價'])
    result['replay']=dict(total=total,blind=judged)
    for label,subset in [('八組',core),('全 run2',data)]:
        correct={i:x for i,x in subset.items() if x['correct']}
        refused=[i for i,x in correct.items() if x['V1']['absent']]
        lost=[i for i,x in correct.items() if x['V1']['lost']]
        n=len(set(refused+lost))
        located=sum(bool(x['V1']['before']) for x in correct.values())
        result['replay'][label]=dict(correct=len(correct),located=located,refused=refused,lost=lost,union=n)
        lines.extend([f"{label}原答對 {len(correct)}，其中可定位 gold 列 {located}。改未載明 {len(refused)}，系列丟列 {len(lost)}（{ids(lost)}），聯集 {n}/{len(correct)} = {n/len(correct):.2%}。",ids(refused),''])
    lines.extend([f"run2 共 {total} 題，{judged} 題以原回覆逐字對上 run3 盲評 X/Y，僅計 answer 且 A、B 均 correct 且無事實錯誤。其餘不推定正確。缺 gold 題另檢查原引用列，系列刪除命中 {sum(bool(d['claim_loss']) for d in data.values() if d['correct'])} 題。未載明按原樣觸發，包含題中僅提及 default、range 及答案在說明文字的情形。代價是已評正答子集的比例。",
        '## 角色表（表頭逐字，問句忽略英文大小寫）'])
    table(['角色','問句規則（／表示或）','原文表頭'],[[k,p.replace('|','／'),'、'.join(MAP[k])] for k,p in PAT.items()])
    lines.append((OUT/'method.md').read_text())
    result['details']=data
    (OUT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    (OUT/'result.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
