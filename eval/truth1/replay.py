#!/usr/bin/env python3
"""Truth-1 T7: the meaning check (truth_check.verify) replayed on stored fact-route replies; one LLM call per reply.

  prepare  matrix rows (a matrix.jsonl or a flow1_result.tgz holding one) -> the input file: one row per fact reply
           whose status is answer: {"id", "set", "label", "question", "claims": [{"text", "quote"[, "quote_extra"]}]}.
           Questions are joined by id from matrix.SETS (or --sets, the sealed files). Prints counts only.
    python3 eval/truth1/replay.py prepare --matrix gpu_job/upd1/out/flow1_result.tgz --out eval/truth1/dev_input.jsonl
  run      on the GPU host (gpu_flow1.sh with FLOW1_TRUTH1), or locally with --fake VERDICT (no endpoint):
           out/verdicts.jsonl, one row per reply, ids and verdicts only (no question or claim text, so a sealed input
           gives a file the PM may read); out/provenance.json (sha256 of the input, the prompt, truth_check.py, this
           file; the model; counts). A reply already in verdicts.jsonl is skipped (resume).
    python3 eval/truth1/replay.py run --input FILE --out DIR --url http://127.0.0.1:8000 --model REPO
            [--model-name qwen3.6-27b-int4] [--deadline EPOCH] [--fake yes|partial|no]
  report   the T7 numbers and the four decision rules written down before the run
           (docs/briefs/2026-11-23/truth1_t7.result.md), from verdicts.jsonl and the Update-1 session's verdicts.
    python3 eval/truth1/replay.py report --verdicts gpu_job/truth1/out/truth1/verdicts.jsonl --out gpu_job/truth1/report
            [--matrix gpu_job/upd1/out/flow1_result.tgz] [--judge gpu_job/upd1/judge] [--step1 gpu_job/flow1]
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import tarfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the repository locally, the unpacked engine on the host
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "flow1")]
os.environ.setdefault("DEXRAG_MVP", "3")

TARGET = ("rd-023", "02-01")  # T7 rule (i): rd-023's claim that names parameter 02-01


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matrix_rows(path: Path) -> list[dict]:
    if path.suffix == ".tgz":
        with tarfile.open(path) as tar:
            member = next(m for m in tar.getmembers() if Path(m.name).name == "matrix.jsonl")
            text = io.TextIOWrapper(tar.extractfile(member), encoding="utf-8").read()
    else:
        text = path.read_text("utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()] if path.exists() else []


def prepare(a) -> None:
    import matrix
    qs = {q["id"]: q for q in matrix.questions(sets=matrix.read_sets(a.sets) if a.sets else None)}
    ids = set(a.ids.split(",")) if a.ids else None
    out, missing = [], []
    for r in matrix_rows(a.matrix):
        fact = r.get("fact") or {}
        if r.get("step") != a.step or fact.get("status") != "answer" or (ids and r["id"] not in ids):
            continue
        if r["id"] not in qs:
            missing.append(r["id"])
            continue
        q = qs[r["id"]]
        out.append({"id": r["id"], "set": q["set"], "label": q["label"], "question": q["question"],
                    "claims": [{k: c[k] for k in ("text", "quote", "quote_extra") if k in c} for c in fact["claims"]]})
    if missing:
        raise SystemExit(f"REFUSED: {len(missing)} rows have no question in the sets")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), "utf-8")
    print(f"{a.out}: {len(out)} fact replies (status answer), {sum(len(r['claims']) for r in out)} claims; "
          f"claims per reply {dict(sorted(Counter(len(r['claims']) for r in out).items()))}; source sha256 {sha(a.matrix)}")


def outcome(verdicts: list[str]) -> str:
    return "blocked" if "no" in verdicts else "inferred" if "partial" in verdicts else "passed"


def run(a) -> None:
    import truth_check
    if a.fake:
        llm = lambda messages, schema: json.dumps({"verdicts": [  # noqa: E731
            {"index": s["index"], "verdict": a.fake} for s in json.loads(messages[1]["content"])["statements"]]})
    else:
        import reason
        import llm1_host
        template = llm1_host.MODELS.get(a.model_name, {}).get("template", {"enable_thinking": False})
        llm = lambda messages, schema: reason.endpoint_llm(messages, schema, a.url, a.model, template)  # noqa: E731
    rows = jsonl(a.input)
    a.out.mkdir(parents=True, exist_ok=True)
    old = json.loads((a.out / "provenance.json").read_text()) if (a.out / "provenance.json").exists() else {}
    prov = {"input_sha256": sha(a.input), "input_rows": len(rows), "prompt_sha256": sha(truth_check.PROMPT),
            "truth_check_sha256": sha(ROOT / "truth_check.py"), "replay_sha256": sha(Path(__file__)),
            "model": "fake:" + a.fake if a.fake else a.model, "model_name": a.model_name, "url": None if a.fake else a.url,
            "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    pinned = ("input_sha256", "prompt_sha256", "truth_check_sha256", "model")
    if old and any(old.get(k) != prov[k] for k in pinned):  # a revised prompt never resumes the old verdicts
        raise SystemExit(f"REFUSED: {a.out} holds verdicts of another input, prompt, truth_check or model; use a new --out")
    # a failed reply is tried again on resume; the last row of an id is the one that counts
    done = {r["id"] for r in jsonl(a.out / "verdicts.jsonl") if r["status"] == "ok"}
    prov["resumed_from"] = len(done)
    (a.out / "provenance.json").write_text(json.dumps(prov, indent=1) + "\n")
    cut = 0
    with (a.out / "verdicts.jsonl").open("a", encoding="utf-8") as f:
        for r in rows:
            if r["id"] in done:
                continue
            if a.deadline and time.time() > a.deadline:
                cut += 1
                continue
            t0 = time.perf_counter()
            rec = {"id": r["id"], "n": len(r["claims"]),  # ids and verdicts only: no set or label (sealed side)
                   "lang_pairs": [truth_check.lang_pair(c) for c in r["claims"]],
                   "target": [i for i, c in enumerate(r["claims"], 1) if (r["id"], True) == (TARGET[0], TARGET[1] in c["text"])]}
            try:
                v = truth_check.verify(llm, r["question"], r["claims"])
                rec |= {"status": "ok", "verdicts": v, "outcome": outcome(v)}
            except truth_check.Failed as exc:
                rec |= {"status": "failed", "error": exc.kind}
            rec["s"] = round(time.perf_counter() - t0, 3)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
    got = list({r["id"]: r for r in jsonl(a.out / "verdicts.jsonl")}.values())
    prov |= {"ended": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rows": len(got), "not_run_deadline": cut,
             "failed": Counter(r.get("error") for r in got if r["status"] == "failed")}
    (a.out / "provenance.json").write_text(json.dumps(prov, indent=1) + "\n")
    print(f"truth1 replay: {len(got)} of {len(rows)} replies, failed {sum(prov['failed'].values())}, cut {cut}")


def report(a) -> None:
    last = {r["id"]: r for r in jsonl(a.verdicts)}  # a retried reply: its last row
    meta = {r["id"]: r for r in jsonl(a.input)}
    rows = [r | {"set": meta[r["id"]]["set"], "label": meta[r["id"]]["label"]} for r in last.values() if r["status"] == "ok"]
    failed = [r["id"] for r in last.values() if r["status"] != "ok"]
    not_run = sorted(set(meta) - set(last))
    verdict = verdicts_by_id(a.matrix, a.judge, a.step1)
    claims = [(r, i, v, lp) for r in rows for i, (v, lp) in enumerate(zip(r["verdicts"], r["lang_pairs"]), 1)]
    by_pair = {}
    for _, _, v, lp in claims:
        by_pair.setdefault(lp, Counter())[v] += 1
    correct = [r for r in rows if (verdict.get(r["id"]) or {}).get("verdict") == "correct" and not verdict[r["id"]]["fe"]]
    c_claims = [(r["id"], i, v) for r in correct for i, v in enumerate(r["verdicts"], 1)]
    c_no = [f"{i}#{n}" for i, n, v in c_claims if v == "no"]
    c_partial = [f"{i}#{n}" for i, n, v in c_claims if v == "partial"]
    ok_verdicts = ("correct", "partial")
    pass_rows = [r for r in rows if (r["set"] == "dev150" and r["label"] == "PASS") or
                 (r["set"] != "dev150" and (verdict.get(r["id"]) or {}).get("verdict") in ok_verdicts
                  and not verdict[r["id"]]["fe"])]
    pass_to_abstain = sorted(r["id"] for r in pass_rows if "yes" not in r["verdicts"])
    lenient_to_abstain = sorted(r["id"] for r in pass_rows if not set(r["verdicts"]) & {"yes", "partial"})
    target = next((r for r in rows if r["id"] == TARGET[0]), None)
    t_verdicts = [target["verdicts"][i - 1] for i in target["target"]] if target and target.get("target") else []
    share = len(c_partial) / len(c_claims) if c_claims else 0.0
    rule_i = ("not_measured: rd-023 failed or not run; run it again before using the one prompt revision"
              if not t_verdicts else "T2 works on rd-023" if all(v in ("no", "partial") for v in t_verdicts) else
              "T2 ineffective: revise the prompt once (the only time); still not -> fable-planner")
    rules = {
        "i": {"rd023_02_01_verdicts": t_verdicts,
              "pass": bool(t_verdicts) and all(v in ("no", "partial") for v in t_verdicts), "then": rule_i},
        "ii": {"no_in_correct": len(c_no), "ids": c_no, "pass": len(c_no) <= 2,
               "then": "ok" if len(c_no) <= 2 else "the same single prompt revision as (i)"},
        "iii": {"pass_to_abstain_strict": pass_to_abstain, "use": "strict" if not pass_to_abstain else "lenient",
                "pass_to_abstain_lenient": lenient_to_abstain},
        "iv": {"partial_in_correct": len(c_partial), "claims_in_correct": len(c_claims), "share": round(share, 4),
               "too_strict_label": share > 0.05, "then": "record in Result; does not stop T8" if share > 0.05 else "ok"}}
    out = {"replies": len(rows), "failed": failed, "not_run": not_run, "claims": len(claims),
           # the stored fact claims carry no quote_extra (PH-6 neighbour-line numbers): the live check may see more
           "claims_with_quote_extra_in_input": sum("quote_extra" in c for r in meta.values() for c in r["claims"]),
           "verdicts": dict(Counter(v for _, _, v, _ in claims)), "outcomes": dict(Counter(r["outcome"] for r in rows)),
           "by_language_pair": {k: dict(v) for k, v in sorted(by_pair.items())},
           "correct_replies": len(correct), "partial_ids_in_correct": c_partial,
           "unjudged": sorted(r["id"] for r in rows if r["id"] not in verdict), "rules": rules,
           "median_s": sorted(r["s"] for r in last.values())[len(last) // 2] if last else None}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps({k: out[k] for k in ("replies", "claims", "verdicts", "outcomes", "correct_replies")}, ensure_ascii=False))
    for k, v in rules.items():
        print(f"rule ({k}):", json.dumps(v, ensure_ascii=False))


def gate(a) -> None:
    """On the host, between T7 and T8: rules (i) and (ii) from the replay and the ids of the correct replies (made
    locally by `correct-ids`, the report's definition). Exit 0 = both hold, T8 may run; 3 = not."""
    last = {r["id"]: r for r in jsonl(a.verdicts)}
    correct = set(json.loads(a.correct.read_text()))
    target = last.get(TARGET[0])
    t = [target["verdicts"][i - 1] for i in target["target"]] if target and target["status"] == "ok" else []
    rule_i = bool(t) and all(v in ("no", "partial") for v in t)
    no = [f"{r['id']}#{n}" for r in last.values() if r["id"] in correct and r["status"] == "ok"
          for n, v in enumerate(r["verdicts"], 1) if v == "no"]
    failed = sum(r["status"] != "ok" for r in last.values())
    rows = len(jsonl(a.input))
    ok_rows = sum(r["status"] == "ok" for r in last.values())
    print(json.dumps({"rule_i": rule_i, "rd023": t, "rule_ii": len(no) <= 2, "no_in_correct": no, "failed": failed,
                      "ok_rows": ok_rows, "input_rows": rows}))
    raise SystemExit(0 if rule_i and len(no) <= 2 and ok_rows == rows else 3)  # an unfinished replay is no pass


def correct_ids(a) -> None:
    v = verdicts_by_id(a.matrix, a.judge, a.step1)
    ids = sorted(i for i, x in v.items() if x["verdict"] == "correct" and not x["fe"])
    a.out.write_text(json.dumps(ids) + "\n")
    print(f"{a.out}: {len(ids)} ids")


def verdicts_by_id(matrix_path: Path, judge: Path, step1: Path) -> dict[str, dict]:
    """id -> {"verdict", "fe"}: the Update-1 session's merged verdict of its flow reply, by step2_report's own rule
    (the first judge's verdict, a factual error only when both flag it; a reply equal to a judged step 1 reply keeps
    that verdict, Eval-2)."""
    import matrix
    import step2_report
    rows = {(r["id"], r["step"]): r for r in matrix_rows(matrix_path) if "error" not in r and not r.get("llm_unreachable")}
    second = {r["key"]: r for p in sorted(judge.glob("J2*.jsonl")) for r in matrix.jsonl(p)}
    extra = {r["key"]: {"verdict": r["verdict"], "fe": bool(r["factual_error"] and second.get(r["key"], {}).get("factual_error")),
                        "strict": r.get("strict_score"), "nov05": r.get("nov05_score")}
             for p in sorted(judge.glob("J1*.jsonl")) for r in matrix.jsonl(p)}
    qs = matrix.questions()
    s1 = step2_report.step1(step1)
    verdict = {**s1[2], **extra}
    out = {}
    for q in qs:
        row = rows.get((q["id"], "flow"))
        if row:
            got = verdict.get(step2_report.key(q["id"], row["reply"].get("reply")))
            if got:
                out[q["id"]] = {"verdict": got["verdict"], "fe": got["fe"]}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--matrix", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--step", default="flow")
    p.add_argument("--sets", type=Path, help="question files as matrix.py --sets (the sealed side)")
    p.add_argument("--ids")
    r = sub.add_parser("run")
    r.add_argument("--input", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--url", default="http://127.0.0.1:8000")
    r.add_argument("--model")
    r.add_argument("--model-name", default="qwen3.6-27b-int4")
    r.add_argument("--deadline", type=float, help="epoch seconds: no reply starts after it")
    r.add_argument("--fake", choices=("yes", "partial", "no"), help="local check: every claim gets this verdict")
    t = sub.add_parser("report")
    t.add_argument("--verdicts", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--input", type=Path, default=ROOT / "eval/truth1/dev_input.jsonl", help="the replayed input (set, label)")
    t.add_argument("--matrix", type=Path, default=ROOT / "gpu_job/upd1/out/flow1_result.tgz")
    t.add_argument("--judge", type=Path, default=ROOT / "gpu_job/upd1/judge")
    t.add_argument("--step1", type=Path, default=ROOT / "gpu_job/flow1")
    g = sub.add_parser("gate")
    g.add_argument("--verdicts", type=Path, required=True)
    g.add_argument("--correct", type=Path, default=ROOT / "eval/truth1/correct_ids.json")
    g.add_argument("--input", type=Path, default=ROOT / "eval/truth1/dev_input.jsonl")
    c = sub.add_parser("correct-ids")
    c.add_argument("--out", type=Path, default=ROOT / "eval/truth1/correct_ids.json")
    c.add_argument("--matrix", type=Path, default=ROOT / "gpu_job/upd1/out/flow1_result.tgz")
    c.add_argument("--judge", type=Path, default=ROOT / "gpu_job/upd1/judge")
    c.add_argument("--step1", type=Path, default=ROOT / "gpu_job/flow1")
    a = ap.parse_args()
    if a.cmd == "run" and not (a.fake or a.model):
        ap.error("run needs --model (or --fake)")
    {"prepare": prepare, "run": run, "report": report, "gate": gate, "correct-ids": correct_ids}[a.cmd](a)


if __name__ == "__main__":
    main()
