#!/usr/bin/env python3
"""S5 real-host checks (PLAN 九-6) in GPU run 2, after the matrix rows (gpu_flow1.sh FLOW1_RUN2; vLLM of the rows is down).

  python3 eval/run2/s5.py run --work DIR --engine ENGINE --commit SHA --minutes N --publish OUT/s5

Reuses gpu_prod1.py (Prod-1 item 9, the host session that ran on 2026-11-11): its Host, and its preflight / install /
start / drills / load / log phases, on a copy of this session's engine (index dereferenced, deploy/.source_commit =
SHA) installed with deploy/install/install.sh --backend t48 (started, not enabled at boot). Added here, each the
smallest check over the installed service's HTTPS API: access (login, roles), handoff (ticket by the asker, answered
by an rd user), isolation (another user cannot rate, ticket or list a reply), rate_rollback (a release limited to 2
questions a minute answers 429, then the session release is switched back and answers), oom (another process holds the
GPU's free memory, one question must get a fixed error, the next one after the release an answer). Phases run in PLAN order and
are cut (never started) when fewer minutes are left than their estimate. Every S5 item gets one line in
<publish>/results.md and results.json: PASS, FAIL or UNTESTED with the reason. Passwords, command lines and
tracebacks stay in <work>/private on the host; <publish> gets public/ (counts and fixed text only) and the results.
Exception (run 3 prep, after run 2's start failure stayed unexplained): a failed start publishes start/evidence.txt,
the vLLM / web unit status and journal tails and the tails of private/driver.err and commands.log (no passwords: they
go on stdin; gpu_prod1.Session.start_evidence).
The service exercised is the deploy shell over this engine; the matrix rows are the engine's measurement.
"""
from __future__ import annotations

import argparse
import json
import re
import secrets
import shutil
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

import gpu_prod1 as G  # noqa: E402
from deploy.config import vllm_args  # noqa: E402
from llm1_host import MODELS  # noqa: E402

# 46 min in all, reserved by the launcher (RUN2_S5_MIN); cheapest first in case the rows run long; oom last,
# so that nothing is measured after it
PLAN = (("preflight", 2), ("install", 12), ("start", 3), ("access", 1), ("handoff", 2), ("isolation", 2), ("log", 4),
        ("rate_rollback", 4), ("drills", 6), ("load", 7), ("oom", 3))
FATAL = ("preflight", "install", "start")
LOAD = ((4, 3.0), (8, 3.0))  # (general users, minutes): closed-loop users, as Prod-1 9d
RD_USER = "s5rd"
SINGLE_P95_S = 30  # the one-user line; the 15 s of the PLAN are printed only
# oom: holds the card's free memory down to sys.argv[1] MiB until its stdin closes (s5.py gone) or sys.argv[2] seconds pass;
# memory that others release meanwhile is taken too
HOLD = """
import json, select, signal, sys, torch
leave, limit = int(sys.argv[1]), int(sys.argv[2])
signal.alarm(limit)
held, total, told = [], 0, False
while True:
    step = 1024
    while step >= 16:
        if torch.cuda.mem_get_info()[0] >> 20 < leave + step:
            step //= 2
            continue
        try:
            held.append(torch.empty(step << 20, dtype=torch.uint8, device="cuda"))
            total += step
        except torch.cuda.OutOfMemoryError:
            step //= 2
    if not told:
        print(json.dumps({"held_mib": total, "free_mib": torch.cuda.mem_get_info()[0] >> 20}), flush=True)
        told = True
    if select.select([sys.stdin], [], [], 0.2)[0] and not sys.stdin.read(1):
        break
"""
HOLD_LEAVE_MIB, HOLD_MAX_S = 64, 420  # longer than the client's 330 s for one question
WORKER, VLLM = "dexmart-rag-worker@L3.service", "dexmart-rag-vllm.service"
LEAK = re.compile(r'Traceback|File "|CUDA|OutOfMemory|out of memory|torch', re.I)
# S5 item -> ((phase, its result key that decides it), ...), why it is not tested; PLAN 九-6 in its order. An item
# with no check is UNTESTED with its reason, never PASS
ITEMS = (("併發與穩定性", (("load", "passed"),), ""),
         (f"單人速度（p95 ≤{SINGLE_P95_S} 秒）", (("load", "single_passed"),), ""),
         ("登入、權限、限流", (("access", "passed"), ("rate_rollback", "rate_passed")), ""),
         ("稽核紀錄與客戶資料隔離", (("log", "passed"), ("isolation", "passed")), ""),
         ("服務重啟與故障恢復（服務層）", (("drills", "recovery_passed"),), ""),
         ("重開機後恢復", (), "t48 units are started, not enabled at boot (install.sh default), and a reboot ends this "
                            "self-stopping job; no check"),
         ("版本回滾", (("rate_rollback", "rollback_passed"),), ""),
         ("逾時與 LLM 不可用處理", (("drills", "timeout_passed"),), ""),
         ("GPU OOM", (("oom", "passed"),), ""),
         ("轉人工流程", (("handoff", "passed"),), ""))


def drill_checks(result: dict) -> dict:
    """Split Prod-1 9c by S5 item, including when reading evidence from an earlier run."""
    llm, worker, budget = (result.get(k, {}) for k in ("vllm_stop", "worker_kill", "over_budget"))
    unavailable = (llm.get("http") == 503 and llm.get("status") == "error_llm" and llm.get("fixed_message") is True
                   and llm.get("readyz_while_down") == 503 and llm.get("next_request_http") == 200)
    return {"recovery_passed": unavailable and worker.get("next_request_http") == 200,
            "timeout_passed": unavailable and [504, "error_timeout"] in budget.get("codes", [])
            and budget.get("next_request_http") == 200}


def single_check(load: dict) -> bool | None:
    """The one-user step against SINGLE_P95_S, None when nothing was measured. p95 covers the 200s only, so a question
    without one fails the line, and so does a user that died: its last question is in no count (`requests` and
    `users_died` are missing in results stored before 2026-12-20)."""
    one = load.get("single_user") or {}
    if one.get("users_died"):
        return False
    if not one.get("ok"):
        return False if one.get("requests") else None
    return one["p95_s"] <= SINGLE_P95_S and one.get("requests", one["ok"]) == one["ok"]


class S5(G.Session):
    single_min = 0.0  # --single-user (--e2e): minutes of a load step with one user

    def __init__(self, work: Path, host, end_ts: float, src: Path, hf_from: Path, llm_venv: Path):
        super().__init__(work, host, end_ts, src / "eval" / "mvp3_dev.jsonl", src / "eval" / "mvp3_dev.jsonl", src,
                         hf_from, llm_venv, src)

    def run(self) -> dict:
        summary = self.summary = {"plan_min": sum(m for _, m in PLAN), "phases": {}}  # main's finally reads it on TERM
        self.current = None
        try:
            self.guard()
        except Exception as e:  # noqa: BLE001
            summary["phases"]["host"] = self.failed(e)
            self.say(f"s5 host: {summary['phases']['host']}")
            return summary
        stop = False
        for phase, est in PLAN:
            if stop:
                summary["phases"][phase] = "not run: an earlier phase failed"
                continue
            est += self.single_min if phase == "load" else 0
            if self.left_min() < est:
                summary["phases"][phase] = "cut: time"
                self.say(f"s5 {phase}: cut by the time left ({self.left_min():.0f} min, needs {est})")
                stop = phase in FATAL
                continue
            self.say(f"s5 {phase}: start")
            self.current = phase
            try:
                self.save(phase, getattr(self, "p_" + phase)())
                summary["phases"][phase] = "complete"
            except Exception as e:  # noqa: BLE001 - the class name only; the traceback stays private
                summary["phases"][phase] = self.failed(e)
                stop = phase in FATAL
                if phase == "start":
                    self.start_evidence()
            self.current = None
            self.say(f"s5 {phase}: {summary['phases'][phase]}")
        return summary


    def p_preflight(self) -> dict:
        """gpu_prod1 preflight without the sealed file and the 2997be4 index (this session's index is in src)."""
        from deploy import release
        snaps = {}
        for role, (repo, rev) in release.engine_models(G.MODEL_NAME).items():
            snaps[role] = (repo, rev, "models--" + repo.replace("/", "--"))
            if not (self.hf_from / snaps[role][2] / "snapshots" / rev).is_dir():
                raise G.Refused(f"no {role} snapshot in the host cache")
        facts = self.h.facts(self.llm_venv, [self.hf_from / d / "snapshots" / rev for _, rev, d in snaps.values()],
                             sorted((self.src / "deploy" / "install" / "t48").glob("*.service")))
        problems = G.fact_problems(facts)
        if problems:
            raise G.Refused("; ".join(problems))
        util = self.h.run([str(self.llm_venv / "bin" / "python"), "-c",
                           f"import llm1_host; print(llm1_host.tier_util({G.TIER_GB}, llm1_host.device_gb()['total']))"],
                          cwd=self.src).stdout.split()[-1]
        models = [{"role": role, "id": repo, "revision": rev, "path": f"{G.HUB}/{d}/snapshots/{rev}"}
                  for role, (repo, rev, d) in snaps.items()]
        answer = models[0]
        conf = {"llm_model": answer["id"], "model_name": G.MODEL_NAME, "models": models,
                "vllm_args": vllm_args(answer["revision"], util, MODELS[G.MODEL_NAME]["engine"]),
                "rate": {"per_min": 10 ** 6, "per_day": 10 ** 6}, "web_port": G.WEB_PORT,
                "requirements": [str(G.OPT / "venv-llm.freeze.txt")]}
        self.conf_path.write_text(json.dumps(conf, indent=1) + "\n")
        return {"chunks_sha256": G.sha256_file(self.src / "index_mvp3" / "chunks.jsonl"), "web_port": G.WEB_PORT,
                "gpu_memory_utilization": util}

    def p_start(self) -> dict:
        res = super().p_start()
        cr = self.creds()
        if RD_USER not in cr:
            self.ensure_user(cr, RD_USER, "S5 rd", "rd", "L3")  # the store may hold it from an earlier run
        return res | {"users": len(cr)}

    def ask(self, c, i: int) -> tuple[int, str | None]:
        q = [r["question"] for r in G.rows(self.dev_q)][i]
        r = c.post("/api/ask", json={"question": q})
        return r.status_code, (r.json() or {}).get("request_id")

    def p_access(self) -> dict:
        anon = self.h.client(self.base())
        out = {"no_session_history": anon.get("/api/history").status_code}
        bad = self.h.client(self.base())  # deploy.load.login's form post, with a wrong password
        pre = re.search(r'name="csrf" value="([^"]+)"', bad.get("/login").text)[1]
        out["wrong_password_login"] = bad.post("/login", data={"csrf": pre, "username": "load7",
                                                               "password": "wrong-" + secrets.token_hex(4)}).status_code
        out["wrong_password_session"] = bad.get("/api/session").status_code
        staff = self.client("regress")
        out["staff_session"] = staff.get("/api/session").status_code
        out["staff_admin_metrics"] = staff.get("/api/admin/metrics").status_code
        out["staff_rd_queue"] = staff.get("/rd/tickets").status_code
        out["passed"] = (out["no_session_history"] == 401 and out["wrong_password_login"] == 401
                         and out["wrong_password_session"] == 401 and out["staff_session"] == 200
                         and out["staff_admin_metrics"] == 403 and out["staff_rd_queue"] == 403)
        return out

    def p_handoff(self) -> dict:
        c = self.client("regress")
        asked, rid = self.ask(c, 0)
        made = c.post("/api/tickets", json={"request_id": rid, "category": "engineering"})
        rd = self.client(RD_USER)
        queue = rd.get("/rd/tickets")
        answered = rd.post("/api/rd/tickets/answer", json={"request_id": rid, "ticket_answer": "S5 handoff test answer"})
        mine = [x for x in c.get("/api/tickets").json().get("items", []) if x.get("request_id") == rid]
        out = {"ask_http": asked, "ticket_http": made.status_code, "queue_http": queue.status_code,
               "queue_lists_it": bool(rid) and rid[:8] in queue.text, "answer_http": answered.status_code,
               "asker_sees": mine[0]["state"] if mine else None}
        out["passed"] = (asked == 200 and out["ticket_http"] == 200 and out["queue_http"] == 200 and out["queue_lists_it"]
                         and out["answer_http"] == 200 and out["asker_sees"] == "answered")
        return out

    def p_isolation(self) -> dict:
        a, b = self.client("load0"), self.client("load1")
        asked, rid = self.ask(a, 1)
        out = {"ask_http": asked,
               "other_feedback": b.post("/api/feedback", json={"request_id": rid, "rating": "up"}).status_code,
               "other_ticket": b.post("/api/tickets", json={"request_id": rid, "category": "engineering"}).status_code,
               "other_history_lists_it": any(x.get("request_id") == rid for x in b.get("/api/history").json().get("items", [])),
               "own_history_lists_it": any(x.get("request_id") == rid for x in a.get("/api/history").json().get("items", []))}
        out["passed"] = (asked == 200 and bool(rid) and out["other_feedback"] == 404 and out["other_ticket"] == 404
                         and not out["other_history_lists_it"] and out["own_history_lists_it"])
        return out

    def p_rate_rollback(self) -> dict:
        rid = (self.priv / "release_id").read_text().strip()
        conf = json.loads(self.conf_path.read_text()) | {"rate": {"per_min": 2, "per_day": 1000}}
        dpath = self.priv / "t48-rate.json"
        dpath.write_text(json.dumps(conf))
        self.h.sudo("install", "-m", "0644", str(dpath), str(G.OPT / "t48-rate.json"))
        rate_rid = self.h.asd("-m", "deploy.release", "build", "--backend", "t48", "--t48-config", str(G.OPT / "t48-rate.json"),
                              timeout=1800).stdout.split()[-1]
        codes = []
        try:
            self.h.asd("-m", "deploy.release", "switch", rate_rid)
            self.restart("dexmart-rag-worker@L3.service", "dexmart-rag-web.service")
            c = self.client("regress")
            for i in (2, 3, 4):
                codes.append(self.ask(c, i)[0])
                if codes[-1] == 429:
                    break
        finally:  # the session release is back whatever happened (as gpu_prod1 p_drills)
            self.h.asd("-m", "deploy.release", "switch", rid)
            back = self.restart("dexmart-rag-worker@L3.service", "dexmart-rag-web.service")
        after = self.ask(self.client("regress"), 5)[0]
        out = {"rate_release": rate_rid, "codes": codes, "back_on_release": self.h.current_release(),
               "back_restart_s": back, "next_request_http": after}
        out["rate_passed"] = codes[:2] == [200, 200] and 429 in codes
        out["rollback_passed"] = out["back_on_release"] == rid and after == 200
        out["passed"] = out["rate_passed"] and out["rollback_passed"]
        return out

    def p_load(self) -> dict:
        res = {f"general_{u}": self.loadrun(f"general_{u}", 0, u, m) for u, m in LOAD}
        out = {k: {x: v[x] for x in ("modes", "rejected_busy", "error_internal", "mixups", "users_died", "required_met")}
               for k, v in res.items()}
        out["passed"] = all(v["required_met"] for v in res.values())
        if self.single_min:
            one = self.loadrun("single_user", 0, 1, self.single_min)
            mode = next(iter(one["modes"].values()), {})
            out["single_user"] = {"p50_s": mode.get("p50_s"), "p95_s": mode.get("p95_s"), "requests": mode.get("requests"),
                                  "ok": mode.get("ok"), "users_died": one["users_died"], "modes": sorted(one["modes"]),
                                  "p95_le_15s": one["required"]["p95_le_15s_at_1_user"]}
            self.say(f"s5 load: one user p50 {mode.get('p50_s')} s, p95 {mode.get('p95_s')} s (line {SINGLE_P95_S} s; the 15 s goal is not judged)")
        return out

    def units(self) -> dict:
        out = {}
        for u in (WORKER, VLLM):
            r = self.h.run(["systemctl", "show", "-p", "MainPID,NRestarts", u]).stdout
            out[u] = {k: int(v) for k, v in (x.split("=", 1) for x in r.splitlines() if "=" in x)}
        return out

    def p_oom(self) -> dict:
        """Retrieval runs out of GPU memory: passed is None unless the worker's own log shows it while that one question ran."""
        self.restart(WORKER)  # a fresh worker: no cached GPU blocks to live on, no earlier question's vectors
        before, t0 = self.units(), self.h.now()
        c = self.client("regress")
        question = [r["question"] for r in G.rows(self.dev_q)]

        def ask(i: int) -> dict:
            t = self.h.now()
            r = c.post("/api/ask", json={"question": question[i]})
            b = r.json()
            return {"http": r.status_code, "status": b.get("status"), "fixed_message": bool(b.get("message")),
                    "leak": bool(LEAK.search(json.dumps(b, ensure_ascii=False))), "s": round(self.h.now() - t, 1)}

        p = self.h.bg([str(self.llm_venv / "bin" / "python"), "-c", HOLD, str(HOLD_LEAVE_MIB), str(HOLD_MAX_S)])
        try:
            line = p.stdout.readline()
            if not line:
                raise G.HostError("the holder did not take the GPU memory (private/background.err)")
            during = ask(8)
        finally:
            self.h.reap(p)
        log = self.h.sudo("journalctl", "-u", WORKER, "--since", f"@{int(t0)}", "--no-pager", "-o", "cat").stdout
        during["oom_in_worker_log"] = "CUDA out of memory" in log  # whoever caught it: an answer given after it fails
        for _ in range(6):  # a process killed a moment ago may still be listed
            if str(p.pid) not in self.h.run(["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader"]).stdout.split():
                break
            self.h.sleep(5)
        else:
            raise G.HostError("the holder is still on the GPU")
        ready = self.wait_ready(900)  # at once, unless a unit restarted
        after = ask(9)
        units = self.units()
        same = all(units[u].get("MainPID") and (units[u]["MainPID"] == before[u].get("MainPID")
                                                or units[u]["NRestarts"] > before[u]["NRestarts"]) for u in units)
        recovered = after["http"] == 200 and same  # 200: inside the service's own time budget, else it answers 504
        refused = during["http"] >= 500 and during["fixed_message"] and not during["leak"]
        return {"holder": json.loads(line), "during": during, "after": after, "ready_after_s": ready, "units_before": before,
                "units_after": units, "units_same_or_restarted_by_systemd": same,
                "passed": (refused and recovered) if during["oom_in_worker_log"] else None if recovered else False}


def stopped(s: S5) -> dict:
    """The summary of a session ended by SIGTERM (the job's timeout): the phases done so far, the running one
    interrupted, the rest not run; their items are then UNTESTED, never PASS."""
    summary = getattr(s, "summary", None) or {"plan_min": sum(m for _, m in PLAN), "phases": {}}
    if getattr(s, "current", None):
        summary["phases"][s.current] = "interrupted: SIGTERM"
    for p, _ in PLAN:
        summary["phases"].setdefault(p, "not run: SIGTERM")
    return summary



def reboot_passed(f: Path, release_id: str | None) -> bool | None:
    """eval/run2/reboot.py's result for this session's release; None when it measured nothing or another release."""
    d = json.loads(f.read_text())
    passed, rel = d.get("passed"), (d.get("after") or {}).get("release")
    return passed if passed in (True, False) and release_id and rel == release_id else None


def table(lines: list[dict]) -> str:
    md = ["| S5 項目 | 結果 | 依據 | 未涵蓋 |", "|---|---|---|---|"]
    md += [f"| {x['item']} | {x['verdict']} | {', '.join(x['evidence']) or json.dumps(x['phases'], ensure_ascii=False)} | "
           f"{x['not_covered'] or '—'} |" for x in lines]
    return "\n".join(md) + "\n"


def verdicts(summary: dict, pub: Path, reboot: Path | None = None) -> list[dict]:
    """One line per S5 item: PASS when every phase it rests on completed and passed, FAIL when one completed and did not
    pass or failed, UNTESTED (with the phases' state) when one was cut or not run, or completed without measuring it (None)."""
    res = {p: json.loads((pub / p / "result.json").read_text()) for p, _ in PLAN if (pub / p / "result.json").exists()}
    if "drills" in res:
        res["drills"].update(drill_checks(res["drills"]))
    if "load" in res:
        res["load"]["single_passed"] = single_check(res["load"])
    out = []
    for item, checks, gap in ITEMS:
        state = {p: summary["phases"].get(p, "not run") for p, _ in checks}
        if not checks:
            v = "UNTESTED"
        elif all(s == "complete" for s in state.values()):
            got = [res[p].get(k, False) for p, k in checks]  # None: the phase says it measured nothing
            v = "PASS" if all(got) else "UNTESTED" if None in got and False not in got else "FAIL"
            gap = "not measured" if v == "UNTESTED" else gap
        elif any(s.startswith("failed") for s in state.values()):
            v = "FAIL"
        else:
            v = "UNTESTED"
        out.append({"item": item, "verdict": v, "phases": state,
                    "evidence": [f"s5/{p}/result.json" for p, _ in checks if p in res], "not_covered": gap})
        if item == "重開機後恢復" and reboot:  # a run of its own after the session (gpu_reboot.sh)
            ok = reboot_passed(reboot, res.get("install", {}).get("release_id"))
            out[-1] |= {"verdict": {True: "PASS", False: "FAIL", None: "UNTESTED"}[ok], "evidence": [str(reboot)],
                        "not_covered": "" if ok is not None else "the reboot run measured nothing, or another release"}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    t = sub.add_parser("table", help="print the results table again, with the reboot run's row")
    t.add_argument("--results", type=Path, required=True, help="a fetched out/s5")
    t.add_argument("--reboot", type=Path, required=True, help="result.json of gpu_reboot.sh")
    r = sub.add_parser("run")
    r.add_argument("--work", type=Path, required=True)
    r.add_argument("--engine", type=Path, required=True)
    r.add_argument("--commit", required=True)
    r.add_argument("--minutes", type=float, required=True)
    r.add_argument("--publish", type=Path, required=True)
    r.add_argument("--single-user", type=float, default=0, metavar="MIN", help=f"add a load step with one user (p95 <= {SINGLE_P95_S} s)")
    r.add_argument("--hf-from", type=Path, default=Path("/home/ubuntu/.cache/huggingface/hub"))
    r.add_argument("--llm-venv", type=Path, default=Path("/home/ubuntu/rag/.venv-llm"))
    a = ap.parse_args()
    if a.cmd == "plan":
        print(json.dumps({"phases": dict(PLAN), "total_min": sum(m for _, m in PLAN)}))
        return 0
    if a.cmd == "table":
        print(table(verdicts(json.loads((a.results / "results.json").read_text())["summary"], a.results, a.reboot)), end="")
        return 0
    # the job's timeout sends TERM: SystemExit runs the finally below (units stop, results written, evidence copied)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    end = time.time() + a.minutes * 60
    a.work.mkdir(parents=True, exist_ok=True)
    (a.work / "private").mkdir(mode=0o700, exist_ok=True)
    src = a.work / "src"  # install.sh copies from a tree with deploy/.source_commit; the index as real files
    for d in (src, a.work / "public"):  # never an earlier run's engine or evidence under this commit
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(a.engine, src, ignore=shutil.ignore_patterns("__pycache__"))
    (src / "deploy" / ".source_commit").write_text(a.commit + "\n")
    s = S5(a.work, G.Host(src, a.work / "private"), end, src, a.hf_from, a.llm_venv)
    s.single_min = a.single_user
    summary = {"plan_min": sum(m for _, m in PLAN), "phases": {p: "not run: no time" for p, _ in PLAN}}
    try:
        if a.minutes >= 5:
            summary = s.run()
    except SystemExit:
        summary = stopped(s)
        raise
    finally:
        try:  # leave nothing on the GPU for the job's finish: the t48 units stop (they are not enabled at boot)
            s.h.sudo("systemctl", "stop", *G.UNITS, timeout=300)
        except Exception:  # noqa: BLE001 - not installed, or already down
            pass
        lines = verdicts(summary, s.pub)
        a.publish.mkdir(parents=True, exist_ok=True)
        if s.pub.exists():
            shutil.copytree(s.pub, a.publish, dirs_exist_ok=True)
        (a.publish / "results.json").write_text(json.dumps({"summary": summary, "items": lines}, ensure_ascii=False, indent=1) + "\n")
        (a.publish / "results.md").write_text(table(lines), "utf-8")
    return 0 if all(x["verdict"] == "PASS" for x in lines) else 1


if __name__ == "__main__":
    sys.exit(main())
