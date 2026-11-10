# DEMO switch to rag-post 2997be4 + self-stopping rehearsal (Codex dev)

Operator 2026-11-08 12:2x 台灣時間: 「我要讓demo是97%的那版」 — the Monday 11/9 DEMO (managers, live Q&A) must run rag-post post-demo HEAD 2997be4 (Fact-4: F3 97.0 %), not the frozen c4ee2ec. Work in /data/Dexmart/rag-post. Do not commit; claude_2 commits after rag-reviewer. Do not push.

Read first: /data/Dexmart/rag/docs/demo/2026-11-08-rehearsal.md (DEMO questions, steps, 11-06 result), /data/Dexmart/rag/docs/GPU-RUNBOOK.md, rag-post demo_up.sh, demo_lib.sh, demo/install.sh, demo/server.py, gpu_demo.sh, gpu_pack.sh (how gpu_job/mvp3_job.tgz is built), gpu_fact4.sh and fact4_watch.sh (self-stopping job + local watcher pattern), and `git diff --stat c4ee2ec 2997be4`.

Facts:
- Host i-0c69a8517c63b94f1 (profile isaac, ap-northeast-1, g6e.2xlarge L40S, ~US$3.25/h, AWS auto-stop at 22:00 台灣時間). SSH via local tunnel unit dexmart-ssh22: `ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1`. An OS shutdown leaves the instance stopped.
- Host now: ~/rag = c4ee2ec DEMO pack (.demo_pack sha ae2582fa…) with boot service dexmart-demo (vLLM qwen3.6-27b-int4 tier 40 + demo/server.py on 127.0.0.1:8800); ~/fact4 = the Fact-4 job dir with the fully embedded index_fact4 (1,850 chunks, bge-m3 + colbert) built from the same corpus_v3/src as 2997be4 (fix 2 changed only mvp4.py check logic). The 11/8 fact4 job stopped dexmart-demo (state failed); verify it starts on boot again.
- A global CAN guard on this laptop blocks shell commands whose command name comes from a variable; local scripts are run as files via `systemd-run --user` (like fact4_watch.sh) and must call aws/ssh/scp by literal path/name.

Deliver:
1. Pack: a DEMO pack of 2997be4 the same way mvp3_job.tgz was built (keep gpu_job/mvp3_job_demo_c4ee2ec.tgz untouched as the rollback pack), with the Fact-4 index as the index the DEMO server reads (reuse the host's ~/fact4/index_fact4 embeddings instead of re-embedding if that is safe; prove the chunk text/sha matches). Think mode (graph1.py / reason.py changed since c4ee2ec) must use whatever graph/index 2997be4 expects; say what you checked.
2. Host switch script (file, run on host): keep ~/rag as ~/rag_c4ee2ec (rollback = one documented command that restores it and reinstalls the service), install the new pack into ~/rag, install dexmart-demo via demo/install.sh. Check free disk first.
3. Rehearsal job (host, self-stopping): after the switch, `sudo systemctl start dexmart-demo`, wait for the page (timeout 15 min), then through the HTTP API: the 10 一般 questions of demo/questions.json (record status, answer, citations, seconds), the 8 思考 candidates of the rehearsal doc one at a time (record total_s, status), and the two-turn clarify demo. Then a reboot test: `sudo reboot`… only if it fits; minimum is `systemctl is-enabled dexmart-demo`. Then the 206 live check is NOT needed. Write results to a directory, mark DONE, and `sudo shutdown -h +2`; hard deadline: shutdown no later than 21:30 台灣時間 and also on any error.
4. Local watcher (like fact4_watch.sh): poll for DONE, fetch results to rag-post/gpu_job/demo_2997be4/, stop-instances, wait stopped, write WATCH_DONE; on 20 min SSH failure stop anyway.
5. Local orchestrator script to start it all (boot via literal aws, wait running, start tunnel unit, upload, run switch + rehearsal in nohup, start watcher via systemd-run). Plus `--dry-run`.
6. A compare script: 一般 answers vs the expected lines in the rehearsal doc and vs docs/demo/rehearsal_2026-11-06.jsonl (status match, key value present, citation present); print a table.
7. Tests (no network) for the scripts' pure parts; full suite passes (fix the stale `391` unlabelled-rows assertion to the current 91 from eval/fact4/dim_rows.py).
8. Update the Monday boot steps: write docs/briefs/2026-11-08/demo_switch_RUNBOOK.md (operator: aws sso login --profile isaac; boot; tunnel; page URL; rollback command).

Report to docs/briefs/2026-11-08/demo_switch.out: files, how to run, disk numbers, index proof, think-mode check, dry-run output.
