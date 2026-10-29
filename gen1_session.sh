#!/usr/bin/env bash
# Generation-1: ONE local command per host session (MILESTONES Generation-1 item 24; PROCESS-ISSUES #4; approval under H-1).
# The operator boots the instance, opens the SSM shell and the SSM port-forward (docs/GPU-RUNBOOK.md steps 1-4, port 2222),
# then runs, from /data/Dexmart/rag on this machine:
#   ./gen1_session.sh <boot1|dev2|dev3|cpu|l4|sealed> <deadline, e.g. 2026-10-30T21:30+08:00>
# It packs the job (pack-check: dev texts; sealed texts only for phases whose freezes allow), uploads with scp, starts
# gpu_gen1.sh on the host under systemd-run --user (nohup fallback), polls the counts-only status file, downloads the
# result tarballs, runs the local hook between groups, cleans the host and prints the cleanup proof. Stopping the instance
# stays with the operator (decision 6). Never prints question text, decisions or verdicts.
set -uo pipefail
cd "$(dirname "$0")"
S=${1:?session: boot1, dev2, dev3, cpu, l4 or sealed}
DEADLINE=${2:?deadline, e.g. 2026-10-30T21:30+08:00}
case "$S" in boot1|dev2|dev3|cpu|l4|sealed) ;; *) echo "usage: $0 <boot1|dev2|dev3|cpu|l4|sealed> <deadline>"; exit 1 ;; esac
PY=.venv/bin/python
KEY=${GEN1_SSH_KEY:-$HOME/.ssh/isaac_gpu}
OPTS=(-o ServerAliveInterval=30 -o ServerAliveCountMax=6 -o StrictHostKeyChecking=accept-new -i "$KEY")
SSH() { ssh -p 2222 "${OPTS[@]}" ubuntu@localhost "$@"; }
SCP() { scp -P 2222 "${OPTS[@]}" "$@"; }
END=$($PY -c "import gen1_host as h; print(int(h.deadline_ts('$DEADLINE')))")

SSH true || { echo "no SSH through the port-forward on localhost:2222 (runbook steps 2-4)"; exit 1; }
echo "== cleanup first if the last session left anything (item 25: missing cleanup proof)"
SSH 'ls -a ~/rag 2>/dev/null | tr "\n" " "; echo'
$PY gen1_host.py estimate "$S" | tail -n +1 >/dev/null && echo "estimate written (gpu_job/gen1_estimates.json); price: verify from the AWS public price list"
NG=$($PY -c "import gen1_host as h; print(len(h.SESSIONS['$S']['groups']))")
for G in $(seq 0 $((NG - 1))); do
  # host state first (linger keeps jobs alive across runs of this script): DONE, RUN:<group running> or RUN:none.
  # An SSH failure refuses (fail closed); a running job of this session is watched, never joined by a second one.
  ST=$(SSH "if test -f ~/rag/gpu_job/done/group$G; then echo DONE; else R=\$(pgrep -af '^[^ ]*bash [^ ]*gpu_gen1[.]sh $S [0-9]+ ' | awk '{print \$5}' | head -1); echo RUN:\${R:-none}; fi") \
    || { echo "SSH FAILED: nothing started (re-run when the tunnel is back)"; exit 1; }
  case "$ST" in
    DONE|RUN:none|RUN:$G) ;;
    RUN:*) echo "group ${ST#RUN:} of $S is running on the host: group $G not started; skipping to it"; continue ;;
    *) echo "unexpected host state '$ST': nothing started"; exit 1 ;;
  esac
  if [ "$ST" = DONE ]; then
    echo "group $G already done on the host: fetching its results"
  elif [ "$ST" = "RUN:$G" ]; then
    echo "group $G already running on the host: not re-uploading or restarting; watching it"
  else
  if [ "$G" -gt 0 ]; then $PY gen1_host.py hook "$S" "$G" || { echo "HOOK FAILED: group $G not started"; break; }; fi
  TGZ=$($PY gen1_host.py pack "$S" --group "$G" | tail -1) || { echo "PACK REFUSED"; exit 1; }
  [ -f "$TGZ" ] || { echo "PACK REFUSED"; exit 1; }
  $PY -c "import gen1_host as h, sys; sys.exit(0 if h.p7_allowed()[0] else 1)" && SSH 'mkdir -p ~/rag/gpu_job && touch ~/rag/gpu_job/gen1_p7_allowed'
  sha256sum "$TGZ"
  SCP "$TGZ" ubuntu@localhost: || { echo "UPLOAD FAILED"; exit 1; }
  B=$(basename "$TGZ")
  SSH "mkdir -p ~/rag && tar xzf ~/$B -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && rm -f gpu_job/done/group$G && \
       sudo loginctl enable-linger ubuntu && \
       (systemd-run --user --collect --unit gen1-$S-g$G bash gpu_gen1.sh $S $G $DEADLINE 2>/dev/null || \
        (nohup bash gpu_gen1.sh $S $G $DEADLINE >/dev/null 2>&1 &)) && echo started" || { echo "START FAILED"; exit 1; }
  # without linger the user manager (and the job) dies with the starting SSH session: check the job is alive
  sleep 30
  AL=$(SSH "pgrep -f '^[^ ]*bash [^ ]*gpu_gen1[.]sh $S $G ' >/dev/null || test -f ~/rag/gpu_job/done/group$G && echo ALIVE || echo DEAD") \
    || { echo "SSH FAILED during the alive check: the job may be running; no cleanup (re-run this script when the tunnel is back)"; exit 1; }
  if [ "$AL" = DEAD ]; then
    echo "JOB NOT RUNNING on host 30 s after start: last log lines (counts only) follow; fetching what exists, then cleanup"
    SSH "tail -n 20 ~/rag/gpu_job/out/gen1_${S}_g${G}.log 2>/dev/null || echo 'no log (check: loginctl show-user ubuntu -p Linger)'"
    JOBFAIL=1
  fi
  fi
  while [ -z "${JOBFAIL:-}" ]; do
    SSH "test -f ~/rag/gpu_job/done/group$G" && break
    sleep 60
    SSH "cat ~/rag/gpu_job/out/gen1_status.json 2>/dev/null" | $PY gen1_host.py show-status - 2>/dev/null
    SSH "test -f ~/rag/gpu_job/done/group$G" && break
    [ "$(date +%s)" -gt $((END + 900)) ] && { echo "deadline + 15 min: stop polling, fetch what exists"; break; }
  done
  mkdir -p gpu_job/back_tgz
  SCP "ubuntu@localhost:rag/gpu_job/gen1_*_result.tgz" gpu_job/back_tgz/ || echo "DOWNLOAD FAILED (re-run this script: done phases are skipped)"
  $PY gen1_host.py unpack gpu_job/back_tgz/gen1_*_result.tgz
  [ -n "${JOBFAIL:-}" ] && { echo "later groups not started (job failure above)"; break; }
done

echo "== host cleanup (questions, outputs, packages deleted; venvs, llama.cpp build and model cache kept)"
SSH 'find ~/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm ! -name llama.cpp -exec rm -rf {} + ; rm -f ~/gen1_*_job.tgz
     sudo systemctl disable ssh.socket >/dev/null 2>&1
     echo "== ls -a"; ls -a ~/rag
     echo "== model cache"; ls ~/.cache/huggingface/hub 2>/dev/null
     echo "== ssh.socket"; systemctl is-enabled ssh.socket
     (nohup sh -c "sleep 3; sudo systemctl stop ssh" >/dev/null 2>&1 &)' | tee "gpu_job/out/gen1_${S}_cleanup.txt"
$PY gen1_host.py cleanup-proof "gpu_job/out/gen1_${S}_cleanup.txt" || echo "CLEANUP PROOF INCOMPLETE: the next boot runs cleanup first"
echo "== now stop the instance (operator) and confirm 'stopped':"
echo "   aws ec2 stop-instances --instance-ids i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1"
echo "   aws ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1 --query 'Reservations[0].Instances[0].State.Name'"
