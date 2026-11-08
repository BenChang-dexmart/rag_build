# DEMO switch fix 1 (Codex dev, fast — launch waits on this)

Review: /data/Dexmart/rag-post/reviews/2026-11-08-demo-switch.md (有條件通過). Fix two 🟡 and the third if trivial; keep everything else. No AWS/SSH/host commands. Do not commit.

1. demo_switch.py rehearse()/ask(): one question's failure (think > 180 s, unexpected status, first clarify turn not clarify, HTTP error) must be recorded in its row (error field, status, seconds) and the rehearsal continues with the next question; summary.json is always written (counts per section, failures listed). Only a dead server (page/connection down for > 60 s) ends early — still writing summary.json. Total deadline unchanged.
2. demo_switch_host.sh: any failure after `mv ~/rag ~/rag_c4ee2ec` (prepare-index, install, service start, page timeout) runs the existing --rollback automatically before DONE/shutdown, and records rollback=done|failed in the results; the service left enabled must be the c4ee2ec one. A successful rehearsal keeps 2997be4 installed.
3. deadline_epoch(): reject a deadline whose date is not today (Taiwan) or that is in the past.
Tests for each (no network). Run the relevant suite. Append a short "fix1" section to docs/briefs/2026-11-08/demo_switch.out.
