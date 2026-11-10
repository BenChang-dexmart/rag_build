# C1 — 2026-11-07, existing SSH tunnel on local port 2222

PM/operator commands only. Host auto-stops at 22:00 Taiwan time; job deadline is **21:30**. Do not rerun a partial job: twin0 F2 is the permanent official first score, twin1 is comparison. Keep all partial outputs. No boot, AWS, tunnel creation, package installation or DEMO unit installation is needed here.

Pack locally (the pack contains sealed questions; keep it outside git). `--list` does not open sealed inputs. These sealed input paths are the existing pack defaults; this developer did not open them.

```bash
cd /data/Dexmart/rag-post
bash gpu_pack.sh fact2 --list
bash gpu_pack.sh fact2 --hw1 /data/hw1-sealed/hw1_holdout.jsonl --f2 /data/mvp8-sealed/mvp8_holdout.jsonl --out /data/hw1-sealed/fact2_c1_job.tgz
scp -P 2222 -i ~/.ssh/isaac_gpu /data/hw1-sealed/fact2_c1_job.tgz ubuntu@127.0.0.1:/home/ubuntu/fact2_c1_job.tgz
```

Stop the installed DEMO to release GPU memory, then unpack into a fresh job directory. `mkdir` must succeed; an existing directory requires inspection, never deletion or overwrite. The DEMO remains installed in `/home/ubuntu/rag`, with its original venvs and `dexmart-demo` unit.

```bash
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'sudo systemctl stop dexmart-demo'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'systemctl is-active dexmart-demo'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'mkdir -m 700 /home/ubuntu/fact2-c1 && tar xzf /home/ubuntu/fact2_c1_job.tgz -C /home/ubuntu/fact2-c1'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'cd /home/ubuntu/fact2-c1 || exit; nohup bash gpu_fact2.sh 2026-11-07T21:30+08:00 > fact2-nohup.log 2>&1 < /dev/null &'
```

`is-active` should print `inactive` (exit 3 is expected). The runner refuses active/unknown service state, a job inside/above the DEMO directory, symlinks in the job, absent DEMO venv executables, occupied ports, or any existing `gpu_job/fact2_c1`. It reuses `/home/ubuntu/rag/.venv-llm` and `.venv-gpu` by absolute path with bytecode writes disabled. Model loading is offline from the existing host cache; missing weights stop the job. It runs the job's `demo/server.py` engine/handler on **127.0.0.1:8801**, with its own vLLM on **8001**, and stops both before twin1 starts or on exit/deadline.

Check progress (counts only; do not print requests or answers):

```bash
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'tail -n 30 /home/ubuntu/fact2-c1/fact2-nohup.log'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'cat /home/ubuntu/fact2-c1/gpu_job/fact2_c1/summary.json'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'find /home/ubuntu/fact2-c1/gpu_job/fact2_c1 -name COMPLETE -print'
```

Order: twin0 dev150 → HW1 206 → F2 batch → F2 live (general) → twin1 dev150 → HW1 206 → F2 batch. Every finished stage has `answers.jsonl` and `COMPLETE`; `summary.json` is replaced atomically after each. An interrupted stage has no `COMPLETE`; retain its partial outputs too. Retrieval caches stay in the isolated host job and may contain sealed text.

Live HTTP failures, invalid response statuses and request timeouts each produce one `status: "error"` row with `error_class`, without retry; subsequent questions continue while time remains. Summary `statuses.error` counts these failures (including flushed rows from an incomplete live stage). A live startup/client failure leaves that stage incomplete, cleans up its servers, updates the summary and continues twin1. The overall 21:30 deadline still stops the job.

Each stage's embedding, rerank and `llm1_host` stdout/stderr append to its own `stderr.log`; live server stdout/stderr and live-stage stderr are also retained there. `fact2.log` and the nohup log contain counts and fixed progress messages only. Diagnostics may contain sealed text: keep them private and fetch them with their stage directories using the commands below. Do not copy HW1/F2/live diagnostics into the repository or print them in public progress logs.

Fetch after completion or interruption, while the host is still on. The following commands fetch each stage separately; if a stage never started, its `scp` will report missing files. Keep that error and fetch the other existing stages. Sealed answers/requests never enter the repository.

```bash
mkdir -p /data/hw1-sealed/fact2_c1/twin0 /data/hw1-sealed/fact2_c1/twin1
mkdir -p /data/mvp8-sealed/fact2_c1/twin0 /data/mvp8-sealed/fact2_c1/twin1
mkdir -p /data/Dexmart/rag-post/gpu_job/fact2_c1/twin0 /data/Dexmart/rag-post/gpu_job/fact2_c1/twin1
scp -r -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/twin0/hw1 /data/hw1-sealed/fact2_c1/twin0/
scp -r -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/twin1/hw1 /data/hw1-sealed/fact2_c1/twin1/
scp -r -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/twin0/f2 /data/mvp8-sealed/fact2_c1/twin0/
scp -r -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/twin0/live /data/mvp8-sealed/fact2_c1/twin0/
scp -r -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/twin1/f2 /data/mvp8-sealed/fact2_c1/twin1/
scp -r -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/twin0/dev /data/Dexmart/rag-post/gpu_job/fact2_c1/twin0/
scp -r -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/twin1/dev /data/Dexmart/rag-post/gpu_job/fact2_c1/twin1/
scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/summary.json /data/Dexmart/rag-post/gpu_job/fact2_c1/
scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1:/home/ubuntu/fact2-c1/gpu_job/fact2_c1/fact2.log /data/Dexmart/rag-post/gpu_job/fact2_c1/
```

C1 uses the live DEMO settings: int4, tier **40**, max length **24576**. HW-1's sealed baseline used **48 / 32768**; report this setting difference with the 206 comparison. Status counts and top-10 agreement are operational measurements; answered correctness/errors still require independent judging (未經人工核對).
