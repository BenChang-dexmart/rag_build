"""Writes cell_sample100.md/.json from cell_sample100_rows.json (made by cell_sample100.py, seed 20261216) + manual visual verdicts."""
import json
D=json.load(open('cell_sample100_rows.json'));S=D['sample']
ERR={ # idx: (type, affected cells, note)
47:("wrong row (split row)",2,"PDF p3 product code row 6 (glyph circled-6 'Feature | E: Encoder'); corpus splits it into a stray '| | ○ | | |' row plus '| 6 | Feature |...' row"),
48:("wrong row (split row)",3,"05-10 Over voltage continues on p4; corpus keeps tail of Description as its own row with Def/Eff/Mode blank (8500, C, S/D/P live in p3 row) and repeats ID/regs not printed on p4"),
66:("shifted column (garbled diagram text)",2,"diagram label fragments fused into one row ('外部 20.0kΩ 14 80 mA max' = ext label + resistor + pin 14 + rating from different components)"),
67:("shifted column (garbled diagram text)",2,"'A1 A1 9' fuses A1 label, A1 pin and Y1+ pin 9 from the diagram"),
69:("merged-cell (not expanded)",1,"說明 of 寄存器位址(上位/下位) is one merged cell 'NET-IN... / 數位轉速 No.0 的 RAM 的寄存器位址'; lower-address row left blank"),
81:("merged-cell (not expanded)",1,"'Command speed: See the image below.' is one cell spanning throttle types 2-4; rows 3,4 left blank"),
}
NOTE={0:"merged 3-col cell expanded correctly",18:"merged 2-col header expanded; 2-3,4-5,6-7 spans right",20:"Index/Description carried from prior page (blank on PDF p59 top) - correct",
25:"Index 1A03h carried from p100 - verified in PDF text",34:"printed addr 4612h kept with suspect flag",47:"",51:"merged Accel/Decel/Torque cell expanded in all rows",
53:"diagram-derived; '+5VDC' attribution plausible",54:"manual-discrepancy flags kept, printed D/P matches",63:"diagram label row (main-circuit label), harmless",
70:"diagram label; colour table (U紅 V白 W黑) is a different row",80:"printed 0400h~0404h corrected to 0403h with original quoted in note",
55:"header reconstructed from p11 (PDF p12 header cells blank)",1:"[判讀] label for dimension kept",59:"[判讀] label",60:"value (6.00) matches",
7:"revision-history row exact",9:"CRC row, merged label sits in col 2",44:"CN8 table; trailing note cell kept",45:"same values in D-and-later and C-and-earlier tables",
37:"Slave 1 response table (title in text before)",6:"Example 2 title retained before table"}
out=[];tot=0;aff=0
for i,r in enumerate(S):
    n=r['text'].count('|')-1; tot+=n
    if i in ERR: t,c,note=ERR[i];aff+=c
    else: t,c,note="OK",0,NOTE.get(i,"")
    out.append(dict(n=i,doc=r['doc'],page=r['page'],line=r['line'],cells=n,verdict=t,cells_wrong=c,note=note,row=r['text']))
nerr=sum(1 for o in out if o['verdict']!="OK")
types={}
for o in out:
    if o['verdict']!="OK": types.setdefault(o['verdict'],[]).append(f"{o['doc']}:{o['page']}")
summ=dict(seed=20261216,total_table_rows=D['total_rows'],sampled=len(out),ok=len(out)-nerr,rows_with_error=nerr,
 row_error_rate=nerr/len(out),cells_in_sample=tot,cells_wrong=aff,cell_error_rate=aff/tot,errors_by_type=types,
 method="stratified: 2 rows per doc (28 docs) + 44 random rows over the rest; each page rendered at 150 dpi and viewed; PDFs from 驅動器手冊2")
json.dump(dict(summary=summ,rows=out),open('cell_sample100.json','w'),ensure_ascii=False,indent=1)
L=["# Cell-level audit, 100-row sample (seed 20261216)","",f"Script: eval/data_audit/cell_sample100.py (sampling), cell_sample100_report.py (this file). Rows file: cell_sample100_rows.json. Page images: pg/.","",
"Verdicts are from looking at the 150 dpi page image of the authoritative PDF (驅動器手冊2). Real-source visual check, single reader, no second read.","",
f"**Result: {len(out)-nerr}/100 rows OK, {nerr} with errors (row error rate {nerr}%, Wilson 95% CI about 2.8-12.5%). Cell level: {aff} wrong cells of {tot} sampled ({100*aff/tot:.1f}%).**","",
"Errors by type: "+"; ".join(f"{k}: {', '.join(v)}" for k,v in types.items()),"",
"Not found in sample: value typo, missing in-row note, missing table title/version. Caveats: sample size small (rare types may be missed); diagram-derived tables (ev-um 3.4, m1-ss 2, afs/bvp/dev connection diagrams) were judged against labels visible in the diagram; ev-um p11 shows many pdftotext-style fragment rows are garbled, so that class is likely larger than 2% in ev-um diagram sections.","",
"| # | doc:page | line | verdict | note | row (truncated) |","|---|---|---|---|---|---|"]
for o in out: L.append(f"| {o['n']} | {o['doc']}:{o['page']} | {o['line']} | {o['verdict']} | {o['note'].replace('|','/')} | {o['row'][:110].replace('|','/')} |")
open('cell_sample100.md','w').write('\n'.join(L)+'\n')
print(summ)
