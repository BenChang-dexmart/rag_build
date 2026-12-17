import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import mvp4
import infer_scope
import series_check
import scope

OUT = Path(__file__).parent
ROOT = Path('/data/Dexmart/rag')
DATA = Path('/data/tmp/dx/cand3')
labels = json.loads((ROOT/'docs/briefs/2026-12-17/fix1/a2_labels.json').read_text())


def read(path):
    with open(path) as f:
        yield from map(json.loads, f)


refs = {r['id']: r for path in [*sorted(Path('eval').glob('*/dev_*.jsonl')), Path('eval/mvp3_dev.jsonl')]
        if path.name != 'dev_input.jsonl' for r in read(path) if r.get('id') in labels}
matrix = {r['id']: r for r in read(ROOT/'gpu_job/reader1/a2/replay/matrix.jsonl')}
chunks = {c['chunk_id']: c for c in read(DATA/'index_mvp3/chunks.jsonl')}
lookup = {r['id']: r for r in read(DATA/'index/lookup_v3.jsonl') if r['kind'] == 'table'}


def lookup_context():
    return patch.object(mvp4, 'lookup_recs', return_value=lookup)


def passages(i, widen=True):
    ids = matrix[i]["fact"]["trace"]["chunk_ids"]
    hits = [k for k in ids if k in chunks]
    with patch.multiple(mvp4, TWIN=False, SIBLING=True):
        mapping = dict(zip(hits, mvp4.widen(hits, chunks))) if widen else {}
    ps = [mvp4.passage(mapping.get(k,k), chunks) for k in ids]
    q = refs[i]["question"]
    if widen and not scope.named(q, matrix[i]["fact"]["trace"]["route"]):
        return series_check.mark_same(ps, series_check.verdict(q))
    return ps


def prompt(i):
    fn = infer_scope.s1_messages if "s1" in matrix[i]["fact"]["trace"] else mvp4.messages
    return fn(refs[i]['question'], passages(i))


def digest(i):
    if 'llm_raw' in matrix[i]['fact']['trace']:
        return hashlib.sha256(json.dumps(prompt(i), ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def targets():
    out = {}
    for i in ['dn-031', 'dd-026', 'dd-027']:
        claim = json.loads(matrix[i]['reply']['trace']['llm_raw'])['claims'][0]
        j = claim['passage']
        c = passages(i)[j-1]
        block = mvp4.block(j, c)
        if i == 'dn-031':
            out[i] = 'Basic Joint Control' in block.splitlines()[0] and 'Basic Joint Control' not in c['section_title']
        else:
            out[i] = any(claim['quote'] in s for s in re.findall('【圖片開始】(.*?)【圖片結束】', block, re.S))
    tables = [mvp4.block(1,c) for c in chunks.values() if 'DEV ReV D+' in c['text']]
    out['p57p54'] = len(tables) == 2 and all(
        f'| DEV ReV D+ | {a} | {b} | {x} | {y} |\nID2 (SW2-2)={a}；ID1 (SW2-1)={b}；Node ID={x}；Node ID (M2)={y}' in t
        for t in tables for a,b,x,y in [('Off','Off',1,2),('Off','On',3,4),('On','Off',5,6),('On','On',7,8)])
    reserved = [c for c in chunks.values() if 'Reserved for BVP.' in c['text']]
    out['reserved96'] = sum('Reserved for BVP.' in l for c in reserved for l in c['text'].splitlines()) == 96 and all('以該列文字為準' in mvp4.block(1,c).splitlines()[0] for c in reserved)
    return out


def inventory():
    defects = {key: [] for key in ('E1','E2','E3','E4','E5')}
    tables = {}
    for key, c in chunks.items():
        lines = c['text'].split('\n')
        shown = mvp4.block(1, c)
        if len(c['section_path']) > 1:
            defects['E1'].append(key)
            *parents, title = c['section_path']
            assert ' > '.join([x for x in parents if not re.match(r'^\[\d+\]', x)] + [title]) in shown.splitlines()[0]
        if '[圖]' in c['text']:
            defects['E3'].append(key)
            assert shown.count('【圖片開始】') == shown.count('【圖片結束】') > 0
        for j, line in enumerate(lines):
            if mvp4.SERIES_NOTE.search(line):
                defects['E4'].append((key,j+1))
                assert '以該列文字為準' in shown.splitlines()[0]
            if re.match(r'^\[\d+\] ', line):
                defects['E5'].append((key,j+1))
                assert not re.search(r'(?m)^\[\d+\] ',shown.split('\n',1)[1])
        for start, flags, rows, bindings in mvp4.evidence_tables(lines):
            name = f'{key}@{start+1}'
            defects['E2'].append(key)
            tables[name] = dict(doc=c['doc_id'], pages=c['pages'], flags=flags,
                                header=lines[start], rows={j+1:dict(raw=lines[j],
                                source=bindings[j][0]+1 if j in bindings else None,
                                pairs=bindings[j][1] if j in bindings else '') for j in rows})
    counts = {k:dict(chunks=len({x if isinstance(x,str) else x[0] for x in v}),
                     rows=len(v)) for k,v in defects.items()}
    counts['E1']['changed'] = sum(any(x not in chunks[k]['section_title'] for x in chunks[k]['section_path'][:-1])
                                  for k in defects['E1'])
    counts['E3']['rows'] = sum(l.startswith('[圖]') for c in chunks.values() for l in c['text'].splitlines())
    counts['E2'].update(tables=len(tables), rows=sum(len(t['rows']) for t in tables.values()))
    for flag in ('blank','duplicate','embedded','empty'):
        selected = [t for t in tables.values() if flag in t['flags'] or
                    (flag=='empty' and not t['header'].replace('|','').strip())]
        counts['E2'][flag] = dict(tables=len(selected),rows=sum(len(t['rows']) for t in selected))
    counts['E4']['reserved'] = sum('Reserved for BVP.' in chunks[k]['text'].split('\n')[j-1]
                                   for k,j in defects['E4'])
    counts['E4']['tables'] = len({(k,sum(bool(re.fullmatch(r"\|[| :-]+",l)) for l in chunks[k]["text"].split("\n")[:j]))
                                  for k,j in defects['E4']})
    return counts, defects, tables


def switch_cases():
    for doc, section in [('canopen-en', 's049'), ('canopen-zh', 's051')]:
        key = next(k for k in chunks if k.startswith(doc + ':') and f':{section}:c000' in k)
        quote = '| DEV ReV D+ | Off | On | 3 | 4 |'
        yield key, dict(passage=1, text='DEV ReV D+ 的 ID1 (SW2-1) 為 On 時，Node ID 為 1', quote=quote)
        yield key, dict(passage=1, text='DEV ReV D+ 的 M2 的 Node ID 為 2', quote=quote)
        yield key, dict(passage=1, text='DEV D 版 SW2-1 為 ON、SW2-2 為 OFF 時，Node ID 為 5、M2 為 6',
                        quote='| DEV ReV D+ | On | Off | 5 | 6 |')


def replay():
    outcomes = []
    kept_rows = Counter()
    differences = {}
    total = 0
    for i, item in matrix.items():
        trace = item['reply'].get('trace',{})
        raw = json.loads(trace.get('llm_raw') or '{}')
        if raw.get('status') != 'answer':
            continue
        q = refs[i]['question']
        ps = [mvp4.passage(k,chunks) for k in trace['chunk_ids']]
        kept, dropped = [], []
        for claim in raw['claims']:
            original = claim.copy()
            result = mvp4.check(claim,ps,q,route='fact')
            outcomes.append((i, original, result))
            if isinstance(result,str):
                dropped.append(dict(claim,reason=result))
            else:
                kept.append(dict(claim,cite=list(result)))
        kept, old = mvp4.filter_revisions(kept,mvp4.lang(q))
        kept_rows.update((i,a['passage'],a['text']) for a in kept)
        total += len(kept)+len(old)+len(dropped)

        def sig(rows):
            return Counter((a['text'],a['passage'],a['reason']) for a in rows)

        delta = sig(dropped+old)
        stored = sig(trace.get('dropped',[]))
        if delta != stored:
            differences[i] = dict(extra=list((delta-stored).elements()),missing=list((stored-delta).elements()))
    for key, claim in switch_cases():
        result = mvp4.check(claim.copy(), [chunks[key]], 'Node ID', route='fact')
        outcomes.append((key, claim, result))
    return total, differences, kept_rows, outcomes


def baseline():
    updated = {}
    for i, r in labels.items():
        v = r.copy()
        ref = refs[i]
        for side in ('vA','vB'):
            if r[side] == 'abstain':
                absent = ref.get('expected_gate') == 'ABSTAIN' or re.match(
                    '手冊(?:未列|沒有寫|未載明)',ref.get('expected',''))
                v[side] = 'correct_abstain' if absent else 'bad_abstain'
                v['basis'] = [ref.get('expected_gate'),ref.get('expected',ref.get('answer_key'))]
        if v['vA'] == v['vB'] == 'correct_abstain':
            v['ok'] = True
        updated[i] = v
    dump('a2_labels_v2.json',updated)
    return dict(ok=sum(r['ok'] is True for r in updated.values()),
                fe=sum(r['fe2'] is True for r in updated.values()),
                graded=sum(r['ok'] is not None for r in updated.values()),
                corrected=[i for i,r in updated.items() if r['ok'] != labels[i]['ok']])


def dump(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')


def audit(tables):
    import random
    import subprocess
    import lookup_v3
    from itertools import groupby

    docs = json.loads(Path('corpus_v3/docs.json').read_text())['docs']
    embedded = [n for n,t in tables.items() if 'embedded' in t['flags']]
    sample = random.Random(42).sample([n for n in tables if n not in embedded],20)
    extra = [n for n,t in tables.items() if t['doc']=='canopen-en' and ':s043:' in n and 50 in t['pages']]
    assert extra
    checks = {}
    for n in embedded+sample+extra:
        t = tables[n]
        pdf = ROOT/'驅動器手冊2/驅動器手冊'/Path(docs[t['doc']]['source_pdf']).name
        a,b = t['pages']
        page = subprocess.check_output(['pdftotext','-layout','-f',str(a),'-l',str(b),pdf,'-']).decode()
        flat = re.sub(r'\s+','',page)
        required = []
        if n in embedded:
            for j,r in t['rows'].items():
                if r['source']:
                    head = lookup_v3.cells(t['rows'][r['source']]['raw'])
                    row = lookup_v3.cells(r['raw'])
                    first = 2 if lookup_v3.subheader(head) else 1
                    required.extend([''.join(head[first:]), re.sub(r'\[中英版[^]]*\]', '', ''.join(row[first:]))])
        else:
            names = lookup_v3.cells(t['header'])
            if any(r['pairs'] for r in t['rows'].values()):
                required = [''.join(x for x,_ in groupby(names))]
            else:
                required = [x for x in names if x and x != '---' and ' / ' not in x]
        errors = []
        for j,r in t['rows'].items():
            if not r['source']:
                continue
            h = lookup_v3.cells(t['header'] if n not in embedded else t['rows'][r['source']]['raw'])
            values = lookup_v3.cells(r['raw'])
            if n in embedded:
                h[:first] = ['']*first
            h = lookup_v3.numbered(h)
            expected = '；'.join(f'{x}={y}' for x,y in zip(h,values,strict=True) if x and y)
            if expected != r['pairs']:
                errors.append(j)
        checks[n] = dict(errors=errors,pdf=pdf.name,pages=t['pages'],bound=sum(bool(r['pairs']) for r in t['rows'].values()),
                         missing=[x for x in required if re.sub(r'\s+','',x) not in flat])
    return checks


def run():
    import math
    import statistics


    assert len(matrix) == len(refs) == 728
    with patch.dict(os.environ,DEXRAG_EVCTX='0'):
        mismatches = [i for i,r in matrix.items() if digest(i) != r['prompt_sha256']]
        total, old, off, off_checks = replay()
        before = {i:prompt(i) for i in matrix}
    with patch.dict(os.environ,DEXRAG_EVCTX='1'):
        counts, lists, tables = inventory()
        hits = targets()
        after = {i:prompt(i) for i in matrix}
        new_total, new, on, on_checks = replay()
        sizes = {i:len('\n\n'.join(mvp4.block(j,c) for j,c in enumerate(passages(i),1))) for i in matrix}
    reference = json.loads(Path('/data/tmp/dx/fix1/eval/fix1/result.json').read_text())['B']['differences']
    assert json.loads(json.dumps(old)) == reference and total == new_total == 1257
    parity = []
    for (key, claim, left), (other, same, right) in zip(off_checks, on_checks, strict=True):
        assert (key, claim) == (other, same)
        if left != right:
            assert re.search(r'(?m)^〔(\d+)〕 ', claim['quote'])
            parity.append(dict(id=key, claim=claim, off=left, on=right))
    changed = [i for i in matrix if old.get(i)!=new.get(i)]
    diff = {label: [dict(id=i, passage=p, text=t) for i,p,t in rows.elements()]
            for label,rows in [('added',on-off), ('removed',off-on)]}
    gold = [0,0]
    located = [0,0]
    lost = []
    for i,r in refs.items():
        ps = passages(i)
        for g in r.get('gold') or r.get('evidence') or []:
            quote = g.get('quote',g.get('text'))
            present = [quote in msgs[i][-1]['content'] for msgs in (before,after)]
            for j in range(2):
                gold[j] += present[j]
            for j,flag in enumerate(('0','1')):
                with patch.dict(os.environ,DEXRAG_EVCTX=flag):
                    located[j] += any(c['doc_id']==g['doc_id'] and c['pages'][0]<=g['page']<=c['pages'][-1]
                                      and quote in mvp4.block(k,c) for k,c in enumerate(ps,1))
            if present[0] != present[1]:
                lost.append([i,quote,present])
    def chars(msg):
        return sum(len(m['content']) for m in msg)
    increases = sorted(chars(after[i])-chars(before[i]) for i in matrix)
    checks = audit(tables)
    skipped = [n for n,t in tables.items() if not any(r['pairs'] for r in t['rows'].values())]
    result = dict(check_onoff_parity=parity, no_pairs_tables=skipped, defects=counts,targets=hits,
                  invariants=dict(prompt_sha_mismatch=len(mismatches),check_mismatch=len(changed),
                                  gold_locatable_delta=located[1]-located[0]),
                  length=dict(median=statistics.median(increases),p95=increases[math.ceil(.95*len(matrix))-1],
                              max=max(increases),over_budget=[(i,n) for i,n in sizes.items() if n>infer_scope.S1_MAX_CHARS]),
                  pdf_audit=dict(tables=len(checks),wrong_bindings=sum(len(v['errors']) + int(bool(v['missing']) and v['bound']>0) for v in checks.values()),
                                 seed=42,details=checks),
                  baseline_v2=baseline(),gold=located,prompt_gold=gold,gold_changes=lost,sha_errors=mismatches,
                  check_on_diff=diff,check_changes=changed,check_differences=old,inventory=lists,tables=tables,skipped=skipped)
    dump('result.json',result)
    report(result)
    for k in ('defects','targets','invariants','length','baseline_v2','gold','sha_errors'):
        print(k,result[k])
    print('audit',[(n,v['missing']) for n,v in checks.items() if v['bound'] and v['missing']])


def report(r):
    d, t, v = r['defects'], r['targets'], r['invariants']
    a, b, length = r['pdf_audit'], r['baseline_v2'], r['length']
    score = sum([t['dn-031'], t['dd-026'] and t['dd-027'], t['p57p54'], t['reserved96']])
    nulls = sum(row['prompt_sha256'] is None for row in matrix.values())
    lines = [
        '# E1–E5 CPU 可行性帳',
        '',
        f"目標 {score}/4。超出段落預算 {len(length['over_budget'])} 筆。未執行 GPU，不能由覆蓋推定錯誤率下降。",
        '',
        '## 1　全語料缺陷',
        '',
        f"依 {len(chunks)} 段逐段掃描，跨段重複照計。完整清單見 result.json 的 inventory 和 tables。",
        f"- E1 多層路徑 {d['E1']['chunks']} 段，原標題缺至少一層上位標題 {d['E1']['changed']} 段。逐段核對排除上層 [n] 後的路徑。",
        f"- E2 {d['E2']['chunks']} 段，{d['E2']['tables']} 表，{d['E2']['rows']} 列。"
        + '、'.join(f"{label} {d['E2'][key]['tables']} 表／{d['E2'][key]['rows']} 列"
                   for key,label in [('blank','空格'),('empty','全空'),('duplicate','重名'),('embedded','夾表頭')])
        + "。以 Markdown 分隔線辨識表，空表頭含直接從分隔線起始者，重複只計非空欄名。分類可重疊。",
        f"- E3 {d['E3']['chunks']} 段、{d['E3']['rows']} 處，從 [圖] 到空行、下一圖或段尾。",
        f"- E4 {d['E4']['chunks']} 段、{d['E4']['tables']} 表、{d['E4']['rows']} 列。其中 {d['E4']['reserved']} 列含完整 Reserved for BVP.。",
        f"- E5 {d['E5']['chunks']} 段、{d['E5']['rows']} 行。",
        '',
        '## 2　目標',
        str(t),
        '',
        '## 3　不變量',
        f"728 筆中 {nulls} 筆無模型呼叫，比對 null，其餘依 replay 的 widen、mark_same、S1 組裝。SHA 差 {v['prompt_sha_mismatch']}。",
        f"依 fix1 使用 reply 原始段號，1254/1257 相同。與 fix1 的完整差異逐句比較，新增差異 {v['check_mismatch']}。原差異見 check_differences。",
        f"開發題 gold 或 evidence 逐條在同文件、頁碼範圍的展示段精確定位，關／開 {r['gold']}，差 {v['gold_locatable_delta']}。全提示詞純字串另計 {r['prompt_gold']}。",
        '',
        f"check_onoff_parity 全部 1257 句及中英各 3 句反例，差異 {len(r['check_onoff_parity'])} 句。僅允許〔n〕還原。",
        *[f"- {row}" for row in r['check_onoff_parity']],
        f"check_on_diff 保留增加 {len(r['check_on_diff']['added'])}，減少 {len(r['check_on_diff']['removed'])}。",
        *[f"- {key} {row['id']} {row['text']}" for key,rows in r['check_on_diff'].items() for row in rows],
        '', '## 4　篇幅',
        f"728 筆皆重建，含未呼叫者的模擬輸入。系統與使用者訊息字數增加中位 {length['median']}，p95 {length['p95']}，最大 {length['max']}。段落含間隔，以 S1 的 {infer_scope.S1_MAX_CHARS} 字檢查，未調整檢索。",
        *[f'- {i}　{n}' for i,n in length['over_budget']],
        '',
        '## 5　PDF 抽核',
        f"新手冊 pdftotext -layout。夾表頭全查，其他以 seed 42 抽 20，另查 canopen-en s043 p50，共 {a['tables']} 表，綁錯 {a['wrong_bindings']}。夾表頭逐列檢查 PDF 欄序與值序，抽樣核對 PDF 表頭及逐列配對。連續同名欄對照 PDF 合併表頭。未附配對者不計綁錯。",
        *[f"- {n}　{v['pdf']} p{v['pages']}　附 {v['bound']} 列" for n,v in a['details'].items()],
        '',
        '## 6　盲評基準',
        f"可用 {b['ok']}/{b['graded']}，fe2 {b['fe']}。更正 {b['corrected']}。依 ABSTAIN 或答案鍵明寫手冊未列，兩票均正確拒答才加分。dt-008、dt-009 雖標 PASS，答案鍵明寫未列預設值。保留其他票與未評題。",
        '',
        '## 測試',
        '複審修改前 14 失敗，完成後 83 通過，160 子測試通過。venv 缺 pytest，使用 PYTHONPATH=/usr/lib/python3/dist-packages。非 deploy 與已知 15 個相差 6 個，前後各 9 個收集失敗，以下為兩次共同清單，無增減。',
        '- archive/Generation-1/test_sealed_guards.py',
        '- archive/eval/test_rag.py',
        '- eval/flow1/test_flow1.py',
        '- eval/run2/test_s5.py',
        '- eval/run3/test_assemble3.py',
        '- test_answer1.py',
        '- test_s1_gate.py',
        '- test_s1_same.py',
        '- test_truth_check.py',
        '',
        '## 不附配對（no_pairs_tables）',
        '序號列包含重複欄名前有其他欄位的情形，如 ID、RTR、DLC 後的 Data 欄。',
        *[f"- {name}" for name in r['no_pairs_tables']],
        '',
        '## Backlog',
        'lookup_v3 L00988–L01004 的 names 原為 Data (1)…(8)，開關關閉時已存在，本次未改。',
        '',
        '## E2 逐表列號對照',
        f"段內行號從 1 起算。表名 @ 後為表頭或分隔線行號。每列以 行號→表頭行號 表示，— 為不附，含子表頭本身。整表不附共 {len(r['skipped'])} 張，見 skipped。原文與配對逐列見 JSON。",
    ]
    for n, table in r['tables'].items():
        sources = '、'.join(f"{j}→{row['source'] or '—'}" for j,row in table['rows'].items())
        lines.append(f"- {n}　{','.join(table['flags'])}　{sources}")
    (OUT/'result.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    with lookup_context():
        run()
