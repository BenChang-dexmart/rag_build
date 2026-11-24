#!/usr/bin/env python3
"""dev_proto on a GPU run: mechanical status per question and the blind judges' input (no verdict here).

usage: DEXRAG_MVP=3 python3 eval/proto/gpu_report.py MATRIX_JSONL OUT_DIR [QUESTIONS_JSONL, default dev_proto.jsonl]

Reads the dev_proto row's matrix.jsonl (step flow, engine.ask(question)) and eval/proto/dev_proto.jsonl. Writes
OUT_DIR/report.json and OUT_DIR/judge_items.jsonl: one row per question with the question, expected answer, gold quotes
and the system's reply (status, text, cited titles and pages); no run or version name.

Status mapping, fixed before the results were read: reply.status `answer` = answered; `clarify` = clarify; `abstain` =
abstain; anything else (business / handoff) is listed under its own name. A row with an error or every LLM request
unreachable is `error`. Positive kinds (the checker's own rule, check_dev_proto.PROTO_NAME): product named (products
not empty), protocol name (no product, PROTO_NAME matches the question), neither. "Answered" is a proxy for the judged
answer rate (correct + partial + no_answer_ok) only.
"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_dev_proto import PROTO_NAME  # noqa: E402


def p95(xs):
    xs = sorted(xs)
    return xs[max(0, -(-95 * len(xs) // 100) - 1)]


def kind(q):
    if q["expected_gate"] != "PASS":
        return q["expected_gate"]
    if q["products"]:
        return "pass_product_named"
    return "pass_protocol_name" if PROTO_NAME.search(q["question"]) else "pass_no_product_no_protocol_name"


def main(matrix: Path, out: Path, questions: Path = HERE / "dev_proto.jsonl") -> None:
    qs = [json.loads(s) for s in questions.read_text("utf-8").splitlines() if s.strip()]
    rows = {}
    for s in matrix.read_text("utf-8").splitlines():
        if s.strip():
            r = json.loads(s)
            rows[r["id"]] = r  # a later row of the same id is the resumed one
    out.mkdir(parents=True, exist_ok=True)
    per, items = {}, []
    for q in qs:
        r = rows.get(q["id"])
        if r is None:
            status = "not_run"
        elif "error" in r or r.get("llm_unreachable"):
            status = "error"
        else:
            status = (r.get("reply") or {}).get("status") or "none"
        reply = (r or {}).get("reply") or {}
        per[q["id"]] = {"kind": kind(q), "expected_gate": q["expected_gate"], "status": status,
                        "next": (reply.get("flow") or {}).get("next"), "gate": (reply.get("trace") or {}).get("gate"),
                        "wall_s": (r or {}).get("wall_s"), "llm_failed": len((r or {}).get("llm_failed") or [])}
        claims = reply.get("claims") or []
        items.append({"id": q["id"], "question": q["question"], "expected_gate": q["expected_gate"],
                      "expected": q["expected"], "gold": q["gold"], "status": status, "reply": reply.get("reply"),
                      "cited": [{"title": c.get("title"), "doc_id": c.get("doc_id"), "page": c.get("page")}
                                for c in claims if isinstance(c, dict)]})
    want = {"PASS": "answer", "CLARIFY": "clarify", "ABSTAIN": "abstain"}
    kinds = {}
    for k in ("pass_no_product_no_protocol_name", "pass_protocol_name", "pass_product_named", "CLARIFY", "ABSTAIN"):
        ids = [i for i, v in per.items() if v["kind"] == k]
        st = Counter(per[i]["status"] for i in ids)
        kinds[k] = {"n": len(ids), "status": dict(st),
                    "not_as_expected": sorted(i for i in ids if per[i]["status"] != want[per[i]["expected_gate"]])}
    pos = [v for v in per.values() if v["expected_gate"] == "PASS"]
    walls = [v["wall_s"] for v in per.values() if v["wall_s"] is not None]
    report = {"matrix": str(matrix), "n": len(qs), "run": sum(v["status"] not in ("not_run",) for v in per.values()),
              "pass_answered": sum(v["status"] == "answer" for v in pos), "pass_n": len(pos), "kinds": kinds,
              "negatives_answered": sorted(i for i, v in per.items() if v["expected_gate"] != "PASS" and v["status"] == "answer"),
              "llm_failed_rows": sum(bool(v["llm_failed"]) for v in per.values()),
              "errors": sorted(i for i, v in per.items() if v["status"] == "error"),
              "median_s": round(statistics.median(walls), 2) if walls else None,
              "p95_s": round(p95(walls), 2) if walls else None, "per_question": per}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", "utf-8")
    with (out / "judge_items.jsonl").open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "per_question"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), *(Path(a) for a in sys.argv[3:4]))
