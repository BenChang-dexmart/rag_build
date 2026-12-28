# Laptop side under Git Bash on Windows (sourced by gpu_up.sh and eval/sys1/demo_up.sh). Not for the AWS host.
# A tunnel is one console window (conhost.exe) running `bash SCRIPT --tunnel-run NAME`. Its processes are the ones attached to
# that console, plus the exact launcher commands and their descendants. Parent
# ids alone are not enough: Git Bash starts its own programs (ssh) through a process that exits, which breaks the chain.
# When the tunnel ends, the window stays open, its title says DOWN, and it shows the command that reopens it.

case "$(uname -s)" in
  MINGW*|MSYS*) ;;
  *) echo "This launcher requires Git Bash on Windows." >&2; return 1 ;;
esac

python3() { PYTHONUTF8=1 /data/Dexmart/rag/.venv/Scripts/python.exe "$@"; }  # the python3 on PATH is the Microsoft Store stub; UTF-8 as on Linux

_TUNNEL_PY='
import os, subprocess, sys, time, psutil
act, args = sys.argv[1], sys.argv[2:]
me = psutil.Process()
skip = {me.pid, *(p.pid for p in me.parents())}
CONSOLE = """
import ctypes, os, sys
k = ctypes.windll.kernel32
k.FreeConsole()
if k.AttachConsole(int(sys.argv[1])):
    a = (ctypes.c_ulong * 512)()
    print(*[x for x in a[:min(k.GetConsoleProcessList(a, 512), 512)] if x != os.getpid()])
"""

def held(ports):
    return {c.laddr.port: c.pid for c in psutil.net_connections("tcp")
            if c.status == psutil.CONN_LISTEN and c.laddr.port in ports}

def marked(p):
    exe = p.name().lower()
    if exe not in ("bash.exe", "conhost.exe"):
        return False
    argv = p.cmdline()
    if exe == "conhost.exe":
        argv = argv[1:]
    return (len(argv) == 4 and os.path.basename(argv[0]).lower() in ("bash", "bash.exe")
            and os.path.basename(argv[1]) in ("gpu_up.sh", "demo_up.sh")
            and argv[2:] == ["--tunnel-run", os.environ["TUNNEL_NAME"]])

def console(pid):  # the processes attached to the console of pid; asked by a child, which has to give up its own console
    r = subprocess.run([sys.executable, "-c", CONSOLE, str(pid)], stdin=subprocess.DEVNULL, capture_output=True, text=True, creationflags=8)
    return {int(x) for x in r.stdout.split()}

def tree():  # (marked processes, all processes of the window)
    roots = {}
    for p in psutil.process_iter(["name"]):  # command lines of protected processes are slow to ask for
        try:
            if marked(p):  # also a parent of this program (reap runs in the window): it leads to the console
                roots[p.pid] = p
        except psutil.Error:
            pass
    procs = {pid: p for pid, p in roots.items() if pid not in skip}
    for p in roots.values():
        try:
            if p.name().lower() != "bash.exe" or not p.is_running():
                continue
            candidates = {}
            for pid in console(p.pid) - skip - roots.keys():
                try:
                    candidates[pid] = psutil.Process(pid)
                except psutil.Error:
                    pass
            still_attached = console(p.pid)
            if p.is_running():
                procs.update((pid, q) for pid, q in candidates.items() if pid in still_attached and q.is_running())
        except psutil.Error:
            pass
    for p in list(procs.values()):
        try:
            procs.update((k.pid, k) for k in p.children(recursive=True) if k.pid not in skip)
        except psutil.Error:
            pass
    return set(roots), procs

def kill(procs):
    for p in procs:
        try:
            p.kill()
        except psutil.Error:
            pass
    psutil.wait_procs(procs, timeout=10)

def describe(pid):
    try:
        p = psutil.Process(pid)
        cmd = " ".join(p.cmdline())[:160]
        return f"pid {pid} {p.name()}: {cmd}"
    except psutil.Error:
        return f"pid {pid}"

def pname(p):
    try:
        return p.name().lower()
    except psutil.Error:
        return None

if act == "listening":
    sys.exit(0 if held({int(args[0])}) else 1)
if act == "alive":  # a program runs in the window besides its console and its bash
    roots, procs = tree()
    sys.exit(0 if any(pid not in roots and pname(p) not in (None, "conhost.exe") for pid, p in procs.items()) else 1)
if act == "reap":  # everything the window started, the window itself stays
    roots, procs = tree()
    kill([p for pid, p in procs.items() if pid not in roots and pname(p) not in (None, "conhost.exe")])
    sys.exit(0)
if act == "close":
    ports, ok = {int(p) for p in args}, True
    for _ in range(5):
        procs = tree()[1]
        if not procs:
            break
        kill(list(procs.values()))
    left = tree()[1]
    for pid in left:
        print(f"tunnel: STILL RUNNING after kill: {describe(pid)}", file=sys.stderr)
    end = time.time() + 10
    while held(ports) and time.time() < end:
        time.sleep(0.5)
    for port, pid in held(ports).items():
        print(f"tunnel: port {port} is still held by a program that is not this tunnel (left alone): {describe(pid)}",
              file=sys.stderr)
    sys.exit(1 if left or held(ports) else 0)
sys.exit(f"unknown action {act}")
'
_tunnel() { TUNNEL_NAME="$2" python3 -c "$_TUNNEL_PY" "$1" "${@:3}"; }

listening() { _tunnel listening - "$1"; }        # PORT: something listens on it (IPv4 or IPv6)
tunnel_alive() { _tunnel alive "$1"; }           # NAME: its window runs a tunnel program
tunnel_close() { _tunnel close "$@"; }           # NAME PORT...: kill the window's whole tree; fails if a PORT stays held
tunnel_open() {                                  # NAME SCRIPT PORT...: close the old window, open a new one
  local name=$1 script=$2
  tunnel_close "$name" "${@:3}" || { echo "tunnel: $name not opened"; return 1; }
  python3 -c 'import subprocess, sys; subprocess.Popen(["conhost.exe", *sys.argv[1:]], creationflags=0x208)' \
    "$(cygpath -w /usr/bin/bash)" "$(cygpath -w "$script")" --tunnel-run "$name" || return 1
  for _ in $(seq 1 20); do tunnel_alive "$name" && break; sleep 0.5; done  # until its program runs: a caller asking at once would reopen it
  echo "tunnel $name opened (a console window titled $name)"
}

tunnel_title() { printf '\033]0;%s\007' "$1"; }  # inside the window
tunnel_hold() {                                  # NAME REOPEN: inside the window, after the tunnel ended
  local rc=$?
  _tunnel reap "$1"
  tunnel_title "$1 DOWN"
  printf '\n%s  TUNNEL %s IS DOWN (exit %s). Its ports are released.\nReopen it from Git Bash:  %s\n' \
    "$(date +%H:%M:%S)" "$1" "$rc" "$2"
  printf 'Closing this window changes nothing else.\n'
  read -r _ || true
}
