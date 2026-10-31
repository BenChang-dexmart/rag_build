# Spot check dev-um-zh
Result: 🔴 1 · 🟡 4

Pages checked: 1–28 (all), each rendered at 110 dpi (p11 at 220 dpi as well), compared against src/dev-um-zh.md; all 24 fig crops viewed.

## Findings

1. 🔴 **p5 — SW2 通訊ID設定 values lost**
   - src.md: `| 通訊ID設定 | SW2 | (D 版以後)<br>(C 版以前)[待確認：SW2 設定格為圖片，不在 figures.json，未抄錄] |`
   - PDF: two printed grids (M1 ID / M2 ID / SW2-1 / SW2-2).
     D 版以後: 1/2 → 0 0; 3/4 → 1 0; 5/6 → 0 1; 7/8 → 1 1.
     C 版以前: 1/2 → 0 0; 3/4 → 0 1; 5/6 → 1 0; 7/8 → 1 1.
   - Impact: "how do I set CAN/RS485 ID 3/4 or 5/6 with SW2" can't be answered, and the two hardware revisions use opposite switch settings. The cleaner already flagged it as [待確認], but the values are still missing.

2. 🟡 **p26 — parameter ID 02-11 broken, and the waiver reason is wrong**
   - src.md (body, under `V_neutral [V]= ( V_threshold + Throttle_max )`): `ID: 02-1` / `1` / `ID:02-26`
   - PDF: the same annotation as on p21, `ID: 02-11` and `ID:02-26` (here the second "1" wraps onto its own line).
   - Impact: in the Duty-mode section, V_threshold reads as being tied to "02-1" instead of 02-11. The p26 C11 waiver says these fragments are the clipped bottom of fig p26-f1. That is false: they are this body-text annotation, printed between the table and fig p26-f2. Not putting them in the block is still correct.

3. 🟡 **p24 — OP 模式 0 chart placed under OP 模式 2**
   - src.md: fig block p24-f1 (Command duty / 02-07 Duty Max / 02-08 Duty Min / 02-09 range 4.8V/9.8V) comes after the OP 模式 2 (PFM) text, followed directly by p25-f1.
   - PDF: p24-f1 is printed right under OP 模式 0（類比）「指令Duty [0.1%] 是 Vin min 和 Vin max 到Duty最小值和Duty最大值的線性映射」, before OP模式 1. p25-f1 is the OP 2 chart.
   - Impact: the OP 0 chunk loses its chart (the 4.8 V / 9.8 V end points for 02-09), and OP 2 gets two copies. The charts are identical, so no value is wrong.

4. 🟡 **p16→p17 — motor state 7 name split across the page break**
   - src.md: p16 `| 7 | MOVING(SERVO | 位置模式… | 釋放(通電) |`, p17 `| 7 | ON) |  |  |`
   - PDF: state 7 is `MOVING(SERVO ON)`. The row is cut by the page break, so p17 carries only the "ON)" part of the name.
   - Impact: a lookup of "MOVING(SERVO ON)" / state 7 finds a truncated name on p16. The continuation row is a stray "ON)" with no meaning.

5. 🟡 **p10 — fig p10-f3 (CN8 RJ45) block is missing its pin labels**
   - src.md: block contains only the title `[圖] RJ45 對應連接器: 選配`.
   - PDF/crop: prints `1` (left) and `8` (right) above the jack. The p10-f2 block keeps the same kind of labels.
   - Impact: CN8 pin-1 orientation is lost (low).

## Checked, no finding
- p2 document table and sign table, p2-f1 (icons only). p3 model-code legend ①–⑥ and p3-f1. The p3–p4 motor parameter table, every ID/EEP/RAM/default/生效/模式 (01-01…02-18, 05-10, 05-11, 07-02…07-20). Paired IDs that share one merged PDF row (01-01/01-17 etc.) are expanded with each value copied (R6a OK).
- p5 parts table, p5-f1 labels, the p5→p6 ALARM LED split row (ALM-M2 carries its identifying cell). p6 environment. p7-f1: all 29 printed dimensions are present. The drawing prints no dimension names, so the empty name column has no lost text.
- p8 wiring/AWG tables, the 固定分配列表 halves (R6e), p8-f1. p9 CN1/CN4 tables, the 26-pin CN7 table: all 26 pins with name/description/default checked against both printed halves.
- p10 CN5/CN6 and CN8 tables, p10-f1/f2. p11 CN2/CN3 table, p11-f1. p11-f2 wiring checked row by row on a 220 dpi render (pins, 2.4kΩ, 5~60 VDC / 25 mA / 100 mA, 5~30VDC, R>=5ohm 50~100W, fuse 40A).
- p12–p15 digital input/output tables: every default (101, 201, 0, 0, 102, 0, 202, 8, 23, 24, 0, 0, 65535; 102, 202, 0, 101, 0, 201, 0, 100, 1000, 65535, 0, 0) and register. Continuation rows 06-16 (p13) and 06-29 (p15) carry their ID, name and registers.
- Range rows match the PDF exactly: `06-11 ~ 06-14` 060Ah~060Dh / 420Ah~420Dh; `06-23 ~ 06-28` 0616h~061Bh / 4216h~421Bh. p17 `03-01~03-04`, `03-05~03-08`, `03-09~03-12`, `04-01~04-04` (0400h~0404h / 4000h~4004h, as printed), `04-05~04-08`, `03-17~03-20`, `03-21~03-24`, `03-25~03-28`, `04-17~04-20`, `04-25~04-28`. p18 `04-05~04-08` (as printed), `04-13~04-16`, `04-21~04-24`, `04-29~04-32`. Ranges, defaults and 生效 all agree with the PDF text layer.
- Mismatch between notes.md and src.md (not a content error): the notes say these range rows were expanded per R6h. src.md keeps each range as one printed row, which is the "match the PDF exactly" form.
- p17/p18 03-13/03-29 split rows, 03-14/03-30, 03-15/03-31. p18 01-11/01-27, 01-12/01-28. p19 speed-mode table (02-01 3000, 02-02 85, 02-09, 02-10 708, 02-11 10, 02-12 85, 02-25) and the OP table (merged 加速/減速/扭力 cell copied to every row). p20 D0/D1 table (3F13F as printed), 02-25 table. p21 type table, p21-f1/f2/f3. p22-f1 (all three charts' labels present), p22–p23 Duty table incl. the 02-10 split row. p24 Duty OP table, D0/D1 Duty table (merged range copied to both rows; `M2 Duty No.3` on 03-23 and `3F17F` as printed). p25-f1/f2/f3, p26-f1/f3/f4, p27-f1. p27 alarm register table, p27–p28 alarm LED table (codes 1–22, STO).

## Waivers (corpus_v3/waivers/dev-um-zh.json)
- C8 p3: true. 2.1 is a dot-leader list, and the 2 real tables are present.
- C2 p5 `118.00`: true. It is the dimension in p5-f1.
- C11 p5 `TB1`: true. Rotated label `(TB1 / TB2 / TB3 / TB4)` on the image.
- C3 p8, C3 p9: true. Side-by-side halves with repeated headers.
- C11 p11-f2: true. Every pin-to-signal pair on the image is in the block, and the repeated group cells explain the count difference.
- C11 p22-f1: true. 「如果參數「02-25 油門類型」為 2 或 3…」 is body text inside the crop.
- C11 p26-f2: **reason false** (see finding 2). The fragments are the body-text ID annotation under the V_neutral formula, not p26-f1 labels. The outcome (not in the block) is still right.

## Fixes applied 2026-11-01 (claude_2)
All 5 findings fixed: SW2 grids transcribed (both versions); p26 ID: 02-11 joined and waiver reason corrected; state 7 joined as MOVING(SERVO ON); p24-f1 moved under OP 模式 0; p10-f3 pins 1 and 8 added. verify PASS.
