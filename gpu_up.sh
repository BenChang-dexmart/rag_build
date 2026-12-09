#!/usr/bin/env bash
# The one supported way to bring the GPU host up (laptop side). Job logic stays in the launchers.
#   bash gpu_up.sh [until HH:MM, default now+90min]
# 1. AWS login checked first: an expired SSO token stops here with the login command (12-08: found only at boot).
# 2. start-instances is retried every 90 s while AWS answers InsufficientInstanceCapacity (10-28 x2, 12-08),
#    until the given time; any other error stops at once.
# 3. Waits for SSM Online, opens the ssh tunnel on 127.0.0.1:2222 (systemd unit dexmart-ssh22), waits for ssh.
# 4. Starts a GPU memory log on the host (/home/ubuntu/gpumem_<date>.csv, every 5 s) so tier claims are measured.
# Exit: 0 host up and ssh works; 1 gave up on capacity; 2 login expired; 3 other AWS error; 4 ssh never came up.
# Tests: put a fake `aws` earlier on PATH. Program names are literal so the CAN guard can read them.
set -uo pipefail
PATH="$PATH:/home/ben/.local/bin"   # aws lives here; a test puts a fake aws earlier on PATH
ID=i-0c69a8517c63b94f1
A=(--profile isaac --region ap-northeast-1)
SSHO=(-p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10)
UNTIL=$(date -d "${1:-$(date -d '+90 min' +%H:%M)}" +%s) || { echo "gpu_up: bad time '${1:-}'"; exit 3; }
RETRY_S=${GPU_UP_RETRY_S:-90}

if ! aws "${A[@]}" sts get-caller-identity >/dev/null 2>&1; then
  echo "gpu_up: AWS login expired. The operator runs:  aws sso login --profile isaac"; exit 2
fi
while :; do
  out=$(aws "${A[@]}" ec2 start-instances --instance-ids "$ID" \
        --query 'StartingInstances[0].CurrentState.Name' --output text 2>&1)
  case "$out" in
    pending|running) echo "$(date +%H:%M:%S) gpu_up: host $out"; break ;;
    *InsufficientInstanceCapacity*)
      echo "$(date +%H:%M:%S) gpu_up: AWS has no free host (InsufficientInstanceCapacity)"
      [ "$(date +%s)" -ge "$UNTIL" ] && { echo "gpu_up: gave up at $(date +%H:%M); nothing is billed"; exit 1; }
      sleep "$RETRY_S" ;;
    *) echo "gpu_up: start-instances failed: $out"; exit 3 ;;
  esac
done
aws "${A[@]}" ec2 wait instance-running --instance-ids "$ID" || exit 3
for _ in $(seq 1 60); do
  s=$(aws "${A[@]}" ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" \
      --query 'InstanceInformationList[0].PingStatus' --output text 2>/dev/null)
  [ "$s" = Online ] && break; sleep 5
done
tunnel() {
  systemctl --user is-active --quiet dexmart-ssh22 && return
  systemctl --user reset-failed dexmart-ssh22 2>/dev/null
  systemd-run --user --quiet --unit=dexmart-ssh22 --setenv=PATH="$PATH" --setenv=HOME="$HOME" \
    /home/ben/.local/bin/aws "${A[@]}" ssm start-session --target "$ID" \
    --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'
}
for _ in $(seq 1 40); do
  tunnel
  if ssh "${SSHO[@]}" ubuntu@127.0.0.1 true 2>/dev/null; then
    ssh "${SSHO[@]}" ubuntu@127.0.0.1 "nohup nvidia-smi --query-gpu=timestamp,memory.used --format=csv -l 5 \
      > /home/ubuntu/gpumem_$(date +%Y%m%d_%H%M).csv 2>&1 < /dev/null & disown"
    echo "gpu_up: host up, ssh on 127.0.0.1:2222, GPU memory log started"; exit 0
  fi
  sleep 10
done
echo "gpu_up: ssh never came up; stop the host:  AWS_PROFILE=isaac aws ec2 stop-instances --instance-ids $ID --region ap-northeast-1"
exit 4
