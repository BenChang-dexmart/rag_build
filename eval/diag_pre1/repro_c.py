"""Class C reproduction on CPU (recorded claims and quotes, passages rebuilt from trace.chunk_ids):
  dp-063: claim 1 'Method 1-14 使用原點開關搭配 Z 相' quotes the row 'Method 3-14'; it passes only because the
          question states 1 and 14 (mvp4.check's question exemption, in_q). Shown: check with the question / with ''.
  dp-072: the claim's quote supports the number (7 bytes per segment) but the cited page never prints 'block'.
  Term sweep (what-if, in memory): a kept claim is flagged when a Latin term (>= 4 letters, not a stop word) that the
  claim AND the question both print is absent from every page the claim cites. Counted over all recorded pre1 kept
  fact claims, by judge label of the row.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/repro_c.py"""
import collections, re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
from repro_b import passages, mvp4
from extract import outs, qs, judges

def rebuild(i, cl):
    ps = passages(i)
    for j in range(1, len(ps) + 1):
        r = mvp4.check({"text": cl["text"], "passage": j, "quote": cl["quote"]}, ps, qs[i]["question"])
        if not isinstance(r, str) and (r[0], r[1], r[2]) == (cl["doc_id"], *cl["pages"]):
            return j, ps
    return None, ps

def dp063():
    cl = outs["dp-063"]["fact"]["claims"][0]
    j, ps = rebuild("dp-063", cl)
    print("dp-063 claim:", cl["text"], "| quote:", cl["quote"])
    print("  passage", j, "check(question):", mvp4.check({"text": cl["text"], "passage": j, "quote": cl["quote"]}, ps, qs["dp-063"]["question"]))
    print("  check(no question):", mvp4.check({"text": cl["text"], "passage": j, "quote": cl["quote"]}, ps, ""))

STOP = set("what which when where with that this from have does should into will there their about many much more most "
           "than then also only each other used using value values used manual manuals drive drives please".split())
TERM = re.compile(r"[A-Za-z][A-Za-z\-]{3,}")

def terms(t):
    return {w.lower() for w in TERM.findall(t)} - STOP

def flagged(i, cl):
    shared = terms(cl["text"]) & terms(qs[i]["question"])
    pages = mvp4.pages_of(cl["doc_id"])
    text = " ".join(pages.get(p, "") for p in range(cl["pages"][0], cl["pages"][-1] + 1)).lower()
    return sorted(w for w in shared if w not in text)

def sweep():
    c, ex = collections.Counter(), collections.defaultdict(list)
    for i, o in sorted(outs.items()):
        if o.get("set") in ("dev_sel", "ai_dev"):
            continue
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values())) or ("unjudged",)
        rowflag = False
        for cl in (o.get("fact") or {}).get("claims") or []:
            c["claims"] += 1
            if f := flagged(i, cl):
                rowflag = True
                c[f"claims flagged {lab}"] += 1
                ex[lab].append((i, f))
        c[f"rows flagged {lab}"] += rowflag
    for k, v in sorted(c.items()):
        if k.startswith("rows flagged") and not v:
            continue
        print(" ", k, v)
    for lab, xs in ex.items():
        print(" ", lab, xs[:12])

if __name__ == "__main__":
    dp063()
    cl = outs["dp-072"]["fact"]["claims"][0]
    print("dp-072 claim:", cl["text"], "| flagged terms:", flagged("dp-072", cl))
    print("term sweep:")
    sweep()


def exemption_sweep():
    """Kept fact claims that pass only through the question exemption (check with the question passes, with '' fails),
    by row judge label; and among them, those where the exempted number sits in a range 'a-b' of the claim while the
    quote prints a range with the same other endpoint but a different one (dp-063's shape)."""
    RANGE = re.compile(r"(\d+)\s*[-~～到至]\s*(\d+)")
    c, ex = collections.Counter(), collections.defaultdict(list)
    for i, o in sorted(outs.items()):
        if o.get("set") in ("dev_sel", "ai_dev"):
            continue
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values())) or ("unjudged",)
        for cl in (o.get("fact") or {}).get("claims") or []:
            j, ps = rebuild(i, cl)
            if j is None:
                c["not rebuilt"] += 1
                continue
            if isinstance(mvp4.check({"text": cl["text"], "passage": j, "quote": cl["quote"]}, ps, ""), str):
                c[f"needs question {lab}"] += 1
                qr = {tuple(m.groups()) for m in RANGE.finditer(cl["quote"])}
                shape = any(any((a == x) != (b == y) for x, y in qr) for a, b in (m.groups() for m in RANGE.finditer(cl["text"])))
                if shape:
                    c[f"range-endpoint shape {lab}"] += 1
                    ex[lab].append(i)
    print("exemption sweep:", dict(c))
    print("  range-endpoint rows:", dict(ex))


if __name__ == "__main__" and "--exemption" in sys.argv:
    exemption_sweep()
