"""Generation-1 local readiness report (before boot 1): eval/results/Generation1_local.json.

Runs only local, deterministic checks: freezes, Package-1 replay byte-identity, the preconditions of item 0 (via
gen1.readiness()), the stub dry runs over the 547 dev packages (no model), and the test suites. Counts and ids only.
  python3 gen1_readiness.py            -> eval/results/Generation1_local.json
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "eval" / "results" / "Generation1_local.json"
SUITES = ("test_answer_check", "test_generate", "test_g1a", "test_gen1", "test_gen1_host", "test_live_backend", "test_bv9",
          "test_package", "test_package2", "test_lookup", "test_llm1", "test_llm1_host", "test_bv8", "test_bv10", "test_sealed_guards")

# Item-by-item record of what is built before boot 1 (hand-maintained; the measured parts above are recomputed each run).
ITEMS = {
    "0a": "met (gen1.readiness)",
    "0b": "not met: Benchmark-10 item 22 rebinding - F (holdout_v7_fact10), G (holdout_v7_gate), I (holdout_v7_ident) sealed with V10F_EXPECT / V10G_EXPECT / V9_EXPECT and Bench10_pool.json committed (gen1_sets.bench10_sealed)",
    "0c": "not met until claude_2 commits the gen10 H1 (gen1_sets.GEN10_SHA256) and H2 (PLAN10_SHA256) hashes (Benchmark-10 item 22; replaces GEN9_SHA256)",
    "0d": "met (gen1.readiness)",
    "0e": "not met: Gate2_freeze not written (records package.py / package2.py blobs, not lookup.py; package2 imports lookup). claude_2 runs `gen1.py gate2-freeze` after Lookup-1.1 lookup.py is committed and V10G_EXPECT, V10F_EXPECT and Bench10_pool.json are committed (Benchmark-10 item 22; write_gate2_freeze refuses otherwise)",
    "1": "built: generate.generator_input allow-list (answer_view only; G0 refuses rows)",
    "2": "built: CLAIMS_SCHEMA, temperature 0, constrained JSON",
    "3": "built: R5 template renderer deployed; render:model report-only with render_check",
    "4": "built: gen1_prompts/r1 (no few-shot), prompts_sha256",
    "5": "built locally (stub replay identical); host determinism re-run keys (20 '|rerun') prepared",
    "6": "built: answer_check C1-C7; decision 16: whole-segment quotes (line / sentence / row / clause of a > 300 sentence), row value = one whole cell, unit in that cell, its column header or the row's label cell",
    "7": "built: rewrite once -> ABSTAIN ANSWER_CHECK_FAILED; GEN_INSUFFICIENT -> R1",
    "8": "built: answer_check.LIMITS in every report",
    "9": "built: replies R1-R5 zh/en, first-alias products",
    "10-11": "prepared: boot 1 pack (558 gemma-fp8 requests); 7 builds (decision 16). C dropped (no W4A16 build); C-GGUF = google qat-q4_0 GGUF (sha256 pinned; llama.cpp v0.8.0 pinned), T48 on CPU + GGUF on L4: 17.5 / 22 GiB fits (unverified), latency labelled 'T48 on CPU'; dev generation in dev2, l4 pack = 30-request agreement + p6; small-model repos open",
    "12-14": "built: gen1.py definitions, judge harness (gen1_judge.py), Wilson verdicts",
    "15": "built: g1a.py + Benchmark-9 brief / plan (sealed dir); G1a not requested on host: OA-1 spot check (D8) not done",
    "16": "built: Gate-2 scoring code; part A missing -> 'not run: part A not sealed', blind Gate confusion from part B only; same code scores part A if sealed later",
    "17": "waits for freeze part 2 (after host sessions)",
    "18": "built: latency fields; measured on host",
    "19": "fetched 2026-10-29 (eval/results/Gen1_prices.json); re-verify before each boot",
    "20": "built: S1-S3 fixed-order screen",
    "21": "built: freeze parts; Gate-2 freeze pending (0e); part 1 / part 2 after dev scoring",
    "22": "built: live_backend.py with Package-1 live check (stub-tested)",
    "23": "built: chatbot_h2h.py (dev only; not run)",
    "24-25": "built: gen1_session.sh + gpu_gen1.sh, done markers, resume, deadline guard; docs/GEN1-HOST.md",
    "27": "tests: see 'tests' above",
    "28": "gen1_sealed.watch audit hook on every local CLI; exemption: readiness 0(c) hashes bv10/gen10.py and bv10/plan.json (Benchmark-10 item 1; was bv9/gen9.py)",
}


def suite(name: str) -> dict:
    if not (ROOT / f"{name}.py").exists():
        return {"status": "absent"}
    uses_pytest = "import pytest" in (ROOT / f"{name}.py").read_text(encoding="utf-8")
    # pytest is not installed in .venv; the pytest-style suites run under the system pytest (as their authors ran them)
    cmd = ["/usr/bin/pytest", "-q", f"{name}.py"] if uses_pytest else [sys.executable, "-m", "unittest", name]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    lines = (p.stdout + "\n" + p.stderr).strip().splitlines()
    tail = [x for x in lines if x.startswith(("Ran ", "OK", "FAILED")) or " passed" in x or " failed" in x]
    return {"status": "ok" if p.returncode == 0 else "failed", "summary": tail[-2:]}


def main() -> int:
    import generate
    import gpu
    import llm1
    import package as P
    import retrieve as r
    out: dict = {"stage": "Generation-1", "label": "local readiness before boot 1; no GPU / AWS host used; 未經人工核對"}
    fz = {"freeze_part1_status": llm1.freeze_part1_status()}
    try:
        gpu.f2_check_part1()
        fz["f2_check_part1"] = "ok"
    except SystemExit as e:
        fz["f2_check_part1"] = str(e)
    fz["package1_replay_byte_identical"] = r._text(P.replay_dev(out=None)) == P.OUT.read_text("utf-8")
    out["freezes"] = fz
    try:
        import gen1
        out["preconditions"] = gen1.readiness()
    except (ImportError, AttributeError) as e:
        out["preconditions"] = {"status": f"gen1.readiness unavailable: {e}"}
    out["dry_runs"] = {f"{s}/{m}": generate.dry_run_dev(s, m) for s, m in
                       (("G0", "good"), ("G0", "bad-then-good"), ("G0", "bad"), ("G0", "insufficient"), ("rows-context", "good"))}
    out["tests"] = {s: suite(s) for s in SUITES}
    out["prompts"] = {"revision": generate.REV, "sha256": generate.prompts_sha256(), "few_shot": list(generate.FEW_SHOT)}
    out["items"] = ITEMS
    r._dump(OUT, out)
    print(json.dumps({"freezes": fz, "tests": {k: v["status"] for k, v in out["tests"].items()}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
