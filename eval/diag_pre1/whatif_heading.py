"""What-if (in memory) for 'quote is a heading' (mvp4.py check, PH-11 / FACT4_HEADING branch). Today a heading quote
passes only when the claim prints numbers and all of them are heading values. Candidate H: numbers the question states
are left out first (as the ordinary number check already does, in_q), and the heading must print at least one number
the question states (it is the heading of the asked item); then the remaining claim numbers must be heading values.
Sweep: every recorded pre1 dropped claim with reason 'quote is a heading' (dev_sel / ai_dev included, labelled); the
model's quote is not recorded, so each heading line of the cited passage is tried and the claim counts as kept when
any heading line passes H. Prints per row: claim, heading tried, verdict, judge labels.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/whatif_heading.py"""
import collections, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
from repro_b import passages, mvp4
from extract import outs, qs, judges

def H(claim_text, heading, question):
    qn = set(mvp4.DIGIT_RUN_RX.findall(question))
    hn = mvp4.heading_numbers(heading)
    rest = set(mvp4.DIGIT_RUN_RX.findall(claim_text)) - qn
    return bool(hn & qn) and rest <= hn

if __name__ == "__main__":
    c = collections.Counter()
    for i, o in sorted(outs.items()):
        for part in ("fact",):
            for d in ((o.get(part) or {}).get("trace") or {}).get("dropped") or []:
                if d.get("reason") != "quote is a heading":
                    continue
                ps = passages(i)
                p = ps[d["passage"] - 1] if 0 < d["passage"] <= len(ps) else None
                heads = [ln.lstrip("# ").strip() for ln in (p["text"].split("\n") if p else []) if ln.startswith("#")]
                ok = [h for h in heads if H(d["text"], h, qs[i]["question"])]
                lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values())) or ("unjudged",)
                c[f"{'kept' if ok else 'still dropped'} {lab}"] += 1
                print(f"{i} [{o['set']}] {'KEPT' if ok else 'drop'} | {d['text'][:90]} | {(ok or heads or [''])[0][:80]} | final {o['reply'].get('status')} | {lab}")
    print(dict(c))
