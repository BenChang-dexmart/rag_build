# DEMO rehearsal 2026-11-08 (Fable plan A3)

Written by claude_2 on 2026-11-06. Code: HEAD c4ee2ec answer path, pack `gpu_job/mvp3_job.tgz` (sha256 ae2582fa5ed808f0…, backup `gpu_job/mvp3_job_demo_c4ee2ec.tgz`). Needs the operator's 「開 GPU」. Plan about 1 h; everything must end by 21:45 台灣時間 (host auto-stops at 22:00).

## Correction to the Fable plan A3 reference

The DEMO 一般 mode runs the fact path only (`demo/server.py` `ask()`: `DEXRAG_REASON` is not set by `demo_up.sh`). The dev150 g2i run used the auto route (128 fact, 16 reasoning, 5 selection, 1 business), so it is not the reference for 一般 mode. Example: mvp3-103 (ALM-RST reset) went to the reasoning route in g2i and listed unrelated error codes 8 and 13 first. The reference for 一般 mode is the fact-path dev run (`eval/results/MVP4_dev_run12_answers.jsonl` and `MVP4_dev_hw1_answers.jsonl`), where all 10 below are correct.

## 一般 mode: 10 questions (`demo/questions.json`, unchanged)

| # | dev id | Expected (answer_key) |
|---|---|---|
| 1 | mvp3-059 | DEV CN7 pin 13 = 5V output |
| 2 | mvp3-103 | ALM-RST OFF ≥ 0.5 s, then ON ≥ 0.5 s; enabled after next OFF edge |
| 3 | mvp3-140 | EV ALM 5 blinks = low-voltage protection |
| 4 | mvp3-104 | BVP-F190CE main power 12–70 VDC |
| 5 | mvp3-199 | M1 position mode: 01-11 = 2 |
| 6 | mvp3-185 | LC1 1400h NET-IN: each bit = one input function ON/OFF |
| 7 | mvp3-231 | OMS2C-N015RE max output current 45 A, 10 s |
| 8 | mvp3-233 | OMS2 encoder magnet about φ10 mm |
| 9 | mvp3-021 | CANopen home at current position: method 37 |
| 10 | mvp3-241 | No product named: the system asks back which product (clarify) |

Pass: 9 answers + 1 clarify, each matching the expected line, with a citation.

## 思考 mode: 8 candidates (all graded correct in g2i, route = reasoning)

| # | id | Theme | g2i total_s |
|---|---|---|---|
| 1 | rd-001 | M1C on a cart, panel blinks 5, motor does not turn: what to check first | 42 |
| 2 | rd-009 | M1C shows WAIT/INHIBIT with only CTRL+ wired: is it a speed parameter? | 42 |
| 3 | rd-014 | EVDR brake re-locks after stop: how to read MBRAKE output | 43 |
| 4 | rd-019 | (en) M1 axis flashes three times after a feedback change | 43 |
| 5 | rd-023 | (en) M1 speed exceeds its configured limit on a packaging line | 41 |
| 6 | rd-026 | (en) EV stop command, axis stops in an unexpected way | 34 |
| 7 | g3d-002 | DEV ALM-LED blinks 14 after power-up, motor does not turn | 43 |
| 8 | g3d-012 | DEV STOP-MODE input ON vs OFF: stop behaviour | 36 |

g2i times were batch runs (3 workers, think off). In the DEMO, 思考 mode also turns on Graph-2, so time each one again, one request at a time. Keep the 5 fastest that finish in ≤ 60 s and answer correctly; The page shows one flat question list with no 思考 section, and the pack is frozen, so the presenter switches to 思考 and pastes these questions from this sheet.

Plus one two-turn demo: a question without a product, the system asks back, then 「我用 DEV」 continues the same question (feature from commit 894194c).

## Steps

1. Operator: 「開 GPU」, SSM tunnel. PM: `demo_up.sh` with the pack above; check the page loads.
2. 一般: click all 10; record status and screenshot each (`docs/demo/shots/g-NN.png`).
3. 思考: ask the 8 one by one; record total_s; screenshot the kept 5 (`t-NN.png`); run the two-turn demo once.
4. Count server errors (target 0).
5. `demo_down.sh`, stop the host, wait for `state=stopped`, report hours.

## Fallback (Fable plan A3/A4)

- Any 思考 question > 120 s or timeout: keep only the ≤ 60 s ones. If fewer than 3 qualify, the DEMO shows 一般 mode only and 思考 mode is explained with screenshots.
- Think-timeout fallback in `demo/server.py` (A4) is written only if the rehearsal shows > 120 s.
- If the GPU host fails on 11/9, show the screenshots from step 2–3 in order.

## Result (run early, 2026-11-06 03:33–03:54 台灣時間, host stopped and verified)

- `demo_up.sh` is blocked by the global CAN guard (command names come from variables). Boot step by step with the literal `/home/ben/.local/bin/aws`, `ssh`, `scp` commands instead (same steps as `demo_lib.sh`). The host now holds pack ae2582fa… with the `dexmart-demo` service installed, so 11/9 needs only boot, tunnel 2222, `sudo systemctl start dexmart-demo`, tunnel 8800.
- Page ready 148 s after the service start.
- 一般: 10/10 as expected (9 answers, 1 clarify), 4–13 s each.
- 思考: 8/8 answered, 38.0–59.2 s. Kept for the DEMO: g3d-002 (42.5 s), g3d-012 (40.5 s), rd-019 (38.0 s), rd-001 (43.5 s), rd-023 (47.4 s). Dropped: rd-009 (advice too thin), rd-014 (59 s), rd-026 (spare).
- Two-turn demo: clarify, then 「我用 DEV」 answered. The answer lists both 24–70 VDC and 20–70 VDC (the manual itself conflicts; see TASKS 手冊矛盾). Avoid it or explain it in the DEMO.
- Server errors 0. A4 timeout fallback not needed.
- Full replies: `docs/demo/rehearsal_2026-11-06.jsonl`. Screenshots: `docs/demo/shots/`.

## Result 2 — DEMO switched to rag-post 2997be4 (2026-11-08 14:11–14:53 台灣時間, host stopped and verified)

Operator 2026-11-08 「我要讓demo是97%的那版」. Scripts rag-post d3cd92d (`demo_switch.sh`, rag-reviewer 有條件通過 `rag-post/reviews/2026-11-08-demo-switch.md`, three 🟡 fixed). Host: `~/rag` = pack b180faac… (2997be4), `~/rag_c4ee2ec` kept for rollback (`demo_switch_RUNBOOK.md`); dexmart-demo enabled with `DEXRAG_TWIN=0`, `DEXRAG_ROUTE=rule`, int4 tier 40 (same as the Fact-4 F3 run); index proof: chunks identical to the Fact-4 index (1,850, sha 66c766a7…). Disk 425 GB free.

- 一般 10: all match the expected lines and the 11-06 replies (9 answers + 1 clarify, citations present), 3–11 s.
- 思考 8: all answered, no factual error (Opus check against the manuals); 33–49 s, rd-001 79 s (first think call). rd-014 and rd-023 incomplete. Advice line is the generic 「建議檢查：核對現場情況是否符合 [1]」 in 6 of 8 — same as c4ee2ec on 11-06 (not a regression); rd-019 now gives concrete advice (CN4 pins).
- Kept 5 for live 思考 (order): rd-019, g3d-002, rd-026, g3d-012, rd-009. Tell managers the engineering-advice line is still being developed.
- Two-turn clarify: asks the product, 「我用 DEV」 continues and answers (manual itself gives 24–70 VDC in the spec table and 20–70 VDC in the feature list).
- Server errors 0. Reboot test skipped; Monday boot = service auto-start.
- Known issue (no effect on Monday): `shutdown -h +2` blocks SSH logins, so the watcher could not fetch and stopped the host after 20 min; results fetched by a 10-min manual boot. Fix later (fetch before shutdown or longer delay).
- Decision (claude_2, operator 11-08): the 11/9 DEMO runs 2997be4. Fallback: rollback command in `rag-post/docs/briefs/2026-11-08/demo_switch_RUNBOOK.md`, or the 11-07 screenshots.
