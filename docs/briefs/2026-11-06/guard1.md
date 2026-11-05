# Codex task: Guard-1 (graph1.py link guard + reason.py arm keyword), branch post-demo
Role: developer. Work only in /data/Dexmart/rag-post (git worktree, branch post-demo). No git commit. Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl. Do not touch demo/, graph_r*.py, gpu_reason1.sh, mvp4.py answer path. Do not rebuild anything under index/ (it is a symlink shared with the DEMO checkout; read only).
Spec: reviews/2026-11-06-fable-next-steps.md rows B3 and section "Guard-1".

(a) Link guard in graph1.py (link / chain):
- A hex token (e.g. `02h`, `6041h`, `0x02`) may link only to protocol / object / bit / exception nodes, never to alarm:N or blink:N. Evidence: ai_dev rd-018 (gpu_job/reason1_out/night_2026-11-06c/ai_dev_off_qwen3.6-27b-int4_g2i.jsonl) — a Modbus exception `02h` became alarm:2 and the alarm-2 chain premise entered the reply.
- If the question has no alarm wording (alarm / 警報 / 異警 / 閃 / blink / flash / ALM / AL- / 錯誤碼 / 故障碼 / 報警), do not link alarm:* or blink:* nodes from bare numbers.
- A chain premise is kept only when its src kind matches the kind of an entity the question linked to.
(b) Torque arm keyword in reason.py (ARM regex ~L67, uses ~L292 and ~L580): accept the arm keyword before OR after the length within 30 characters (離關節 / 距 / 臂長 / from the joint / arm / distance). Still require customer-given mass > 0 and arm > 0 with units (keep c4ee2ec rule). Evidence: ai_dev rd-035, rd-036 abstained on sizing after c4ee2ec because the keyword follows the length (read their question text in eval/reason1/ ai_dev file; it is not sealed).
Tests (add to test_graph1.py / test_reason1.py): `02h` exception question links no alarm node; "警報 2" still links alarm:2; "閃 3 下" still links blink:3; rd-035/rd-036-style wording yields the calc line; zero/invented inputs still yield no calc line.
Run `DEXRAG_MVP=3 python3 -m pytest -q test_reason1.py test_graph1.py` and `cd demo && DEXRAG_MVP=3 python3 -m pytest -q test_demo.py` (HTTP tests may fail in sandbox). Also run graph offline check `DEXRAG_MVP=3 python3 eval/graph1/offline_check.py` if it runs without GPU and report before/after numbers.
Report: diff summary, test counts, offline numbers, confirmation the general (non-reason) answer path is untouched.
