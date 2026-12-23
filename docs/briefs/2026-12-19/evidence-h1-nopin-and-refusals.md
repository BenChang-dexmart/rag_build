# H1 拿掉 pin 的試算，與 E 之後的誤拒原因（claude_2，2026-12-19，CPU，開發題）

來源：H1 工作樹 `/data/tmp/dx/h1`（未 commit，起點 34e5e6b）、`gpu_job/e1/e1/replay/matrix.jsonl`、`gpu_job/reader1/a2/replay/matrix.jsonl`、`docs/briefs/2026-12-17/e1/e1_labels.json`。沒有讀封存題。全部是存檔重放，不是真主機結果。

## 1. 登記冊去掉類別後重算

|去掉|F1 轉人工|F4 原可用被轉|F6 召回（≥95 %）|F7 誤轉（≤6）|F8 通過上限（≥589／619）|未轉而直接通過|登記表|
|---|---|---|---|---|---|---|---|
|無（原 H1）|132|110|116／122＝95.1 %|10|572|464|308|
|pin|59|45|49／55＝89.1 %|4|589|537|125|
|pin、dip|44|32|38／43＝88.4 %|1|591|551|35|
|pin、pdo|38|30|29／35＝82.9 %|5|588|556|100|

- 四種都沒有涵蓋剩下的 3 題確認事實錯誤（do-007、ds3-018、dsc-009）。
- 去掉 pin 時漏轉 6 題與原本相同：dn-017、dn-018、dn-020、dn-021、ds2-012、ds3-014（分母由 122 變 55）。誤轉：dd-004、mvp3-052、mvp3-081、mvp3-144。
- 去掉 dip 會違反 F3 必含清單（dev-ss s015／s016）。F8 是頁級估計，未經人工核對。
- 去掉 pin 後 F3、F9、F10 沒有重量。

## 2. 引文含「=」且核對原因是 quote not in passage 的刪句

E2 在段落裡逐列加上「欄名=值」（`mvp4.evidence_text()`）；`mvp4.check()` 比對的是沒有這些行的原始段落。

a2: 0 句，0 題
e1: 22 句，7 題
- dc-004｜e1 abstain（abstain／abstain）｜a2 answer｜ID1 (SW2-1)=Off；ID2 (SW2-2)=On；Node ID (M1)=3；Node ID (M2)=4 ‖ ID1 (SW2-1)=Off；ID2 (SW2-2)=On；Node ID (M1)=3；Node ID (M2)=4
- dn-024｜e1 answer（partial／partial）｜a2 answer｜Item (1)=Operating Environment；Item (2)=Ambient Humidity；Value=< 85 % RH (non-condensing) ‖ 項目 (1)=工作環境；項目 (2)=環境濕度；規格=< 85 % RH (不結霜) ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond
- dsc-004｜e1 answer（partial／partial）｜a2 answer｜Item (1)=Operating Environment；Item (2)=Ambient Humidity；Value=< 85 % RH (non-condensing) ‖ 項目 (1)=工作環境；項目 (2)=環境濕度；規格=< 85 % RH (不結霜) ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond ‖ Item (1)=Operating Environment；Item (2)=Ambient humidity；Specifications=< 85% RH (non-cond
- dt-028｜e1 abstain（abstain／abstain）｜a2 answer｜OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec ‖ OMS2C-N030RE<br>OMS2E-N030RE=60 for 5 sec
- mvp3-231｜e1 abstain（abstain／abstain）｜a2 answer｜OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec ‖ OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec
- g3d-021｜e1 abstain（bad_abstain／bad_abstain）｜a2 abstain｜OMS2C-N015RE<br>OMS2E-N015RE=45 for 10 sec ‖ OMS2C-N030RE<br>OMS2E-N030RE=60 for 5 sec
- g4d-023｜e1 abstain（bad_abstain／bad_abstain）｜a2 abstain｜OMS2C-N030RE<br>OMS2E-N030RE=30A (with extra cooling) ‖ OMS2C-N030RE<br>OMS2E-N030RE=60 for 5 sec

其他刪除原因（數字不在引文、引文是標題）與模型自己回 insufficient 的誤拒題，可由同一份 matrix 重列。

## 3. 第 1 節的重算腳本

在 `/data/tmp/dx/h1` 執行，環境 DEXRAG_MVP=3 DEXRAG_EVCTX=1 DEXRAG_TWIN=0 DEXRAG_HR=1，參數為去掉的類別。

```python
import sys,os,json
sys.path.insert(0,'/data/tmp/dx/h1')
os.environ.setdefault('DEXRAG_MVP','3')
import hr
drop=set(filter(None,sys.argv[1].split(',')))
r=hr.load()
for t in r['tables']:
    t['rules']=[x for x in t['rules'] if x not in drop]
    if 'dip' in drop: t['station']=[]
r['tables']=[t for t in r['tables'] if t['rules'] or t['station']]
keep={(t['doc_id'],t['table']) for t in r['tables']}
for k in list(r['tabs']):
    if k not in keep: del r['tabs'][k]
import eval.h1.measure as m
rows={i:m.replay(i) for i in m.matrix}
hand={i for i,x in rows.items() if x['classes']}; truth={i for i,x in rows.items() if x['gold']}
ans={i for i,x in rows.items() if x['status']=='answer'}
for i in hand:
    x=rows[i]; x['bi']=not x['covered'] and any(m.equivalent(t,g) for t in x['tables'] for g in x['gold'])
good={i for i in hand if rows[i]['covered'] or rows[i]['bi']}
up=(m.passed-hand)|(m.graded&good)
print('drop',drop,'F1',len(hand),'F4',len(hand&m.ok),'F6',len(hand&truth&ans),len(truth&ans),'F7',sorted(hand-truth),'F8',len(up),'/',len(m.graded),'errors covered',sorted(hand&m.errors))
print(' lost',sorted((m.passed&hand)-good)); print(' wrong table',sorted((hand&truth)-good)); print(' missed',sorted((truth&ans)-hand))
print(' tables',len(r['tables']),'direct pass',len(m.passed-hand))

```
