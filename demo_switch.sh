#!/usr/bin/env bash
# Laptop orchestrator. Run as a file via systemd-run --user, after AWS SSO login.
set -euo pipefail
cd /data/Dexmart/rag-post
if [ "${1:-}" = --dry-run ]; then
  echo 'Offline dry-run: pack= gpu_job/mvp3_job_demo_2997be4.tgz; rollback pack untouched'
  echo '/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 start-instances --instance-ids i-0c69a8517c63b94f1'
  echo 'Literal aws wait instance-running; systemd-run dexmart-ssh22 using literal /home/ben/.local/bin/aws ssm start-session'
  echo 'Start independent watcher via systemd-run before upload; wait SSH; scp new pack + host scripts; nohup host rehearsal'
  bash gpu_demo_rehearsal.sh --dry-run
  bash demo_switch_watch.sh --dry-run
  exit
fi
[ "$#" = 1 ] || { echo 'usage: demo_switch.sh <ISO deadline <=21:30 Taiwan> | --dry-run'; exit 2; }
deadline=$1
end=$(python3 demo_switch.py deadline "$deadline")
[ "$((end - $(date +%s)))" -gt 1800 ] || { echo 'allow at least 30min before deadline'; exit 1; }
[ -s gpu_job/mvp3_job_demo_2997be4.tgz ]
# Validate the operator-provided string before it is sent in a remote command.
[[ "$deadline" =~ ^[0-9T:+.-]+$ ]] || exit 2
[ ! -e gpu_job/demo_2997be4 ] || { echo 'preserve prior result directory; archive it before a new run'; exit 1; }
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 sts get-caller-identity >/dev/null
booted=0
fail_stop() {
  status=$?
  trap - EXIT INT TERM
  if [ "$status" != 0 ] && [ "$booted" = 1 ]; then
    /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 stop-instances --instance-ids i-0c69a8517c63b94f1
    /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids i-0c69a8517c63b94f1
  fi
  exit "$status"
}
trap fail_stop EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
state=$(/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --query 'Reservations[0].Instances[0].State.Name' --output text)
booted=1
if [ "$state" = stopping ]; then
  /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids i-0c69a8517c63b94f1
fi
if [ "$state" != running ] && [ "$state" != pending ]; then
  /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 start-instances --instance-ids i-0c69a8517c63b94f1
fi
# Watcher owns stopping even if this process disappears during upload/launch.
systemctl --user reset-failed dexmart-demo2997-watch 2>/dev/null || true
systemd-run --user --unit=dexmart-demo2997-watch --setenv=PATH="$PATH" \
  /bin/bash /data/Dexmart/rag-post/demo_switch_watch.sh "$deadline"
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-running --instance-ids i-0c69a8517c63b94f1
# Starting a tunnel before SSM registers can leave a failed unit for the
# entire SSH retry loop. Wait for Online with the same literal CLI as boot.
online=0
for attempt in $(seq 1 60); do
  ping=$(/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ssm describe-instance-information \
    --filters Key=InstanceIds,Values=i-0c69a8517c63b94f1 --query 'InstanceInformationList[0].PingStatus' --output text)
  if [ "$ping" = Online ]; then online=1; break; fi
  sleep 5
done
[ "$online" = 1 ] || { echo 'SSM did not register within 5min'; exit 1; }
systemctl --user reset-failed dexmart-ssh22 2>/dev/null || true
systemctl --user is-active --quiet dexmart-ssh22 || systemd-run --user --unit=dexmart-ssh22 \
  --setenv=PATH="$PATH" /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 \
  ssm start-session --target i-0c69a8517c63b94f1 --document-name AWS-StartPortForwardingSession \
  --parameters 'portNumber=22,localPortNumber=2222'
ready=0
for attempt in $(seq 1 120); do
  if ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o StrictHostKeyChecking=accept-new \
      -o ConnectTimeout=5 ubuntu@127.0.0.1 true; then ready=1; break; fi
  sleep 5
done
[ "$ready" = 1 ]
ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 ubuntu@127.0.0.1 \
  'test ! -e /home/ubuntu/demo_2997be4 && mkdir /home/ubuntu/demo_2997be4_upload'
timeout --kill-after=5s 600s scp -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
  -o ServerAliveInterval=10 -o ServerAliveCountMax=3 gpu_job/mvp3_job_demo_2997be4.tgz \
  demo_switch.py demo_switch_host.sh gpu_demo_rehearsal.sh ubuntu@127.0.0.1:/home/ubuntu/demo_2997be4_upload/
ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 ubuntu@127.0.0.1 \
  "nohup bash /home/ubuntu/demo_2997be4_upload/gpu_demo_rehearsal.sh '$deadline' </dev/null >/home/ubuntu/demo_2997be4_launch.log 2>&1 &"
echo 'Started; systemctl --user status dexmart-demo2997-watch; results -> gpu_job/demo_2997be4/'
