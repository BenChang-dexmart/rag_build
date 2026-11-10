# Codex task: C1 fix 3 — URGENT, GPU host is on and idle, finish in 5 minutes

Work only in /data/Dexmart/rag-post. No commit. Never read /data/*-sealed.
Failure on host: gpu_fact2.sh exports HF_HUB_OFFLINE=1; llm1_host.py runtime_meta() calls HfApi().model_info(...) and raises huggingface_hub.errors.OfflineModeIsEnabled, killing the twin0 dev generation stage.
Fix in llm1_host.runtime_meta only: if model_info fails (any exception), keep going and record revision = MODELS[name]["revision"], file_sha256 = {} and "hub_check": "skipped: <exception class>". Keep offline mode in gpu_fact2.sh. Add one test (monkeypatch HfApi to raise). Run the test files test_fact2_gpu.py and any llm1_host test. Report diff + test count, 3 lines.
