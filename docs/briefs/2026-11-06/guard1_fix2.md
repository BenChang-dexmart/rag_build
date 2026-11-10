# Codex follow-up: Guard-1 over-blocks "報 N 號" (branch post-demo, worktree /data/Dexmart/rag-post)
Same rules as docs/briefs/2026-11-06/guard1.md (no commit, no sealed files, no demo/, no index rebuild). Your previous change is in the working tree.
Problem: ai_dev rd-003 「BVP …連續跑了幾秒才報 2 號…」 lost its alarm:2 link (offline hit 17/26 → 16/26). In Chinese, a number followed by 號 together with 報 / 跳 / 出現 / 顯示 is alarm wording.
Fix in graph1.py: treat `(報|跳|出現|顯示)…\d{1,4}\s*號` and `\d{1,4}\s*號(警報|異警)?` as alarm wording, so bare-number alarm links are allowed for that number. Hex tokens (02h, 0x02) still never link to alarm/blink. rd-018 must keep zero alarm/blink links.
Add a test for rd-003-style wording. Run `DEXRAG_MVP=3 python3 -m pytest -q test_reason1.py test_graph1.py` and the offline graph check; report before/after (target: Reasoning hit back to 17/26, Targets 11/12, rd-018 still 0 alarm links, rd-035/036 calc unchanged).
