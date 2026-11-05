# Review: gpu_reason1.sh tagged dev150/sheet/compare outputs — 2026-11-05

Reviewer: `reviewer` agent. Saved by PM.

結論：需要修改（🟡 fetch patterns）

🟡 gpu_stop_when_done.sh:17-18: new names dev_${MODEL}${TAG}.jsonl / compare_${MODEL}${TAG}.json are not fetched by any scp pattern; g2f dev150 was only fetched because the host chain renamed it to ai_dev_off_..._dev150.jsonl. Fix: add dev_/compare_ patterns; make the host chain read the tagged names.

Confirmed: TAG empty keeps old names; GOLD path unaffected; sheet and dev names consistent between writer and compare; no other repo script reads untagged names; `|| exit 1` harmless (set -e already exits; exit code becomes 1).

PM action: run g2h uses tmp/chain8.sh (reads dev_${MODEL}_g2h.jsonl, copies to ai_dev_off_..._g2h_dev150.jsonl, writes ai_dev_off_..._g2h_compare.json, refuses if the tagged file is missing) and tmp/stop8.sh (adds dev_qwen3.6-27b-int4_g* and compare_qwen3.6-27b-int4_g* patterns). The repo gpu_stop_when_done.sh is not used for g2h.
