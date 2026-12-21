#!/usr/bin/env python3
"""Host side of eval/sys1/demo_up.sh: installs the service for a live demo and leaves it running.

  demo_host.py settings [KEY=VALUE ...]                                    laptop: checks the --set values only
  demo_host.py up --work DIR --engine DIR --commit SHA [--set K=V ...]     host, detached; --redeploy: vLLM keeps running

eval/run2/s5.py's preflight and install.sh (as conc.py), with concurrency 4 and the settings already in the first release.
Then the demo account, the HTTP bridge and three development questions. <work>/RESULT is written last: `ok` or `failed ...`.
It never stops the service or the host: demo_up.sh does that when RESULT is not `ok`.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "run2")]

import s5  # noqa: E402
from deploy.config import T48  # noqa: E402

G = s5.G
CONCURRENCY = 4
WEB, BRIDGE = "dexmart-rag-web.service", "dexrag-demo-bridge.service"
ACCOUNTS = {"demo": "展示帳號", "democheck": "Demo check"}  # both staff / L3, as trial users; democheck asks the three questions
ASK_IDS = ("mvp3-189", "mvp3-203", "dt-026")  # one-value lookups, answered in every group of run-3156e30
LIMIT_MIN = 35


def settings(pairs: list[str]) -> dict:
    out = {}
    for p in pairs:
        k, eq, v = p.partition("=")
        if not eq or not k.startswith("DEXRAG_") or k not in T48["env"]:
            raise SystemExit(f"demo refused: --set {p}: this commit's deploy/config.py has no such DEXRAG_ setting")
        out[k] = v
    return out


class Demo(s5.S5):
    def up(self, env: dict, redeploy: bool) -> None:
        if not redeploy:
            self.guard()
        self.step("preflight", self.p_preflight)
        conf = json.loads(self.conf_path.read_text()) | {"concurrency": CONCURRENCY, "env": env}
        self.conf_path.write_text(json.dumps(conf, indent=1) + "\n")
        if redeploy:
            old = json.loads((G.OPT / "t48-config.json").read_text())
            if any(old[k] != conf[k] for k in ("llm_model", "vllm_args")):
                raise G.Refused("this commit starts vLLM differently: --down, then a full start")
            self.h.sudo("systemctl", "stop", s5.WORKER, timeout=420)  # its GPU memory is needed by the install's warm load
        self.step("install", self.p_install)  # ends with `systemctl start` of every unit
        if redeploy:
            self.h.sudo("systemctl", "restart", WEB)
        self.step("start", self.p_start)
        self.h.sudo("systemctl", "stop", BRIDGE, check=False)
        self.h.sudo("systemd-run", "--quiet", "--collect", f"--unit={BRIDGE}", "--uid=ubuntu", "-p", "Restart=always", "-p", "RestartSec=2",
                    "/usr/bin/python3", str(self.work / "demo_bridge.py"), "serve", G.CA)
        self.step("questions", self.p_questions)

    def step(self, name: str, f) -> None:
        self.say(f"{name}: start")
        self.save(name, f())
        self.say(f"{name}: complete")

    def p_start(self) -> dict:
        out = {"ready_after_s": self.wait_ready(1200)}
        cr = self.creds() if (self.priv / "creds.json").exists() else {}
        for user, display in ACCOUNTS.items():
            if user not in cr:
                self.ensure_user(cr, user, display, "staff", "L3")
        return out

    def p_questions(self) -> dict:
        c = self.client("democheck")
        desk = json.loads(self.conf_path.read_text())["env"].get("DEXRAG_DESK") == "1"
        if bool(c.get("/api/session").json().get("desk")) != desk:
            raise G.HostError("/api/session does not show the DEXRAG_DESK that was set")
        by = {q["id"]: q["question"] for q in G.rows(self.src / "eval" / "g5" / "e2e.jsonl")}
        rows = []
        for i in ASK_IDS:
            t0 = time.perf_counter()
            r = c.post("/api/ask", json={"question": by[i]})
            b = r.json()
            rows.append({"id": i, "http": r.status_code, "status": b.get("status"), "reply": b.get("reply"),
                         "s": round(time.perf_counter() - t0, 1)})
            self.say(f"question {i}: http {r.status_code}, {b.get('status')}, {rows[-1]['s']} s")
        if not all(r["http"] == 200 and r["status"] == "answer" and r["reply"] for r in rows):
            raise G.HostError("a check question got no answer")
        return {"rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("settings")
    c.add_argument("pairs", nargs="*")
    u = sub.add_parser("up")
    u.add_argument("--work", type=Path, required=True)
    u.add_argument("--engine", type=Path, required=True)
    u.add_argument("--commit", required=True)
    u.add_argument("--set", action="append", default=[])
    u.add_argument("--redeploy", action="store_true")
    u.add_argument("--hf-from", type=Path, default=Path("/home/ubuntu/.cache/huggingface/hub"))
    u.add_argument("--llm-venv", type=Path, default=Path("/home/ubuntu/rag/.venv-llm"))
    a = ap.parse_args()
    if a.cmd == "settings":
        print("demo: settings", json.dumps(settings(a.pairs) | {"concurrency": CONCURRENCY}))
        return 0
    s, result = None, "failed (setup)"
    try:
        src = a.work / "src"  # as conc.py: install.sh copies from a tree with deploy/.source_commit
        shutil.rmtree(src, ignore_errors=True)
        shutil.copytree(a.engine, src, ignore=shutil.ignore_patterns("__pycache__"))
        (src / "deploy" / ".source_commit").write_text(a.commit + "\n")
        shutil.copyfile(src / "eval" / "sys1" / "demo_bridge.py", a.work / "demo_bridge.py")
        s = Demo(a.work, G.Host(src, a.work / "private"), time.time() + LIMIT_MIN * 60, src, a.hf_from, a.llm_venv)
        s.up(settings(a.set), a.redeploy)
        result = "ok"
    except Exception as e:  # noqa: BLE001 - the class name or fixed text only; the traceback stays in <work>/private
        if s is None:
            raise
        result = s.failed(e)
        s.start_evidence()
    finally:
        (a.work / "RESULT.tmp").write_text(result + "\n")
        (a.work / "RESULT.tmp").rename(a.work / "RESULT")
    return 0 if result == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
