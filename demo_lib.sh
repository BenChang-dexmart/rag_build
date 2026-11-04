# Shared by demo_up.sh and demo_down.sh (sourced). Tunnels run as systemd --user units: they survive closing the
# terminal window, and stopping a unit also ends its session-manager-plugin child.
ID=i-0c69a8517c63b94f1
AWS=(aws --profile isaac --region ap-northeast-1)
KEY=~/.ssh/isaac_gpu
SSHO=(-p 2222 -i "$KEY" -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 -o ConnectTimeout=10)
SSH=(ssh "${SSHO[@]}" ubuntu@localhost)

say() { printf '%s\n' "$*"; }

login() {  # SSO credentials expire; renew in the browser when needed
  "${AWS[@]}" sts get-caller-identity >/dev/null 2>&1 && return
  say "   AWS 登入已過期，開瀏覽器重新登入…"
  aws sso login --profile isaac || { say "!! AWS 登入失敗"; return 1; }
}

state() { "${AWS[@]}" ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].State.Name' --output text; }

boot() {
  case "$(state)" in
    running) ;;
    stopping) say "   主機正在關機，等它關好再開…"; "${AWS[@]}" ec2 wait instance-stopped --instance-ids "$ID"
              "${AWS[@]}" ec2 start-instances --instance-ids "$ID" >/dev/null ;;
    *) "${AWS[@]}" ec2 start-instances --instance-ids "$ID" >/dev/null ;;
  esac
  "${AWS[@]}" ec2 wait instance-running --instance-ids "$ID" || return 1
  say "   等主機的 SSM 上線（最多 5 分鐘）…"
  local i out
  for i in $(seq 1 60); do
    out=$("${AWS[@]}" ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" \
          --query 'InstanceInformationList[0].PingStatus' --output text 2>&1)
    [ "$out" = Online ] && break
    case "$out" in *rror*|*enied*) say "!! SSM 查詢失敗：$out"; return 1 ;; esac
    sleep 5
  done
  [ "$out" = Online ] || { say "!! 5 分鐘內 SSM 沒有上線"; return 1; }
  out=$("${AWS[@]}" ssm send-command --instance-ids "$ID" --document-name AWS-RunShellScript \
        --parameters 'commands=["systemctl start ssh"]' --output text --query Command.CommandId 2>&1) \
    || say "   （無法自動啟動 SSH：$out）"
}

tunnel22() {  # SSM port forward 22 -> localhost:2222, then wait for ssh (up to 5 minutes)
  systemctl --user is-active --quiet dexmart-ssh22 || {
    systemctl --user reset-failed dexmart-ssh22 2>/dev/null
    systemd-run --user --quiet --unit=dexmart-ssh22 --setenv=PATH="$PATH" --setenv=HOME="$HOME" \
      "$(command -v aws)" "${AWS[@]:1}" ssm start-session --target "$ID" --document-name AWS-StartPortForwardingSession \
      --parameters 'portNumber=22,localPortNumber=2222'
  }
  local i
  for i in $(seq 1 60); do "${SSH[@]}" true 2>/dev/null && return 0; sleep 5; done
  say "!! SSH 連不上。請在 SSM shell 執行一次：sudo systemctl enable --now ssh"
  return 1
}

stop_tunnels() {
  systemctl --user stop dexmart-web dexmart-ssh22 2>/dev/null
  systemctl --user reset-failed dexmart-web dexmart-ssh22 2>/dev/null
  return 0
}
