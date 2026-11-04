#!/usr/bin/env bash
# Reason-1 GPU run (laptop): boot, open the ssh tunnel, upload the pack, stop the demo service, start gpu_reason1.sh
# in the background. Literal commands (no demo_lib variables) so the CAN guard can read them.
# Progress / results: reason1_gpu_fetch.sh [get]. Stop the host: demo_down.sh.
set -uo pipefail
cd "$(dirname "$0")"
ID=i-0c69a8517c63b94f1
aws --profile isaac --region ap-northeast-1 sts get-caller-identity >/dev/null 2>&1 || aws sso login --profile isaac || exit 1
aws --profile isaac --region ap-northeast-1 ec2 start-instances --instance-ids "$ID" >/dev/null || exit 1
aws --profile isaac --region ap-northeast-1 ec2 wait instance-running --instance-ids "$ID" || exit 1
for i in $(seq 1 60); do
  s=$(aws --profile isaac --region ap-northeast-1 ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" \
      --query 'InstanceInformationList[0].PingStatus' --output text 2>/dev/null)
  [ "$s" = Online ] && break; sleep 5
done
systemctl --user is-active --quiet dexmart-ssh22 || { systemctl --user reset-failed dexmart-ssh22 2>/dev/null
  systemd-run --user --quiet --unit=dexmart-ssh22 --setenv=PATH="$PATH" --setenv=HOME="$HOME" \
    /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ssm start-session --target "$ID" \
    --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'; }
for i in $(seq 1 60); do ssh -p 2222 -i ~/.ssh/isaac_gpu -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 ubuntu@localhost true 2>/dev/null && break; sleep 5; done
scp -P 2222 -i ~/.ssh/isaac_gpu gpu_job/mvp3_job.tgz ubuntu@localhost: || exit 1
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost "mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && rm -f ~/mvp3_job.tgz ~/rag/.demo_pack ~/chain.done \
  && sudo systemctl stop dexmart-demo && cd ~/rag \
  && (MODEL=qwen3.6-27b-int4 TIER=40 SHEET=0 DEXRAG_GRAPH=${GRAPH:-0} DEXRAG_GRAPH2=${GRAPH2:-0} ONLY_OFF=${ONLY_OFF:-0} TAG=${TAG:-} nohup bash gpu_reason1.sh > ~/reason1.log 2>&1 &) && echo started"
