#!/bin/bash
# Batch-1 CPU probe chain, one engine process at a time (6 GB machine).
set -e
cd /data/Dexmart/rag

BEFORE=/data/tmp/claude-1000/-data-Dexmart-rag/201317a1-1663-43c2-b367-e002ca3415fd/scratchpad/before
Q="eval/mvp3_dev.jsonl eval/proto/dev_proto.jsonl"
# env -u PYTHONPATH .venv/bin/python eval/batch1/gate_probe.py encode $Q > eval/batch1/encode2.log 2>&1
env -u PYTHONPATH .venv/bin/python eval/batch1/gate_probe.py run --root $BEFORE --out eval/batch1/before.json $Q > eval/batch1/before.log 2>&1
env -u PYTHONPATH .venv/bin/python eval/batch1/gate_probe.py run --out eval/batch1/after.json $Q > eval/batch1/after.log 2>&1
env -u PYTHONPATH .venv/bin/python eval/batch1/gate_probe.py run --shared canopen,cia402 --out eval/batch1/after_cia402.json $Q > eval/batch1/after_cia402.log 2>&1
echo done
