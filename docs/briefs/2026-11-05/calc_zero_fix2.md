# Codex task: reviewer findings on the calc fix (reason.py, test_reason1.py only)
Role: developer. No git commit. Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl. Do not touch demo/, graph_r*.py, gpu_reason1.sh.
Review: reviews/2026-11-05-calc-zero.md — fix all three.
1. 🟡 A length counts as the arm only when an arm keyword is within a few characters before it (臂, 力臂, 臂長, arm, lever, 半徑, radius, 距離, distance), in both the sizing_inputs branch and the model-calc branch; lookahead also excludes ² ³ / (no mm², m/s). Tests: 「馬達 60 mm 法蘭，能托住 5 kg 負載嗎？」 → no calc; 「負載 10 kg，線徑 2.5 mm²，夠用嗎」 → no calc; 「5 kg 負載、臂長 30 公分」 and "10 kg at an arm of 0.2 m" → calc.
2. 🟢 math.isclose for the unit-converted comparison (12.3 cm vs 0.123).
3. 🟢 lookbehind excludes thousands comma (臂長 1,500 mm must not become 500 mm; fail closed or parse 1500).
Run `DEXRAG_MVP=3 python3 -m pytest -q test_reason1.py test_graph1.py`. Report diff and counts.
