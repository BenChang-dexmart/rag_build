"""Class B / C reproduction: rebuild the recorded passages (trace.chunk_ids) and run mvp4.check on the dropped claim's
recorded text with a stand-in quote. The model's own quote is not recorded for dropped claims (trace.dropped keeps
text, reason, passage), so the stand-in is the passage line that prints the gold fact; the result shows whether the
recorded reason follows from the claim text alone, whatever line of that passage the model quoted.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/repro_b.py"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
import mvp4, retrieve, mvp_index
from extract import outs, qs

BY_ID = {c["chunk_id"]: c for c in retrieve.load_chunks()}

def passages(i):
    return [mvp4.passage(c, BY_ID) for c in (outs[i]["fact"]["trace"] or {}).get("chunk_ids") or []]

def lines_with(p, needles):
    return [ln for ln in p["text"].split("\n") if all(n.lower() in ln.lower() for n in needles)]

# (row, dropped claim index, needles that pick the stand-in quote line in the cited passage)
CASES = [("dl-003", 0, ["1600h", "00h", "02h"]),
         ("dp-026", 0, ["60410010h"]), ("dp-026", 1, ["60610008h"]), ("dp-026", 2, ["60640020h"]),
         ("dn-008", 0, ["1A02h", "04h"]), ("dn-008", 1, ["1A02h", "02h"]),
         ("g3d-022", 0, ["200h+Node ID"]), ("g3d-022", 1, ["080h+Node ID"]),
         ("dp-062", 0, ["Method 11"]), ("dl-007", 0, ["Set-Points"]),
         ("mvp3-098", 0, ["Wig"])]

def run():
    out = []
    for i, k, needles in CASES:
        ps = passages(i)
        d = outs[i]["fact"]["trace"]["dropped"][k]
        q = qs[i]["question"]
        cands = []
        for j, p in enumerate(ps, 1):  # the cited passage first, then the others
            for ln in lines_with(p, needles):
                cands.append((j, ln))
        cands.sort(key=lambda x: x[0] != d["passage"])
        res = []
        for j, ln in cands[:4]:
            r = mvp4.check({"text": d["text"], "passage": j, "quote": ln.strip()}, ps, q)
            res.append({"passage": j, "cited": j == d["passage"], "quote": ln.strip()[:160], "check": r if isinstance(r, str) else list(r)})
        out.append({"id": i, "claim": d["text"], "recorded_reason": d["reason"], "recorded_passage": d["passage"],
                    "cited_passage_chunk": ps[d["passage"] - 1]["chunk_id"] if d["passage"] <= len(ps) else None,
                    "replay": res or "no line of any passage holds the needles"})
    return out

if __name__ == "__main__":
    for r in run():
        print(json.dumps(r, ensure_ascii=False))
