"""The desk over the stored outputs of the 728 development and 400 G5 questions (docs/briefs/2026-12-21/service-flow.md).

  DEXRAG_MVP=3 python -m eval.fixround.replay OUTDIR          the replies this tree sends, on the CPU
  python eval/desk/check.py OUTDIR                             ids and counts only

1. front() takes none of the 1128 questions. 2. layout() leaves the reply as it is, and its four sections hold every
claim (text, manual, page), every other line and every attached table once and whole: put together again they are the
reply. 3. No reply says that a person already has the question."""
import collections
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import desk  # noqa: E402

G5 = Path("/data/gate5-sealed")
HANDED = re.compile(r"已(?:經)?(?:為您)?轉|Referred to|has been (?:sent|transferred|forwarded)", re.I)


def read(p):
    return [json.loads(x) for x in Path(p).read_text("utf-8").splitlines() if x.strip()]


def whole(out: dict, reply: dict) -> bool:
    """An answer of the reasoning entry (the release runs none): shown whole, its citations inside."""
    return out["desk"] == "answer" and [a["text"] for a in out["sections"]["answer"]] == [reply["reply"]] and not out["sections"]["sources"]


def problems(reply: dict, question: str) -> list[str]:
    before = copy.deepcopy(reply)
    out, lg, bad = desk.layout(reply, question), desk.lang(question), []
    sec, claims = out["sections"], reply.get("claims") or []
    if reply != before:
        bad.append("reply changed")
    if HANDED.search(json.dumps(sec, ensure_ascii=False) + out["text"]):
        bad.append("says handed over")
    if not (sec["answer"] and sec["next"]):
        bad.append("empty section")
    by_n = {s["n"]: (s["title"], s["page"]) for s in sec["sources"]}
    if len(set(by_n.values())) != len(sec["sources"]) or {n for a in sec["answer"] for n in a["refs"]} - set(by_n):
        bad.append("sources")
    if any(x not in out["text"] for x in [a["text"] for a in sec["answer"]] + [n["text"] for n in sec["notes"]]
           + [v for s in by_n.values() for v in s]):
        bad.append("plain text lacks a section item")
    if whole(out, reply):
        return bad
    if out["desk"] == "answer":
        # against the claims themselves, not through the reply
        want = [(c["text"], c.get("title") or c.get("doc_id"), desk._page(c.get("pages") or c["cite"][1:], lg)) for c in claims]
        if [(a["text"], *by_n[a["refs"][0]]) for a in sec["answer"] if len(a["refs"]) == 1] != want:
            bad.append("claims")
        if any(str(p) not in by_n[a["refs"][0]][1] for a, c in zip(sec["answer"], claims) if a["refs"] for p in c.get("pages") or c["cite"][1:]):
            bad.append("pages")
        # the reply's lines are the claims' lines and the notes, nothing else
        lines = [f"{t}（{d}，{p}）" for t, d, p in want] + [n["text"] for n in sec["notes"]]
        got = re.sub(r"(?m)^(?:（推論）|\(Inferred\) )", "", re.sub(r"(?m)^\d+\. ", "", reply["reply"]))
        if collections.Counter(re.sub(r"(?m)^\d+\. ", "", "\n".join(lines)).split("\n")) != collections.Counter(x for x in got.split("\n") if x):
            bad.append("lines")
    if out["desk"] == "highrisk":
        body = reply["reply"].split("\n\n", 1)[1]
        if "\n\n".join(n["text"] for n in sec["notes"]) != body or any(t["text"] not in out["text"] for t in reply["handoff"]["tables"]):
            bad.append("tables")
        if len(sec["notes"]) != len(reply["handoff"]["tables"]) or not sec["sources"]:
            bad.append("table sources")
    return bad


def main(out: Path) -> int:
    failed = 0
    for name, folder, questions in (("dev", out, "/data/Dexmart/rag/gpu_job/value-v1b/gate/questions.jsonl"),
                                    ("g5", G5 / "run/fix/replay" / out.name, G5 / "facts.jsonl")):
        qs = {q["id"]: q["question"] for q in read(questions)}
        taken = [(i, k) for i, q in qs.items() if (k := desk.front(q))]
        rows = read(folder / f"{name}.jsonl")
        bad = [(x["id"], b) for x in rows if (b := problems(x["reply"], qs[x["id"]]))]
        kinds = collections.Counter(desk.layout(x["reply"], qs[x["id"]])["desk"] for x in rows)
        print(name, len(rows), "taken by the front door:", taken, "| kinds:", dict(kinds), "| claims:",
              sum(len(x["reply"].get("claims") or []) for x in rows), "| shown whole:", [x["id"] for x in rows if whole(desk.layout(x["reply"], qs[x["id"]]), x["reply"])],
              "| problems:", len(bad), bad)
        failed += len(bad) + len(taken) + (set(qs) != {x["id"] for x in rows})
    return failed != 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
