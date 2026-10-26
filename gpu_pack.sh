#!/usr/bin/env bash
# GPU-1: pack the S1 job for the host (code, chunks, anchor references). No sealed file is included.
set -euo pipefail
cd "$(dirname "$0")"
[ -f gpu_job/anchor_ref.json ] || { echo "run: python gpu.py --anchor-ref"; exit 1; }
tar czf gpu_job/s1_job.tgz *.py eval/*.py corpus.json product_registry.json terminology.json requirements-gpu.txt gpu_s1.sh \
  index/chunks.jsonl index/blocks.jsonl index/report.json index/embeddings/granite/meta.json index/embeddings/bge-m3/meta.json \
  index/rerank/gte-rr/meta.json index/rerank/gte-rr/ov/ir_sha256.json index/rerank/gte-rr/code reviews/2026-10-25-Rerank-code-review.md gpu_job/anchor_ref.json
if tar tzf gpu_job/s1_job.tgz | grep -E 'holdout_v[34]|dexmart-rag-sealed'; then echo "SEALED FILE IN JOB"; exit 1; fi
ls -la gpu_job/s1_job.tgz; sha256sum gpu_job/s1_job.tgz
