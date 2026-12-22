"""The questions of the A2 small test (fable-redesign.md section 3 item 4), as ids: python -m eval.a2.sample -> sample.json.

groups: target, target_if_default (counted only when the quoted row prints 預設), clarify (every clarify question of the
development set and G5), watch (accuracy-ledger.md section 6), plain (200 drawn with a fixed seed from the questions that
passed with a direct answer and whose request DEXRAG_CASES changes), whole_table (every stored question that
mvp4.whole_table holds for; added after the draw, so plain is the draw it was). The labels are those of the ledger (LEDGER)."""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = Path("/data/tmp/dx/sys1/tmp-ledger")
SEED = 20261222
GROUPS = {"target": ["G5f-118", "G5f-134", "G5f-370", "dn-009", "dt-018", "pd-15", "pd-18"],
          "target_if_default": ["G5f-171", "G5f-339"],
          "watch": ["G5f-062", "G5f-122", "G5f-317", "dd-012", "dp-064", "rq-011", "mvp3-084"]}
WHOLE_TABLE = ["ls-001", "ls-004", "ls-008", "ls-010", "ls-012", "ls-016", "ls-019"]


def changed_by_the_switch(trace):
    """The question names its product or protocol and the model reads evidence for it: demo/server.py by_case."""
    return bool(trace.get("route") and trace.get("llm_raw") and trace["gate"] is None and trace["searched"] is None and "s1" not in trace)


def main():
    sys.path.insert(0, str(LEDGER))
    import lib  # the ledger's readers: G, Q (development), G5, Q5, F5 (labels), dev_status
    clarify = [i for i, q in lib.Q.items() if q.get("expected_gate") == "CLARIFY"] + [i for i, q in lib.Q5.items() if q["cat"] == "clarify"]
    taken = {i for ids in GROUPS.values() for i in ids} | set(clarify)
    passed = [i for i in lib.G if lib.dev_status(i)[:2] == ("pass", "")] + list(lib.F5["pass"])
    pool = []
    for i in passed:
        row = lib.G5[i] if i in lib.G5 else lib.G[i]
        trace = row["fact"].get("trace") or {}
        if i not in taken and "handoff" not in row["reply"] and row["reply"]["status"] == "answer" and row["fact"].get("claims") and changed_by_the_switch(trace):
            pool.append(i)
    plain = sorted(random.Random(SEED).sample(sorted(pool), 200))
    out = GROUPS | {"clarify": clarify, "plain": plain, "whole_table": WHOLE_TABLE}
    (HERE / "sample.json").write_text(json.dumps(out, indent=1) + "\n", "utf-8")
    repeated = set(json.loads((LEDGER / "a2est.json").read_text())["ids"])
    print("pool", len(pool), {k: len(v) for k, v in out.items()}, "different ids", len({i for v in out.values() for i in v}),
          "plain in G5", sum(i in lib.G5 for i in plain), "plain with another printed row of the same item", len(repeated & set(plain)))


if __name__ == "__main__":
    main()
