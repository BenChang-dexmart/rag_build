"""預設有據 v2 CPU acceptance (reviews/2026-11-25-fable-post-pre1.md (b) v2): replay the recorded pre1 dev replies
(gpu_job/pre1/out, 599 rows: the six final2 dev sets + dev_sibling / dev_unstated / dev_layout; product code unchanged
since that run's commit 727215a) through the default rule. Nothing under /data/*-sealed is read. Judge labels: pre1
J1/J2 first, then final2, then final1 (pre1 replies of the 507 equal final2's except g4d-018 and rd-005, which pre1
re-judged). Prints counts, ids and dev claim texts only.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/default_rule/replay_v2.py"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import mvp4  # noqa: E402
import retrieve  # noqa: E402

DATA = Path("/data/Dexmart/rag/gpu_job")  # gitignored run outputs live in the main checkout only
SETS = ("dev", "dev_neg", "dev_overlap", "dev_proto", "dev_sel", "dev_table", "dev_sibling", "dev_unstated", "dev_layout")
RUN = DATA / "pre1/out"
QF = ["eval/proto/dev_proto.jsonl", "eval/proto/dev_neg.jsonl", "eval/overlap/dev_overlap.jsonl", "eval/table/dev_table.jsonl",
      "eval/sel/dev_sel.jsonl", "eval/mvp3_dev.jsonl", "eval/reason1/ai_dev.jsonl", "eval/graph1/dev_g3.jsonl",
      "eval/graph1/dev_g4.jsonl", "eval/graph1/dev_g5.jsonl", "eval/sibling/dev_sibling.jsonl",
      "eval/unstated/dev_unstated.jsonl", "eval/layout/dev_layout.jsonl"]
OK = {"correct", "partial", "no_answer_ok"}
EXPECTED_FLIPS = {"dt-008", "du-017"}


def rows(s: str) -> list[dict]:
    assert s in SETS
    return [json.loads(x) for x in (RUN / s / "matrix.jsonl").read_text("utf-8").splitlines()]


def labels() -> dict[tuple[str, str], tuple[str, tuple[str, str]]]:
    """(set, id) -> (run the labels come from, (J1 label, J2 label)); later runs overwrite earlier ones."""
    out = {}
    for run in ("final1", "final2", "pre1"):
        js = [{(r["file"].removesuffix(".jsonl").split(".")[0], r["id"]): r["label"]
               for r in map(json.loads, (DATA / f"{run}/judge/J{n}.jsonl").read_text("utf-8").splitlines())} for n in (1, 2)]
        for k in js[0].keys() & js[1].keys():
            out[k] = (run, (js[0][k], js[1][k]))
    return out


def main() -> int:
    Q = {q["id"]: q["question"] for f in QF for q in map(json.loads, (ROOT / f).read_text("utf-8").splitlines())}
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    lab = labels()
    cnt, drops, flips, reasons_of = collections.Counter(), [], [], {}
    for s in SETS:
        for r in rows(s):
            cnt["rows"] += 1
            key, fact, reply = (s, r["id"]), r.get("fact") or {}, r["reply"]
            run_, (l1, l2) = lab.get(key, (None, (None, None)))
            ok_rows = l1 in OK and l2 in OK
            cnt["judged_rows"] += run_ is not None
            cnt["both_ok_rows"] += ok_rows
            passages = [mvp4.passage(c, by_id) for c in (fact.get("trace") or {}).get("chunk_ids") or []]
            # 1. fact claims (mvp4.answer -> check): rebuild with the rule off, then the rule on, same passage
            fact_drop = []
            for cl in fact.get("claims") or []:
                reasons = reasons_of.setdefault(r["id"], [])
                cnt["fact_claims"] += 1
                want, hit = (cl["doc_id"], *cl["pages"]), None
                mvp4.DEFAULT_RULE = False
                for i in range(1, len(passages) + 1):
                    got = mvp4.check({"text": cl["text"], "passage": i, "quote": cl["quote"]}, passages, Q[r["id"]])
                    if not isinstance(got, str) and tuple(got) == want:
                        hit = i
                        break
                mvp4.DEFAULT_RULE = True
                direct = mvp4.default_stated(cl, {"doc_id": cl["doc_id"]}, want)
                if hit is None:
                    cnt["fact_claims_not_rebuilt"] += 1
                    kept = direct
                else:
                    got = mvp4.check({"text": cl["text"], "passage": hit, "quote": cl["quote"]}, passages, Q[r["id"]])
                    kept = got != "default not stated"
                    reasons.append(got if isinstance(got, str) else "kept")
                    cnt["fact_claims_rebuilt"] += 1
                    cnt["rebuilt_vs_direct_disagree"] += kept != direct
                if not kept:
                    fact_drop.append(cl)
            # 2. reply claims (what the judges saw), every one through the rule (an upper bound for other routes)
            reply_drop = [cl for cl in reply.get("claims") or [] if cl.get("doc_id") and cl.get("quote")
                          and not mvp4.default_stated(cl, {"doc_id": cl["doc_id"]}, (cl["doc_id"], *cl["pages"]))]
            cnt["reply_claims"] += len(reply.get("claims") or [])
            cnt["fact_claims_dropped"] += len(fact_drop)
            cnt["reply_claims_dropped"] += len(reply_drop)
            if ok_rows:
                cnt["both_ok_claims"] += len(reply.get("claims") or []) + len(fact.get("claims") or [])
                cnt["both_ok_claims_dropped"] += len(reply_drop) + len(fact_drop)
            for cl in {id(x): x for x in fact_drop + reply_drop}.values():
                drops.append({"set": s, "id": r["id"], "labels": [l1, l2], "label_run": run_, "text": cl["text"], "quote": cl["quote"][:160]})
            fact_flip = fact.get("status") == "answer" and fact.get("claims") and len(fact_drop) == len(fact["claims"])
            reply_flip = reply["status"] == "answer" and reply.get("claims") and len(reply_drop) == len(reply["claims"])
            if fact_flip or reply_flip:
                flips.append({"set": s, "id": r["id"], "labels": [l1, l2], "fact_flip": bool(fact_flip), "reply_flip": bool(reply_flip)})
    print(json.dumps(dict(cnt), ensure_ascii=False))
    print("answer->abstain:", json.dumps(flips, ensure_ascii=False))
    for d in drops:
        print("DROP", json.dumps(d, ensure_ascii=False))
    for s, i in (("dev_table", "dt-008"), ("dev_table", "dt-009"), ("dev_table", "dt-010"), ("dev_unstated", "du-017")):
        r = next(x for x in rows(s) if x["id"] == i)
        print(i, "check() on rebuilt passage:", reasons_of.get(i))
        print(i, r["reply"]["status"], "dropped" if any(d["id"] == i for d in drops) else "unchanged", lab.get((s, i)))
    bad_ok = sorted({d["id"] for d in drops if d["labels"][0] in OK and d["labels"][1] in OK})
    extra = sorted({f["id"] for f in flips} - EXPECTED_FLIPS)
    missing = sorted(EXPECTED_FLIPS - {f["id"] for f in flips})
    print("ACCEPT (1) ok-sentence drops:", bad_ok, "| extra answer->abstain:", extra, "| expected flips missing:", missing)
    return 0


if __name__ == "__main__":
    sys.exit(main())
