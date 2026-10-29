"""Deploy-1 1a acceptance run (MILESTONES Deploy-1 "Acceptance (1a)", items 30, 32-35) -> eval/results/Deploy1_1a.json.

  deploy/.venv/bin/python -m deploy.acceptance [--load FILE] [--live-igpu]

Order: baseline checks (freeze part 1, f2_check_part1, index/ sha256, Package1_dev.json sha256) -> every test in
deploy/tests (unittest; per-test outcome and skip reason) -> 30(a) parity in a child process (iGPU only with --live-igpu,
when no non-desktop process holds renderD128 and before 22:30; otherwise --no-igpu and the uncovered questions stay
pending) -> the same baseline checks again, plus `python3 package.py --replay-dev` byte-for-byte. Aggregates and ids only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from deploy.config import REPO, TZ, sha256_file
from deploy.parity import CODE_FILES

OUT = REPO / "eval" / "results" / "Deploy1_1a.json"
PACKAGE1 = REPO / "eval" / "results" / "Package1_dev.json"
ITEMS = {  # spec item -> short name (Acceptance (1a))
    "30a": "search parity (547 dev, iGPU)", "30b": "end to end over HTTPS (30 dev)", "30c": "answer-mode contract (stub, replay)",
    "30d": "guard refusal", "30e": "SystemExit at the boundary", "30f": "no outbound connections", "30g": "sealed paths",
    "30h": "input limits", "30i": "state root", "30j": "smoke set",
    "32a": "server-added bytes: 0 leaks", "32b": "instrumented components", "32c": "no existence signals",
    "32d": "higher-tier asker", "32e": "server-side level", "32f": "fail closed", "32g": "tier map change = release",
    "32h": "v1 single tier, L3 = full stores",
    "33a": ">= 500 scripted requests", "33b": "kill -9 mid-request", "33c": "single-byte edit", "33d": "truncation / recompute / window",
    "33d2": "crash-recoverable closure", "33d3": "redaction", "33d4": "anchor permissions (real OS users)", "33d5": "redaction aborts",
    "33d6": "active-day redaction, every store", "33e": "search-mode replay", "33f": "answer-mode replay", "33g": "RD view",
    "33g2": "AI export canaries / differencing", "33g3": "permissions as ben (real OS users)", "33h": "de-identification",
    "34": "load / latency / soak", "35": "operations"}


def baseline() -> dict:
    import gpu
    import llm1
    out = {"freeze_part1_status": llm1.freeze_part1_status()}
    try:
        gpu.f2_check_part1()
        out["f2_check_part1"] = "ok"
    except SystemExit as e:
        out["f2_check_part1"] = f"FAILED: {str(e)[:120]}"
    h = hashlib.sha256()
    for p in sorted((REPO / "index").rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(REPO)).encode() + b"\0" + sha256_file(p).encode())
    out["index_sha256"] = h.hexdigest()
    out["package1_dev_sha256"] = sha256_file(PACKAGE1)
    return out


class Collect(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.rows = []

    def _add(self, test, outcome, detail=None):
        self.rows.append({"test": test.id().replace("deploy.tests.", ""), "outcome": outcome, "detail": detail})

    def addSuccess(self, test):
        super().addSuccess(test)
        self._add(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._add(test, "fail", self._exc_info_to_string(err, test).splitlines()[-1][:300])

    def addError(self, test, err):
        super().addError(test, err)
        self._add(test, "error", self._exc_info_to_string(err, test).splitlines()[-1][:300])

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._add(test, "skip", reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self._add(subtest, "fail", self._exc_info_to_string(err, test).splitlines()[-1][:300])


def item_of(test_id: str) -> list[str]:
    """Every item named in the test's leading prefix: test_30c_33f_x -> ["30c", "33f"]."""
    m = re.search(r"\.test_((?:\d+[a-z]?\d?_)+)", test_id)
    if not m:
        return []
    return [it for it in m[1].strip("_").split("_") if it in ITEMS or it[:2] in ("30", "32", "33", "34", "35")]


def live_allowed(flag: bool) -> tuple[bool, str]:
    from deploy import worker
    if not flag:
        return False, "not requested (--live-igpu absent)"
    ok, other = worker.gpu_ok()
    if not ok:
        return False, f"iGPU held by {other}"
    if dt.datetime.now(TZ).time() >= dt.time(22, 30):
        return False, "after 22:30"
    return True, "ok"


def igpu_status(par: dict) -> tuple[bool | None, str]:
    """30(a) `live_igpu` from what the parity run itself recorded (`reranker_device`), never from the GPU holders at
    merge time. True: the run's reranker ran on an Intel GPU (the check of embed.py `_igpu`: a GPU device whose name says
    Intel); False: it loaded none, or the device is not an Intel GPU; None: the file has no field."""
    if "reranker_device" not in par:
        return None, "unknown: the parity output has no reranker_device field (recorded by deploy.parity); rerun parity"
    dev = par["reranker_device"]
    if not dev or not dev.get("device_name"):
        return False, "the parity run loaded no reranker (--no-igpu, or every rerank pair was already stored)"
    name, arch = str(dev["device_name"]), str(dev.get("device_architecture") or "")
    if "Intel" not in name or not arch.startswith("GPU"):
        return False, f"recorded device {name!r} ({arch or 'no architecture'}) is not an Intel GPU"
    return True, f"the parity run's reranker ran on {name} ({arch})"


def code_status(par: dict) -> tuple[bool, str]:
    """The parity file is valid only for the code it ran: its recorded sha256 of parity.py / search.py / tiers.py must
    equal the current files."""
    rec = par.get("code_sha256")
    if not isinstance(rec, dict) or not rec:
        return False, "the parity output records no code_sha256 (rerun parity with the current deploy.parity)"
    now = {f: sha256_file(REPO / "deploy" / f) for f in CODE_FILES}
    bad = sorted(f for f in now if rec.get(f) != now[f])
    if bad:
        return False, f"code changed since the parity run: {', '.join(bad)} differ from the recorded sha256"
    return True, "the recorded code hashes equal the current files"


def parity_status(par: dict) -> str:
    """30(a) says "run on this machine with the iGPU" on the current code: `met` needs 547 compared, 0 differences, an
    Intel GPU recorded by the run, and recorded code hashes equal to the current files (claude_2 ruling 2026-10-29)."""
    if par["n_differences"]:
        return "not met"
    return "met" if par["compared"] == 547 and igpu_status(par)[0] is True and code_status(par)[0] else "pending"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--load", type=Path, help="deploy.load output (item 34) to include")
    ap.add_argument("--live-igpu", action="store_true")
    ap.add_argument("--parity", type=Path, help="reuse a deploy.parity output instead of re-running")
    ap.add_argument("--skip-tests", action="store_true")
    a = ap.parse_args()
    t_start = time.time()
    before = baseline()
    frag = Path(tempfile.mkdtemp(dir="/data/tmp/claude-1000"))
    os.environ["DEXRAG_ACCEPT_OUT"] = str(frag)
    rows = []
    if not a.skip_tests:
        suite = unittest.defaultTestLoader.discover(str(REPO / "deploy" / "tests"), top_level_dir=str(REPO))
        res = unittest.TextTestRunner(resultclass=Collect, verbosity=1, stream=sys.stderr).run(suite)
        rows = res.rows
    fragments = {p.stem: json.loads(p.read_text()) for p in frag.glob("*.json")}
    # 30(a)
    live, why = live_allowed(a.live_igpu)  # only decides whether a fresh in-script parity run may load the iGPU
    if a.parity:
        po = a.parity
        par = json.loads(po.read_text())
    else:
        po = frag / "parity.json"
        st = Path(tempfile.mkdtemp(dir="/data/tmp/claude-1000"))
        subprocess.run([sys.executable, "-m", "deploy.tiers", "build", "--state", str(st / "state")], cwd=REPO, check=True,
                       capture_output=True)
        cmd = [sys.executable, "-m", "deploy.parity", "--state", str(st / "state"), "--out", str(po)] + ([] if live else ["--no-igpu"])
        pr = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
        if pr.returncode:
            raise SystemExit(f"parity run failed ({pr.returncode}):\n{pr.stderr[-3000:]}")
        par = json.loads(po.read_text())
    live_igpu, live_why = igpu_status(par)
    code_ok, code_why = code_status(par)
    after = baseline()
    rp = subprocess.run(["python3", "package.py", "--replay-dev"], cwd=REPO, capture_output=True, text=True)
    after["replay_dev_exit"] = rp.returncode
    after["package1_dev_sha256_after_replay"] = sha256_file(PACKAGE1)
    # per item
    items = {k: {"name": v, "tests": [], "status": None} for k, v in ITEMS.items()}
    for r in rows:
        for it in item_of(r["test"]):
            items.setdefault(it, {"name": it, "tests": [], "status": None})["tests"].append(r)
    for k, v in items.items():
        oc = [t["outcome"] for t in v["tests"]]
        if oc:
            v["status"] = "not met" if ("fail" in oc or "error" in oc) else ("pending" if all(o == "skip" for o in oc) else "met")
    a30 = items["30a"]
    a30["result"] = {k: par[k] for k in ("n", "compared", "n_differences", "by_set", "dense_live_encoded", "seconds")} | {
        "needs_igpu": len(par["needs_igpu"]), "differences": par["differences"], "live_igpu": live_igpu, "live_reason": live_why,
        "reranker_device": par.get("reranker_device"),
        "source": (f"reused deploy.parity output {a.parity.name} (the in-script run was refused by the 2.5 GB memory gate "
                   "while another session's job held RAM)") if a.parity else "run by this script",
        "parity_file_sha256": sha256_file(po), "parity_run": {k: par.get(k) for k in ("run_started", "run_finished")},
        "code_sha256_recorded": par.get("code_sha256"), "code_sha256_current": {f: sha256_file(REPO / "deploy" / f) for f in CODE_FILES},
        "code_matches": code_ok, "code_reason": code_why}
    a30["status"] = parity_status(par)
    if a30["status"] == "pending":
        a30["pending_reason"] = (f"{len(par['needs_igpu'])} questions need live iGPU rerank scoring; "
                                 f"live_igpu {live_igpu} ({live_why}; fresh run: {why}); code: {code_why}")
    for k in ("30b", "30f", "30g", "30j", "33e"):
        if k in fragments:
            items[k]["result"] = fragments[k]
    items["35"]["result"] = {k: fragments[k] for k in fragments if k.startswith("35_")}
    if a.load and a.load.exists():
        ld = json.loads(a.load.read_text())
        items["34"]["result"] = {"load": ld, "soak_8h": {"status": "pending: 8 h cannot finish before 22:30 today",
                     "command_tomorrow_0900": "cd /data/Dexmart/rag && deploy/.venv/bin/python -W ignore -m deploy.load "
                     "--minutes 480 --users 2 --think 30 90 [--live-igpu only if embed.gpu_holders() shows no non-desktop "
                     "holder] --out eval/results/Deploy1_1a_soak.json  (ends 17:00; growth > 25 % fails)"}}
        items["34"]["status"] = "partial (load reported; 8-hour soak pending)" if ld.get("required_met") else "not met"
    else:
        items["34"]["status"] = "pending"
    items["33d4"]["pending_reason"] = items["33g3"]["pending_reason"] = "needs the real OS users dexrag / dexrag-anchor (install.sh, operator)"
    out = {"stage": "Deploy-1", "phase": "1a", "spec": "docs/MILESTONES.md Deploy-1 rev 4 (2026-10-29)",
           "run": {"date": dt.datetime.now(TZ).isoformat(timespec="seconds"), "seconds": round(time.time() - t_start),
                   "python": sys.version.split()[0]},
           "baseline_before": before, "baseline_after": after,
           "unchanged": {"freeze_part1": before["freeze_part1_status"] == after["freeze_part1_status"] == "ok",
                         "f2_check_part1": before["f2_check_part1"] == after["f2_check_part1"] == "ok",
                         "index": before["index_sha256"] == after["index_sha256"],
                         "replay_dev_byte_identical": after["replay_dev_exit"] == 0 and
                         before["package1_dev_sha256"] == after["package1_dev_sha256_after_replay"]},
           "tests": {"n": len(rows), "pass": sum(r["outcome"] == "pass" for r in rows),
                     "fail": sum(r["outcome"] in ("fail", "error") for r in rows),
                     "skip": sum(r["outcome"] == "skip" for r in rows)},
           "items": items,
           "rulings_decision16": {
               "nfkc": "checks and logs use NFKC; search gets the original text (control characters stripped) for parity with retrieve.retrieve(); rerank token cap checked on both",
               "empty": "empty after removing Cf characters and whitespace",
               "rate_limit": "status rejected_rate (HTTP 429, RateLimit), counted apart from rejected_busy",
               "redaction": "redacted records carry only redacted_by + content_sha256; accepted via a matching redaction record and an earlier anchor covering the original; a per-record nonce is redacted with the text so no stored hash confirms a guess"},
           "out_of_scope_1a": {"31": "answer-mode acceptance (1c) on Generation-1 hardware", "36": "1b pilot exit criteria"}}
    text = json.dumps(out, indent=1, ensure_ascii=False, sort_keys=False) + "\n"
    import llm1
    leaked = [q["id"] for qs in llm1.dev_sets().values() for q in qs if q["question"] in text]
    if leaked:
        raise SystemExit(f"refusing to write: {len(leaked)} dev question texts in the result")
    OUT.write_text(text)
    print(json.dumps({"tests": out["tests"], "unchanged": out["unchanged"],
                      "items": {k: v["status"] for k, v in items.items()}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
