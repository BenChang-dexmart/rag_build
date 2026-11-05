# Codex task: no load-torque line from zero / invented inputs (reason.py, test_reason1.py only)
Role: developer. No git commit. Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl. Do not touch demo/, graph_r*.py, gpu_reason1.sh.

Evidence (GPU run g2g, graded): replies in gpu_job/reason1_out/night_2026-11-06/ — dev_g4 g4d-001, dev_g3 g3d-022, ai_dev rd-035, rd-036 end with
「靜態負載力矩 = 0 kg × 9.80665 m/s² × 0 m = 0 N·m …」. The grader counts this as a factual error (calculation with invented inputs); g4d-001 was otherwise correct.
Cause (reason.py ~L559-575): the model returns calc load_torque with mass_kg 0 and arm_m 0; the "given by the customer" check `mvp4.tok_in(f"{mass:g}", qnums)` passes because the question contains a "0" token (e.g. "設為 0", "05-15"). Same risk in the `sizing_inputs(question)` branch.
Fix: accept a calc only when mass_kg > 0 and arm_m > 0 (both branches), and the model-supplied numbers must appear in the question as a mass/length quantity (number followed by kg/公斤 for mass; m/公尺/cm/公分/mm for arm), not just any matching number token. Keep sizing_inputs behaviour for real sizing questions (e.g. "5 kg 負載、臂長 0.3 m") unchanged.
Tests: zero inputs → no calc line; number appearing only as a parameter value or id → no calc; a real "10 kg, 0.2 m" question still yields the calc line. Run `DEXRAG_MVP=3 python3 -m pytest -q test_reason1.py test_graph1.py` and `cd demo && DEXRAG_MVP=3 python3 -m pytest -q test_demo.py` (HTTP tests may fail in sandbox). Report the diff and test counts; confirm the DEMO general path is untouched.
