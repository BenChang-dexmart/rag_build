"""預設有據 CPU acceptance (reviews/2026-11-25-fable-post-final2.md (b)): replay the final2 dev replies through the
default rule. Reads only the six dev-set folders of the final2 run (never old_off) and, for rows whose judge labels come
from final1, the same dev-set folders of the final1 run to confirm the reply is unchanged. Prints counts, ids and dev
claim texts only. Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/default_rule/replay.py"""
from __future__ import annotations

import collections
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import mvp4  # noqa: E402
import retrieve  # noqa: E402

DEV_SETS = ("dev", "dev_neg", "dev_overlap", "dev_proto", "dev_sel", "dev_table")
RUN, PREV = Path("/data/final1-sealed/run/out"), Path("/data/final1-sealed/run_final1_330d4c9/out")
QF = ["eval/proto/dev_proto.jsonl", "eval/proto/dev_neg.jsonl", "eval/overlap/dev_overlap.jsonl", "eval/table/dev_table.jsonl",
      "eval/sel/dev_sel.jsonl", "eval/mvp3_dev.jsonl", "eval/reason1/ai_dev.jsonl", "eval/graph1/dev_g3.jsonl",
      "eval/graph1/dev_g4.jsonl", "eval/graph1/dev_g5.jsonl"]


def rows(base: Path, s: str) -> list[dict]:
    assert s in DEV_SETS
    return [json.loads(x) for x in (base / s / "matrix.jsonl").read_text("utf-8").splitlines()]


def labels() -> dict[tuple[str, str], tuple[str, tuple[str, str]]]:
    """(set, id) -> (run the labels come from, (J1 label, J2 label)); final2 first, final1 for rows not re-judged."""
    out = {}
    for run in ("final1", "final2"):
        js = [{(r["file"].removesuffix(".jsonl").split(".")[0], r["id"]): r["label"]
               for r in map(json.loads, (ROOT / f"gpu_job/{run}/judge/J{n}.jsonl").read_text("utf-8").splitlines())} for n in (1, 2)]
        for k in js[0].keys() & js[1].keys():
            out[k] = (run, (js[0][k], js[1][k]))
    return out


def main() -> int:
    Q = {q["id"]: q["question"] for f in QF for q in map(json.loads, (ROOT / f).read_text("utf-8").splitlines())}
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    lab = labels()
    prev = {(s, r["id"]): r["reply"]["reply"] for s in DEV_SETS for r in rows(PREV, s)}
    cnt, drops, flips, stale = collections.Counter(), [], [], []
    for s in DEV_SETS:
        for r in rows(RUN, s):
            cnt["rows"] += 1
            key, fact, reply = (s, r["id"]), r.get("fact") or {}, r["reply"]
            run_, (l1, l2) = lab.get(key, (None, (None, None)))
            if run_ == "final1" and prev.get(key) != reply["reply"]:
                stale.append(key)  # final1 labels describe another reply: not used
                run_, l1, l2 = None, None, None
            both_correct = l1 == l2 == "correct"
            cnt["both_correct_rows"] += both_correct
            passages = [mvp4.passage(c, by_id) for c in (fact.get("trace") or {}).get("chunk_ids") or []]
            # 1. fact claims (mvp4.answer -> check): rebuild with the rule off, then the rule on, same passage
            fact_drop = []
            for cl in fact.get("claims") or []:
                cnt["fact_claims"] += 1
                want, hit = (cl["doc_id"], *cl["pages"]), None
                mvp4.DEFAULT_RULE = False
                for i in range(1, len(passages) + 1):
                    got = mvp4.check({"text": cl["text"], "passage": i, "quote": cl["quote"]}, passages, Q[r["id"]])
                    if not isinstance(got, str) and tuple(got) == want:
                        hit = i
                        break
                mvp4.DEFAULT_RULE = True
                if hit is None:
                    cnt["fact_claims_not_rebuilt"] += 1
                    direct = mvp4.default_stated(cl, {"doc_id": cl["doc_id"]}, want)
                else:
                    got = mvp4.check({"text": cl["text"], "passage": hit, "quote": cl["quote"]}, passages, Q[r["id"]])
                    direct = got != "default not stated"
                    cnt["fact_claims_rebuilt"] += 1
                    if direct != mvp4.default_stated(cl, {"doc_id": cl["doc_id"]}, want):
                        cnt["rebuilt_vs_direct_disagree"] += 1
                if not direct:
                    fact_drop.append(cl)
            # 2. reply claims (what the judges saw), every one through the rule (an upper bound for other routes)
            reply_drop = [cl for cl in reply.get("claims") or [] if cl.get("doc_id") and cl.get("quote")
                          and not mvp4.default_stated(cl, {"doc_id": cl["doc_id"]}, (cl["doc_id"], *cl["pages"]))]
            cnt["reply_claims"] += len(reply.get("claims") or [])
            cnt["fact_claims_dropped"] += len(fact_drop)
            cnt["reply_claims_dropped"] += len(reply_drop)
            if both_correct:
                cnt["both_correct_claims"] += len(reply.get("claims") or [])
                cnt["both_correct_claims_dropped"] += len(reply_drop)
            for cl in {id(x): x for x in fact_drop + reply_drop}.values():
                drops.append({"set": s, "id": r["id"], "labels": [l1, l2], "label_run": run_, "text": cl["text"], "quote": cl["quote"][:160]})
            fact_flip = fact.get("status") == "answer" and fact.get("claims") and len(fact_drop) == len(fact["claims"])
            reply_flip = reply["status"] == "answer" and reply.get("claims") and len(reply_drop) == len(reply["claims"])
            if fact_flip or reply_flip:
                flips.append({"set": s, "id": r["id"], "labels": [l1, l2], "fact_flip": bool(fact_flip), "reply_flip": bool(reply_flip)})
    print(json.dumps(dict(cnt), ensure_ascii=False))
    print("final1 labels not used (reply changed):", stale)
    print("answer->abstain:", json.dumps(flips, ensure_ascii=False))
    for d in drops:
        print("DROP", json.dumps(d, ensure_ascii=False))
    for k in (("dev_table", "dt-008"), ("dev_table", "dt-009"), ("dev_table", "dt-010")):
        r = next(x for x in rows(RUN, k[0]) if x["id"] == k[1])
        print(k[1], r["reply"]["status"], "dropped" if any(d["id"] == k[1] for d in drops) else "unchanged", lab.get(k))
    return 0


if __name__ == "__main__":
    sys.exit(main())
