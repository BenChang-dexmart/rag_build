# GPU host facts, read on the host 2026-11-10 23:45–23:53 Taiwan time (claude_2, read-only commands over ssh)

The host was booted to start the Prod-1 session, inspected before launching, and stopped again (state `stopped` confirmed 23:53:31; about 9 minutes). Nothing was changed on it. Both jobs (`gpu_prod1.*`, `gpu_flow1.sh`) would have ended at once: they assume a DEMO install that is no longer there.

## What is not there any more
- `/home/ubuntu/rag` holds only the two virtual environments, `.venv-llm` and `.venv-gpu`. The engine code, `index_mvp3/`, `index/` and the encode cache `index_mvp3/demo_m3_chunks.pt` are gone (the DEMO data was purged after 11/9).
- The unit `dexmart-demo.service` does not exist: `systemctl is-enabled dexmart-demo` → `not-found`, `is-active` → `inactive`. Only the drop-in directory `/etc/systemd/system/dexmart-demo.service.d/demo2997.conf` remains (`Environment=DEXRAG_TWIN=0 DEXRAG_ROUTE=rule HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`, `UnsetEnvironment=DEXRAG_REASON DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT DEXRAG_REASON_THINK DEXRAG_QFILE DEMO_REPLAY PYTHONPATH PYTHONHOME`).
- No `dexrag` user, nothing of ours under `/opt` (`/opt` has `IsaacSim`, `containerd`).

## What is there
- The 2997be4 DEMO pack as uploaded: `/home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz` (79 MB). It contains the engine code at top level (`reason.py`, `retrieve.py`, `mvp_index.py`, `spec_v3.py`, `mvp4_prompts/`, …), `corpus_v3/`, `eval/graph1`, `eval/reason1`, `demo_manifest.json` (85,802 bytes) and `index_mvp3/` with `chunks.jsonl` (4,288,039 bytes), `blocks.jsonl` (2,842,629 bytes) and `cleaned/` — no `demo_m3_chunks.pt`. Its `chunks.jsonl` hash was not computed in this visit; verify it against the proof below when unpacking.
- The index proof of the DEMO install: `/home/ubuntu/demo_2997be4/index_proof.json` — 1,850 chunks, `reference_chunks_sha256` = `candidate_chunks_sha256` = `66c766a754e3247299ac50f0a4b1406a10bb2c492fa1c76e0485286a0a0d7d68`, `corpus_hash` `b88b64a9da91803075b190cc9784d39ac2f956e18fbbff682dcfadd13ffa58c1`, `cache_sha256` `7bd482366520550fe26d46cda0ed69e9b8e3e326e4d0decb6378aa73183fdc26` (「built live fp32 cache」), `dense_check_min_cos` 0.9999997, graph edges 2,417.
- The same index text elsewhere: `/home/ubuntu/fact4/index_fact4/chunks.jsonl` has sha256 `66c766a7…` (matches the proof). Older index (sha256 `758cf6fc…`, not the baseline's): `/home/ubuntu/fact2-c1b/index_mvp3/`, `/home/ubuntu/rag_c4ee2ec/index_mvp3/` — each with an old 1.8 GB `demo_m3_chunks.pt`; do not use them.
- The 206 sealed questions: `/home/ubuntu/fact4/sealed/questions.jsonl` (102,521 bytes, mode 600, owner ubuntu). Not opened.
- `.venv-llm`: vllm 0.32.0, torch 2.13.0+cu132, fastapi 0.136.3, starlette 1.10.0, uvicorn importable.
- Hugging Face cache `~/.cache/huggingface/hub` (52 GB): `BAAI/bge-m3` snapshots `5617a9f61b028005a4858fdac845db406aefb181` and `9a0624b896d81da7492a910ffa53731274b6cf3d` (has `refs/`); `Lorbus/Qwen3.6-27B-int4-AutoRound` snapshot `c3aea2d531678621989e5e2db034e32b22536e79` (no `refs/`); `mixedbread-ai/mxbai-rerank-large-v2` snapshot `ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6` (no `refs/`); also `mxbai-rerank-base-v2`, `QuantTrio/Qwen3.6-35B-A3B-AWQ`.
- Clock: the host runs on UTC (`date` printed `15:45:48 UTC` at 23:45:48 Taiwan); `/usr/share/zoneinfo/Asia/Taipei` exists.
- `sudo -n true` works. `/usr/sbin/nft` exists. Disk: one filesystem, 398 GB free.
- Device nodes: `/dev/nvidiactl`, `/dev/nvidia0`, `/dev/nvidia-uvm`, `/dev/nvidia-uvm-tools`, `/dev/nvidia-modeset`, `/dev/nvidia-caps/nvidia-cap1`, `nvidia-cap2`.

## What will trip the jobs as written
1. Stopping `dexmart-demo` fails because the unit does not exist (`gpu_prod1.sh:54` under `set -e`; `gpu_flow1.sh:95` `|| refuse`).
2. The index and (for Flow-1) the installed engine are expected under `/home/ubuntu/rag`.
3. The encode cache must be rebuilt on the first engine load on CUDA (1.8 GB; time not measured), and its hash will not equal the proof's `cache_sha256`.
4. The GPU is never free of compute processes: `nvidia-smi --query-compute-apps` lists `/usr/lib/x86_64-linux-gnu/dcv/dcvagent` (the remote-desktop agent of this shared workstation) with 927 MiB; total 46,068 MiB, 1,099 MiB used at idle.
5. Port 8443 is already listening on `0.0.0.0` (the DCV remote desktop). Ports 8000 and 8800 were free.
