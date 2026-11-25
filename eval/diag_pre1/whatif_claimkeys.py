"""What-if (in memory): FT-3a run a second time AFTER the answer, on the object keys printed in the kept claims'
quotes (lookup_v3.keys(quote)), for fact answers whose question names no family and no series (scope.named empty on
the recorded route). A key that series_check.compare says differs would turn the answer into the ask-back.
Over all recorded pre1 rows (dev_sel / ai_dev excluded); prints every flip with its pre1 judge labels.
A second variant ('claim-cited series only') flips only when a claim cites a series chapter row (passage_scope has
series:) of a differing key -- an answer built only from the general chapter is left alone.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/whatif_claimkeys.py"""
import collections, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
import series_check, lookup_v3, scope
from extract import qs, judges, outs

if __name__ == "__main__":
    c = collections.Counter()
    for i, o in sorted(outs.items()):
        if o.get("set") in ("dev_sel", "ai_dev"):
            continue
        fact = o.get("fact") or {}
        if fact.get("status") != "answer":
            continue
        route = (fact.get("trace") or {}).get("route") or []
        if scope.named(qs[i]["question"], route):
            continue
        c["no-product answers"] += 1
        keys = list(dict.fromkeys(k for cl in fact.get("claims") or [] for k in lookup_v3.keys(cl.get("quote") or "")))
        diff = [k for k in keys if series_check.compare(k)["same"] is False]
        if not diff:
            continue
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values()))
        c["flip"] += 1
        c[f"flip {lab}"] += 1
        exp = qs[i].get("expected_gate")
        print(f"{i} [{o['set']}] gate={fact['trace'].get('gate')} route={route} keys={keys} differs={diff} "
              f"expected_gate={exp} judges={lab} final={o['reply'].get('status')}")
    print(dict(c))


def cited_subs(quote: str, key: str) -> set[str]:
    """The sub-index cell of a quoted OD row '| key | name | 01h | ...' (third cell), lower case."""
    cells = [x.strip() for x in quote.strip().strip("|").split("|")]
    return {cells[2].lower()} if len(cells) > 2 and cells[0] == key else set()


def variant_cited():
    from whatif_subindex import differs_restricted
    print("variant: compare only the sub-indexes the claim quotes print")
    for i in ("dp-024", "dp-025"):
        fact = outs[i]["fact"]
        for k in ("1602h", "1A03h"):
            subs = set().union(*[cited_subs(cl["quote"], k) for cl in fact["claims"]])
            if subs:
                print(" ", i, k, "cited subs", sorted(subs), "-> differs", differs_restricted(k, subs))


if __name__ == "__main__":
    variant_cited()
