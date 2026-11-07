# Fact-4 Sunday 2026-11-08 — PM/operator runbook

Developer preparation only; these boot/network commands have **not** been run. Run once after A's two-read labels and B's code are final and F3 is sealed. The host uses `/home/ubuntu/fact4/index_fact4`; neither checkout's `index_mvp3`, the DEMO installation, nor its venvs are rebuilt. The expected session is C1 + 30–60 minutes, roughly 3 hours / US$10. Reserve a generous deadline so F3 completes before it; the hard deadline still stops all model workers. An interrupted F3 is incomplete, never a new official first score and never automatically replayed.

Boot from a stopped instance (if currently stopping, first run the literal `ec2 wait instance-stopped` command below). AWS credentials must remain valid through fetch/stop. If needed, renew using `/home/ben/.local/bin/aws sso login --profile isaac` before starting. All command executables are literal; do not use an AWS/SSH command array or command-name variable (local CAN guard).

```bash
cd /data/Dexmart/rag-post
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --query 'Reservations[0].Instances[0].State.Name' --output text
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids i-0c69a8517c63b94f1
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 start-instances --instance-ids i-0c69a8517c63b94f1
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-running --instance-ids i-0c69a8517c63b94f1
```

Wait up to 5 minutes for SSM Online, as in `demo_lib.sh`. This block stops before tunnelling unless SSM actually reports Online.

```bash
for attempt in $(seq 1 60); do
  state=$(/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ssm describe-instance-information --filters Key=InstanceIds,Values=i-0c69a8517c63b94f1 --query 'InstanceInformationList[0].PingStatus' --output text) || break
  [ "$state" = Online ] && break
  sleep 5
done
[ "$state" = Online ]
```

Continue only on Online. Reuse an active `dexmart-ssh22` tunnel. Otherwise reset a failed unit and start the literal SSM command (no SendCommand is needed; SSH starts on boot).

```bash
systemctl --user is-active dexmart-ssh22
systemctl --user reset-failed dexmart-ssh22
systemd-run --user --quiet --unit=dexmart-ssh22 --setenv=PATH="$PATH" --setenv=HOME="$HOME" /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ssm start-session --target i-0c69a8517c63b94f1 --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'
ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 ubuntu@127.0.0.1 true
```

Pack on CPU only. `--list` and both `--dry-run` commands never open sealed inputs or run network/GPU commands. Real packing is for the PM/operator: it reads F3/F2/206, requires F3 ≥200, F2 ≥200, HW1 exactly 206 and dev150 exactly 150, and exclusively creates a private archive outside the repository. Replace only the F3 pathname if the final sealed file has a different name. The archive includes current `corpus_v3/src` plus build scripts, not the old generated markdown, chunks, embeddings or scores; it dereferences the worktree's source links into regular archive files. Do not pack until A/B are final.

```bash
bash gpu_fact4.sh --dry-run
bash fact4_watch.sh --dry-run
bash gpu_pack.sh fact4 --list
bash gpu_pack.sh fact4 --f3 /data/mvp9-sealed/mvp9_holdout.jsonl --f2 /data/mvp8-sealed/mvp8_holdout.jsonl --hw1 /data/hw1-sealed/hw1_holdout.jsonl --out /data/mvp9-sealed/fact4_job.tgz
scp -P 2222 -i ~/.ssh/isaac_gpu /data/mvp9-sealed/fact4_job.tgz ubuntu@127.0.0.1:/home/ubuntu/fact4_job.tgz
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'sudo systemctl stop dexmart-demo'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'systemctl is-active dexmart-demo'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'mkdir -m 700 /home/ubuntu/fact4 && tar xzf /home/ubuntu/fact4_job.tgz -C /home/ubuntu/fact4'
```

`is-active` must say inactive (exit 3 is expected). `mkdir` must succeed: never delete/reuse an existing job or retry an F3 partial pass. The runner rejects active/unknown DEMO state, wrong host job directory, any job symlink, an existing index, and a prior output directory. It uses the existing DEMO venvs only as executable dependencies with bytecode disabled, offline HF loading, and no installation or downloads. The index is built with the same ingest + pinned metadata steps as `mvp_index.build()`, explicitly bound to `index_fact4` before retrieval consumers import. Both embedding lanes fully process the packed corpus; initial index construction also builds F3 query representations. Every rerank pair must be scored before generation. Order: index → F3 first score → F2 **修正後** → HW1 206 → dev150; TWIN=0, rule routing, fact only, int4 tier 40 / max length 24576, no live server.

Example deadline below assumes launch sufficiently early on 11/8. Adjust it before launch to allow the entire F3 first pass (budget ~3 hours for all five stages; reserve extra time). Host output is detached from SSH; start the local watcher immediately. The watcher survives terminal closure through systemd. It polls every 2 minutes; no manual monitoring is required.

```bash
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'cd /home/ubuntu/fact4 && nohup bash gpu_fact4.sh 2026-11-08T22:00+08:00 > fact4-nohup.log 2>&1 < /dev/null &'
systemd-run --user --unit=fact4-watch --setenv=PATH="$PATH" --setenv=HOME="$HOME" /bin/bash /data/Dexmart/rag-post/fact4_watch.sh
```

Each stage retains `STARTED`, its private `stderr.log`, partial artifacts, and `COMPLETE` only after successful completion. `summary.json` is replaced atomically after each stage and on exit. The supervising shell writes atomic `DONE` on success/error/deadline and then schedules `sudo shutdown -h +15`; this fallback stays armed during fetch. A preflight refusal before taking ownership does not shut down the DEMO. `DONE` means terminated, not passed: inspect its exit status and the five COMPLETE states. No automatic retries/resume of model stages.

Watcher destinations:

| Host data | Local destination |
| --- | --- |
| f3 and index build diagnostics (may contain F3 text) | `/data/mvp9-sealed/fact4/` |
| f2, including requests, generations, stderr | `/data/mvp8-sealed/fact4/` |
| hw1, including requests, generations, stderr | `/data/hw1-sealed/fact4/` |
| dev, counts-only summary, public job/shutdown logs, host DONE | `rag-post/gpu_job/fact4/` |

Retrieval caches stay private on the host; never copy the entire job/index into the repository. Transfers are bounded to 2 minutes each (4 groups, under the host's +15 minute window). A failed transfer is recorded as `fetch_status=partial`; it still stops the instance. Continuous SSH failure for 20 minutes also triggers stop. The watcher calls the following literal commands, retries AWS failures every minute, and writes `gpu_job/fact4/WATCH_DONE` atomically **only after stopped is confirmed**, with start/detection/stop-request/stopped UTC timestamps and fetch status. Shutdown errors are retained in host `shutdown.log`; the watcher is the independent fallback.

```bash
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 stop-instances --instance-ids i-0c69a8517c63b94f1
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids i-0c69a8517c63b94f1
```

Acceptance remains external judging: F3 first score n≥200, answered ≥95%, factual errors ≤0.5%, high-risk errors 0. F2 is 修正後 only. Regression baseline is **Fact-2 C1 twin0**, dev150 150/150 and 206 200/206, 0 errors. Chunk IDs on labelled pages may change; page-level comparisons must record that. No acceptance result is inferred from COMPLETE or DONE.
