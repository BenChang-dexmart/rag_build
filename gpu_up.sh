#!/usr/bin/env bash
# The one supported way to bring the GPU host up (Windows Git Bash only). Job logic stays in the launchers.
#   bash gpu_up.sh [until HH:MM, default now+90min]
#   bash gpu_up.sh --tunnel        reopen the 2222 tunnel window only (no AWS start)
# Windows laptop, Git Bash: the tunnel is a console window titled dexmart-ssh22 (laptop_win.sh). Closing it ends the tunnel;
# when the tunnel ends by itself the window stays, its title says DOWN, and it shows the reopen command.
# 1. AWS login checked first: an expired SSO token stops here with the login command (12-08: found only at boot).
# 2. start-instances is retried every 90 s while AWS answers InsufficientInstanceCapacity (10-28 x2, 12-08),
#    until the given time; any other error stops at once.
# 3. Waits for SSM Online, opens the ssh tunnel on 127.0.0.1:2222 (window dexmart-ssh22), waits for ssh.
# 4. Starts a GPU memory log on the host (/home/ubuntu/gpumem_<date>.csv, every 5 s) so tier claims are measured.
# Exit: 0 host up and ssh works; 1 gave up on capacity; 2 login expired; 3 other AWS error; 4 unsupported platform, ssh never came up, or port 2222 is taken.
# Tests: put a fake `aws` earlier on PATH (eval/sys1/test_laptop_win.py). Program names are literal so the CAN guard can read them.
set -uo pipefail
PATH="$PATH:$HOME/AppData/Local/Programs/SessionManagerPlugin/bin"  # appended: a test puts a fake aws earlier on PATH
ID=i-0c69a8517c63b94f1
A=(--profile isaac --region ap-northeast-1)
SSHO=(-p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10)
SELF=$(readlink -f "$0")
source /data/Dexmart/rag/laptop_win.sh || exit 4
if [ "${1:-}" = --tunnel-run ]; then  # inside the window
  tunnel_title dexmart-ssh22
  aws "${A[@]}" ssm start-session --target "$ID" \
    --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'
  tunnel_hold dexmart-ssh22 "bash $SELF --tunnel"
  exit 1
fi
if [ "${1:-}" = --tunnel ]; then
  tunnel_open dexmart-ssh22 "$SELF" 2222 || exit 4
  for _ in $(seq 1 30); do listening 2222 && { echo 'gpu_up: 127.0.0.1:2222 is listening'; exit 0; }; sleep 1; done
  echo 'gpu_up: 127.0.0.1:2222 is not listening; see the dexmart-ssh22 window'; exit 4
fi
UNTIL=$(date -d "${1:-+90 min}" +%s) || { echo "gpu_up: bad time '${1:-}'"; exit 3; }
RETRY_S=${GPU_UP_RETRY_S:-90}

for i in 1 2 3; do  # one failed call is not an expired login: the Wi-Fi drops now and then (12-27)
  aws "${A[@]}" sts get-caller-identity >/dev/null 2>&1 && break
  [ "$i" -lt 3 ] || { echo "gpu_up: AWS login expired, or no network. The operator runs:  aws sso login --profile isaac"; exit 2; }
  sleep "${GPU_UP_WAIT_S:-10}"
done
if listening 2222 && ! tunnel_alive dexmart-ssh22; then  # before the host costs anything
  echo "gpu_up: port 2222 is held by another program; host not started"; exit 4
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
tunnel() { tunnel_alive dexmart-ssh22 || tunnel_open dexmart-ssh22 "$SELF" 2222; }
for _ in $(seq 1 40); do
  tunnel
  if ssh "${SSHO[@]}" ubuntu@127.0.0.1 true 2>/dev/null; then
    ssh "${SSHO[@]}" ubuntu@127.0.0.1 "nohup nvidia-smi --query-gpu=timestamp,memory.used --format=csv -l 5 \
      > /home/ubuntu/gpumem_$(date +%Y%m%d_%H%M).csv 2>&1 < /dev/null & disown"
    echo "gpu_up: host up, ssh on 127.0.0.1:2222, GPU memory log started"; exit 0
  fi
  sleep "${GPU_UP_WAIT_S:-10}"
done
echo "gpu_up: ssh never came up; stop the host:  AWS_PROFILE=isaac aws ec2 stop-instances --instance-ids $ID --region ap-northeast-1"
exit 4
