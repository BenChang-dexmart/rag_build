# Codex task: C1 fix round before today's GPU session (branch post-demo)

Role: developer. Work only in /data/Dexmart/rag-post. No git commit. Never read /data/*-sealed. Do not touch demo/, reason.py, graph*.py; index/ read only.
Inputs: review reviews/2026-11-06-PH2i4-C1.md; your report gpu_job/fact2_c1_prep/report.md; files gpu_fact2.sh, fact2_gpu.py, mvp4.py, gpu_pack.sh.
GPU session is TODAY ~17:00 台灣時間, host auto-stops at 22:00. Keep it simple and safe.

Decisions by claude_2 (PM):
1. Notice language (review 🟡): the decision-25 notice text follows the question's language (zh question → zh template, en → en; values stay as printed). Tests both ways.
2. LLM settings exactly as the live DEMO: `gpu_demo.sh` uses `--max-model-len 24576` and the DEMO service runs tier 40 (MILESTONES HW-1 Result: "The demo runs vLLM at the 40 tier"). Keep tier 40 / 24576 and write in the report that HW-1's sealed baseline used 48 / 32768, so the 206 comparison has that setting difference.
3. TWIN: F2 batch runs twice in the same session — DEXRAG_TWIN=0 (official first score) then DEXRAG_TWIN=1 (comparison). dev150 and the 206 also both ways. Separate output dirs per mode. Order: dev150 twin0, 206 twin0, F2 twin0, F2 live (twin0, demo/server.py general mode), then dev150 twin1, 206 twin1, F2 twin1. Each stage writes its outputs before the next starts (so a stop at 22:00 keeps finished stages).
4. ABSENT twin side: skip (no chunk added) — accepted, add a comment and a test.
5. Host safety (must check in code and say in the report): the DEMO lives in /home/ubuntu/rag with systemd service `dexmart-demo` (demo/install.sh). The C1 job must run in its own directory (e.g. /home/ubuntu/fact2-c1), must not write under /home/ubuntu/rag, must not reinstall/modify the dexmart-demo unit, and must not delete or rebuild /home/ubuntu/rag's venvs. If C1 needs the venvs, reuse /home/ubuntu/rag/.venv-llm and .venv-gpu read-only via absolute paths (check how gpu_boot.sh / gpu_mvp4_sealed.sh / gpu_reason1.sh find them and what gpu_boot.sh would install). gpu_fact2.sh must refuse to start if `systemctl is-active dexmart-demo` is active (GPU memory) and print how to stop it. For the live F2 stage it starts demo/server.py from the C1 job dir on another port (not 8800) with the job's code, and stops it afterwards.
6. Write a short runbook gpu_job/fact2_c1_prep/RUNBOOK.md with the exact literal commands (no variables holding command names: the local CAN guard blocks those) for: pack locally, scp to host via the existing tunnel (ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1, see docs/demo/2026-11-08-rehearsal.md in /data/Dexmart/rag), unpack, run gpu_fact2.sh with nohup and a deadline 2026-11-07T21:30+08:00, check progress, fetch outputs back into /data/hw1-sealed/fact2_c1/ and /data/mvp8-sealed/fact2_c1/ (sealed) and rag-post/gpu_job/fact2_c1/ (dev).

Report: diff summary, tests, dry-run, the safety checks of item 5, and the runbook path.
