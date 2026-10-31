<!-- corpus_v3 pilot spot check, 2026-11-01; original report copied verbatim -->
# Spot-check: dev-com-en (DEV-COM-EN_UM-01-S0605.pdf), pages 2–15

Method: each page rendered with pdftoppm -r 110 and compared cell by cell with src.md. Pages checked: 2–15, all of them.
Clean, no findings: p2, p4, p5, p6, p7, p8, p9, p10, p11 (all frame examples: every byte, CRC, address and the merged "Decimal value" cells match), p15.
Register table 0000h–001Fh: every register, ID, 09-17 setting, field name and range matches the PDF. No value is shifted and no row is lost.

Result: 🔴 0 · 🟡 4

| # | Page | src.md says | PDF shows | Sev |
|---|---|---|---|---|
| 1 | 13 (p12→p13 break) | 000Bh rows are ordered `1 Reserved`, `2 M1 CMD POS(L)`, then a stray row `000Bh \| (empty) \| … \| opposite. \|`. Its ID, setting and field cells are empty. | "opposite." is the first line on p13. It ends the **0/3 M1 output %** description ("-: The output torque and the motor operation direction are opposite."). Rows 1 and 2 follow it. | 🟡 The meaning of the "−" sign sits in a row with no setting or field. Next to row 2 it reads as part of M1 CMD POS(L), and the p12 row ends at "…direction are". |
| 2 | 12 (p11→p12 break) | `0000h \|  \|  \|  \|  \| ON)<br>8: SLIGHT-POS-KEEPING<br>9: STO` | The ID 01, the setting "0 to 3" and the field "M1 motor state" are merged cells that span the break. | 🟡 States 8 and 9 (SLIGHT-POS-KEEPING, STO) land in a row with no field name. A page-level chunk on p12 loses the fact that these are M1 motor state codes. R6(f) says spanning merged cells are copied to both pages. |
| 3 | 14 (p13→p14 break) | `0016h \|  \|  \|  \| operation and decreases 1 in CCW operation. \| counts` | This continues ID 23, setting 3, **M2 Hall count**. Its range "-32767 ~+32768 counts" is split across the break. | 🟡 The p14 fragment has no field. The p13 row's range lacks its unit. |
| 4 | 3 | One fig block, `[圖] Unicast mode`, lists `Master Query Slave Response` **and** `Master Query Slave No Response`. | There are two separate small diagrams: Unicast (Response) and Broadcast (No Response). | 🟡 Under a "Unicast mode" caption, "No Response" can be misread as unicast behaviour. The broadcast label is missing from the figure. (The body text above is correct, so this is low risk.) |

## Pattern
Findings 1–3 come from the same rule. The cleaner applied R6(f) "a split row: the part on each page is its own row; copy the identifying cell" literally. It copied only the register cell. It did not copy the other merged cells that span the break (ID, 09-17 Setting, Field Name), which R6(f) requires. In finding 1 it also put the continuation row after the rows printed below it, not where it is printed (top of the page).
Finding 4 is a figure-boundary issue: two diagrams were read as one figure with one caption. Check whether figures.json has a single bbox for p3-f1.

Items checked and correctly kept verbatim, as notes.md records: "033" EC, "8Dj", "3 ~ 3ms", "set to o", "M2 DEC Time … acceleration time".
