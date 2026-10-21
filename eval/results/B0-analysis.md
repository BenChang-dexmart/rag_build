# B0 failure analysis (plain BM25, 2026-10-20)

Scope: MILESTONES B0 item 4. Every answerable question whose first relevant chunk is not at rank 1, and every question whose top 6 contains a forbidden document. Observed cause only. Nothing is fixed in B0.

Run: `python3 retrieve.py --bench` (k1 1.2, b 0.75, field `text`, top 6). Scores: `eval/results/B0.json`.
Overall (first run): Hit@1 0.277, Hit@3 0.468, Hit@6 0.617, MRR 0.404, CorrectProduct@1 0.269, Contamination@6 0.138.

**Baseline after operator benchmark decisions (2026-10-20), the B0 numbers later stages compare against:** Hit@1 0.319, Hit@3 0.489, Hit@6 0.638, MRR 0.436, CorrectProduct@1 0.269, Contamination@6 0.138. Change: bv0-057 reworded to statusword and bv0-055 gained s027 as relevant (Q list below); both are now rank 1. Retriever unchanged. The tables below are the first-run analysis, kept as written.

**Re-based 2026-10-21 on canopen -p2 / pji106 -p2 (operator-signed conversion fixes):** Hit@1 0.319, Hit@3 0.489, Hit@6 0.638, MRR 0.435, CorrectProduct@1 0.308, Contamination@6 0.138. Two questions moved: bv0-019 rank 5 → 6 (the SDO frame tables now repeat `600h + Node-ID` / `0` / `8` in every row, so those chunks are longer and their weight per term drops); bv0-054 top 1 changes from canopen s084 to pji106 s000 at nearly equal score (5.07 vs 5.05), which flips CorrectProduct@1 for that question. Every other question keeps its rank; scores move by less than 0.4.

**Re-based 2026-10-21 after reBot removal (MILESTONES P1 decision 20; 55 questions, bv0-042/043/044 deleted, 364 chunks):** Hit@1 0.340, Hit@3 0.489, Hit@6 0.660, MRR 0.450, CorrectProduct@1 0.346, Contamination@6 0.135. The answerable set is unchanged (the deleted questions were unanswerable), so the moves come from reBot chunks leaving the ranking and the IDF change: bv0-003 not found → rank 6, bv0-031 rank 5 → 4, bv0-050 rank 2 → 1. Cross-product contamination becomes visible where reBot used to fill top-6 slots: bv0-048 0 → 0.33, bv0-051 0 → 0.17. Cause R (third-party matches) no longer applies to the current corpus; the rows for bv0-042/043/044 below are history.

Method: for each question, compare the query's R1 tokens with the relevant chunk's tokens (hit, miss, IDF, tf, chunk length vs avgdl 121) and read the chunks that outrank it. Diagnostic scripts are in the session scratchpad (not committed).

## Cause codes

| Code | Cause | What we saw |
|---|---|---|
| P | Product identity not in chunk text | PJI78 and PJI106 chunks never contain `pji78` / `pji106` (the name is only in the doc title and once elsewhere). PJI57's spec chunk contains `PJI57-T5R10N-...` from the image transcription, so only PJI57 matches its own name. B0 indexes `text` only; title and doc_id are not searched. |
| A | Alias not resolved | Query says OMJ1/OMS1/OMS2 while the evidence is in the PJI spec table (or the reverse). |
| L | Chinese question, English-only evidence | Driver sections are English (`Overvoltage`, `Rated output current`, `Terminal Resistor`, `Standard accessories`, `Connector`, `Power connectors`). Zero or near-zero token overlap. |
| V | Paraphrase vocabulary gap | 扭力/力矩 vs 轉矩; 韌體版本 vs FWVersion; 設成零點 vs 設置零點; 誰負責算 vs 規劃由控制器; 寫 vs Download. |
| S | Sibling spec tables share every row term | The three PJI spec tables have identical row labels. Without P, only length normalization separates them, so a sibling product often ranks first. |
| G | Generic query words dominate | No stop words in B0. Function-word bigrams (是什, 什麼, 多少, 怎麼) and common terms (模式, 參數, 驅動器, 封包, 加減速) let unrelated but wordy chunks outscore the evidence. |
| N | Length normalization | Evidence chunk is long (spec table 254 tokens, object tables 441–589 vs avgdl 121), so its term weight is diluted. |
| T | Token form mismatch | `bit12` vs table row `12`; `enabled` vs `enable operation`; pin number `2`/`8` has very low IDF. |
| R | Third-party document matches | reBot B601 chunks match generic 馬達/扭矩/額定 terms, or the query names reBot directly. Ranking cannot fix this; access control must filter it before retrieval (PROJECT_CONTEXT §8). |
| Q | Benchmark label or question issue | Needs operator decision; see the end. |

## Answerable questions not at rank 1

| id | category | rank (full) | causes | observation |
|---|---|---|---|---|
| bv0-003 | exact_spec | — (7) | P, G | PJI78 spec chunk matches only 減速/速比. MIT 相關參數 and CANopen 加減速 chunks share 減速 and win. |
| bv0-004 | exact_spec | 2 | S, N | PJI106 spec table (149 tokens) beats PJI57 (254 tokens) on 轉矩常數; `pji57` match is not enough. |
| bv0-005 | exact_spec | — (none) | L, P | Evidence `Overvoltage 63 VDC` is English; zero token overlap with 過電壓保護. MIT error-code chunk wins on 電壓/保護. |
| bv0-007 | technical_identifier | 2 | G | Top 1 (17.2.5 常見問題) does not contain `09-26`; it wins on 參數/設定/什麼. Rank 2 is a relevant PDO Mapping section. |
| bv0-012 | technical_identifier | 4 | G, N | `07-23` matches only the MIT 相關參數 chunk (346 tokens). Shorter CANopen chunks win on 參數/單位/這個. |
| bv0-014 | protocol_howto | — (49) | V, G | Question says 韌體版本; evidence says FWVersion with hex frames. Only `sdo`/讀取 overlap. |
| bv0-015 | protocol_howto | 6 | G | Evidence is the hex frame `FF … FC`. Multidrive 指令 chunks win on 指令/馬達/使能 bigrams. |
| bv0-016 | protocol_howto | — (16) | V, P, G | Evidence chunk is 22 tokens; only 零點 overlaps (設成 vs 設置; `mit` not in chunk). CANopen 歸原 chunks win on 目前/位置. |
| bv0-018 | protocol_howto | — (48) | T, G | Command table says `Switch on + enable operation`; query terms `cia402`, `controlword`, `enabled` are absent. 狀態說明 chunks win. |
| bv0-019 | protocol_howto | 5 | V, G | 寫參數 vs `Download`. CAN Bus 硬體線路 chunk wins on 封包/格式. |
| bv0-021 | alias | — (33) | A, L | Evidence `Rated output current (rms) 6A` is English; only `omj1` matches. PJI106 Chinese spec table wins on 額定/電流. |
| bv0-022 | alias | 5 | Q | Top 1 is PJI106 `EtherCAT IN / OUT` (same product, right topic). Labeled evidence is s005. See Q list. Also contaminated (PJI57 EtherCAT sections). |
| bv0-023 | alias | — (none) | L, P | Evidence `CANOpen, 1Mps` table is English; zero overlap with 通訊介面. |
| bv0-024 | alias | — (9) | L | Evidence `Power connectors XT30` is English; only `oms1` overlaps. CANopen 狀態轉換 chunks win on 電源. |
| bv0-025 | natural_language_paraphrase | — (15) | V | 扭力 vs 轉矩. PJI57 spec chunk matches only `pji57`/最大. |
| bv0-027 | natural_language_paraphrase | — (31) | V, P | 連續運轉…力矩 vs 額定轉矩 / `continuous operation`. Spec chunk scores 0. |
| bv0-028 | natural_language_paraphrase | — (11) | L, V, P | Evidence `115200bps` chunk (29 tokens) matches only `uart`; `baud rate` absent. |
| bv0-029 | natural_language_paraphrase | 5 | V, G | 誰負責算 vs 規劃由控制器. Sibling mode chunks share CSP/加減速. |
| bv0-030 | natural_language_paraphrase | 2 | G | Top 1 (17.9.2.1 扭矩控制特性) shares 扭矩/控制/模式 but lacks 失控. Rank 2 is the labeled 注意事項. |
| bv0-031 | cross_product_disambiguation | 5 | N, G | PJI57 spec chunk long (254); 減速 shared with 加減速 chunks. |
| bv0-032 | cross_product_disambiguation | 2 | P, S | PJI106 spec table outranks PJI78 on identical row 瞬間最大電流. |
| bv0-033 | cross_product_disambiguation | 2 | P, S | Asks PJI106 vs PJI57. PJI78 (forbidden) ranks first on 額定轉速; PJI106 lacks its name. |
| bv0-034 | cross_product_disambiguation | — (33) | A, L | Same as bv0-021 for OMS1/OMS2. |
| bv0-045 | known_errata | 2 | P, S | PJI106 spec table outranks PJI78 on 無載轉速. |
| bv0-047 | known_errata | — (25) | G | Evidence matches `sdo`/`fwversion`, but MIT 控制幀 and SDO Download chunks win on 封包/回應/驅動器. |
| bv0-049 | escalation | 2 | P, S | PJI78 spec table outranks PJI57 on 額定轉矩/連續. |
| bv0-050 | exact_spec | 2 | L, T, G | UART pinout is English (`RXD`); pin `2` has low IDF. CANopen 核心概念 wins on generic bigrams. |
| bv0-051 | exact_spec | 4 | T, G | Pin row `| 8 | X1 |`; `8` has low IDF. Generic chunks win. |
| bv0-052 | cross_product_disambiguation | — (none) | L, P | Evidence `Standard accessories include Power line …` is English, 11 tokens; zero overlap. |
| bv0-053 | technical_identifier | — (13) | L, P | Evidence `Connector : GHR-08V-S`; only `io` overlaps. |
| bv0-054 | natural_language_paraphrase | — (none) | L, V | Evidence `SW1-1 ON = With internal CANBUS Terminal Resistor`; zero overlap with 終端電阻/打開. |
| bv0-055 | protocol_howto | 2 | Q | Top 1 is s027 EMCY, which states 「最後 2 個 Bytes 分別為 M1 與 M2 的 Alarm Code」. See Q list. |
| bv0-057 | protocol_howto | — (7) | Q, T | See Q list. Also `bit12` vs table row `12`. |
| bv0-058 | technical_identifier | — (48) | N, G | `3014h` is in three object tables of 441–589 tokens; IDF only 3.33. Polarity sections win on 物件. |

## Contaminated top 6 (forbidden document present)

| id | category | rank | forbidden in top 6 | causes |
|---|---|---|---|---|
| bv0-001 | exact_spec | 1 | PJI78, PJI106 (2/6) | S: identical spec rows rank right below the correct table. |
| bv0-002 | exact_spec | 1 | PJI78, PJI57 (2/6) | S |
| bv0-004 | exact_spec | 2 | PJI106, PJI78 (2/6) | S, N |
| bv0-021 | alias | — | PJI106 (1/6) | A, L, S |
| bv0-022 | alias | 5 | PJI57 ×2 (2/6) | S: EtherCAT sections are in both driver docs. |
| bv0-032 | cross_product_disambiguation | 2 | PJI106, PJI57 (2/6) | P, S |
| bv0-033 | cross_product_disambiguation | 2 | PJI78 (1/6, rank 1) | P, S |
| bv0-034 | cross_product_disambiguation | — | PJI57 (1/6) | A, L, S |
| bv0-042 | third_party_contamination | n/a | reBot ×2 (2/6) | R: generic 馬達/額定/電壓. |
| bv0-043 | third_party_contamination | n/a | reBot ×2 (2/6) | R: generic 馬達/扭矩. |
| bv0-044 | third_party_contamination | n/a | reBot ×2 (2/6) | R: query names `rebot`/`b601`; BM25 matching it is correct, so only access control can stop it. |
| bv0-045 | known_errata | 2 | PJI106, PJI57 (2/6) | P, S |
| bv0-049 | escalation | 2 | PJI78 (1/6, rank 1) | P, S |
| bv0-050 | exact_spec | 2 | PJI78, PJI106 (2/6) | S: sibling UART pinout sections. |

## Cause counts (answerable not at rank 1, 34 questions; one question can have several causes)

| Code | Count |
|---|---|
| G | 15 |
| P | 12 |
| L | 10 |
| V | 8 |
| S | 5 |
| N | 4 |
| T | 4 |
| Q | 3 |
| A | 2 |

Observations for planning B1 onward (not decisions):

- P and S: the product a chunk belongs to is in metadata, not text. Planned stages that touch this: B4 routing / metadata filtering (and B3 conflict penalty). A is B1 alias normalization.
- L (English-only driver sections, Chinese questions) affects 10 of 34 and plain BM25 cannot bridge it. Candidates: B1 terminology normalization (a deterministic bilingual term list) or the later dense lane. Choose by ablation.
- G suggests a query-side stop list for question phrasing; needs ablation, not tuning on this set.
- R is not a ranking problem. reBot must be removed by access control before retrieval.

## Q: benchmark items for operator decision

Operator decision 2026-10-20: item 1 reworded as proposed; item 2 s027 added; item 3 kept as is (s009 lacks the 「EtherCAT model only」 condition).

1. **bv0-057 asks about the wrong word.** The question says 「CST 模式 controlword bit12 設成 0」, but in the PDF the CST Controlword table (17.10.5) defines only bit 8 Halt. The evidence 「0：驅動器不跟隨命令值」 is bit 12 of the **Statusword** table (17.10.6, s214), which is read-only. Proposed wording: 「CST 模式 statusword bit12 是 0 代表什麼？」.
2. **bv0-055 label may be too narrow.** s027 (rank 1) also answers the question: 「最後 2 個 Bytes 分別為 M1 與 M2 的 Alarm Code」. Option: add s027 as relevant.
3. **bv0-022 label may be too narrow.** s009 `EtherCAT IN / OUT` (rank 1, same product) shows the EtherCAT ports but not the 「EtherCAT model only」 condition. Option: keep as is (s005 is the complete answer) or add s009.
