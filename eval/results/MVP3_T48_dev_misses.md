# MVP-3 T48 dev misses (2026-11-02)

Source: `eval/results/MVP3_T48_dev.json` (`t48_miss_at6`, 8 of 120 PASS questions). The official score stays the strict
one: hit = evidence text in a top-k chunk of the same doc and page (`mvp_index.matches`). The "answer in top 6" column
is claude_2's manual reading of the T48 top 6, not a score; whether to loosen the evidence rule is an operator /
adviser decision, not changed here.

| id | T48 rank | Answer in T48 top 6? | Cause |
|---|---|---|---|
| mvp3-013 | > 50 | yes: #3/#4 `1600h … 00h … Number of Entries` (canopen-zh p71, canopen-en p68) | Label: evidence names only canopen-zh p27. The p27 chunk is outside every lane's top 50 (bm25, bge-m3, colbert). |
| mvp3-042 | 7 | yes: #1 canopen-zh p23, #2 canopen-en p21 (`00h: Acyclic synchronous`) | Label: the #2 chunk is the evidence page, another sentence on it. |
| mvp3-052 | 7 | yes: #1 canopen-en p62 `1017h … (unit:ms)` | Label: the same row is printed on several pages. |
| mvp3-098 | 9 | yes: #4 dev-um-en p19, the same table row as the evidence | Label: the row is printed on p19 and p21. |
| mvp3-111 | > 50 | yes (value): #1 bvp-com-zh p40 `-32767 ~ 32768` | Question bank: three Hall-count registers on bvp-com-zh (0006h, 4612h, Echo-BITF) with two ranges, and the gold `-32767 ~+32768` carries the 031bfff suspected-misprint note (int16 is -32768 ~ +32767). The bank (0d540be, 11-01 12:39) predates 031bfff (17:51). Retrieval: bm25 ranks the evidence 18, bge-m3 and colbert miss it, RRF drops it below 50. |
| mvp3-148 | 9 | yes: #1 ev-ss-en p8, #3 ev-ss-zh p5 (`12 | 5V-OUT`) | Label: same pin table in the spec sheets. |
| mvp3-149 | 22 | partly: #1 ev-um p10 has A1 in prose; GND only inside the garbled figure text (`7 GN D`) | Retrieval (ranking). The evidence chunk ev-um p19 is clean; lanes rank it 18 / 25 / 17. |
| mvp3-153 | 9 | yes: #3 ev-um p41 `以 Broadcast 模式通訊，從站會執行要求處理，但不會回應。` | Label: same statement on p41 and p40. |

Summary: 0 data problems (no page to fix); 6 label-strictness misses with the answer in the top 6; 1 ranking miss
(149); 1 question-bank problem (111).

Follow-ups:
- mvp3-111: fix in the bank (Codex, then `eval/check_mvp_questions.py`), as in the 11-01 spot-check flow. The sealed
  half may hold questions on the same 31 int16 notes; claude_2 has seen retrieval output and does not open it, so the
  check goes to a fresh agent with no retrieval output, or to the operator.
- Garbled figure text (split letters such as `C N5`, `GN D`): 31 hits in ev-um, 5 in m1-um-en, 3 in dev-ss. No miss is
  caused by it. Not re-cleaned (no batch re-clean); any page edit needs new embeddings and rerank scores on the GPU
  host, so it waits for the next host session.
