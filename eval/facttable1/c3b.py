"""Fact-Table-1 C3b (docs/briefs/2026-11-24/fable-facttable1-decision.md section 4): FT-2 on synthetic sentences of
eval/table/dev_table.jsonl, CPU, no model.

  DEXRAG_MVP=3 python3 eval/facttable1/c3b.py > eval/facttable1/c3b.out

Per PASS question, the quote is gold[0] and two sentences are made: "<column> 為 <answer_value>" and
"<column> 為 <distractor_value>" ("<column> is <value>" for an English question; the column as the header prints it).
(i) of the questions whose distractor is a number in another column (and that have an answer column), FT-2 drops the distractor sentence >= 10 / 14;
(ii) FT-2 drops no answer sentence of the 37."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
os.environ.setdefault("DEXRAG_MVP", "3")
import ft2  # noqa: E402


def sentence(q: dict, value: str) -> str:
    return f"{q['column']} is {value}." if q["lang"] == "en" else f"{q['column']} 為 {value}。"


def main() -> None:
    qs = [json.loads(x) for x in (ROOT / "eval/table/dev_table.jsonl").read_text("utf-8").splitlines() if x.strip()]
    pas = [q for q in qs if q["expected_gate"] == "PASS"]
    rows = []
    for q in pas:
        g = q["gold"][0]
        cite = (g["doc_id"], g["page"], g["page"])
        numeric = bool(q["column"] and ft2._values(q["distractor_value"])) and q.get("distractor_column") != q["column"]
        found = ft2._row_of(g["doc_id"], g["page"], g["page"], ft2.mvp_index.ws(ft2.retrieve.opened(g["quote"])))
        rows.append({"id": q["id"], "category": q["category"], "cite": list(cite), "quote": g["quote"], "numeric_other_column": numeric, "table_row_found": bool(found),
                     "answer": ft2.column_check(sentence(q, q["answer_value"]), g["quote"], cite),
                     "distractor": ft2.column_check(sentence(q, q["distractor_value"]), g["quote"], cite),
                     "column": q["column"], "answer_value": q["answer_value"], "distractor_value": q["distractor_value"],
                     "distractor_column": q.get("distractor_column")})
    target = [r for r in rows if r["numeric_other_column"]]
    caught = [r for r in target if r["distractor"]]
    wrong = [r for r in rows if r["answer"]]
    print(f"C3b PASS questions {len(pas)}; distractor a number in another column: {len(target)}")
    print(f"(i) distractor sentence dropped {len(caught)}/{len(target)} (rule >= 10/14)")
    for r in target:
        if not r["distractor"]:
            row = ft2._row_of(*r["cite"], ft2.mvp_index.ws(ft2.retrieve.opened(r["quote"])))
            in_row = any(ft2._in(v, [ft2._values(c) for c in cells]) for _, cells in row for v in ft2._values(r["distractor_value"]))
            why = ("quote is not a table row with a header" if not r["table_row_found"] else
                   "distractor value not in the quoted row" if not in_row else "kept by both FT-2 rules")
            print(f"   not dropped {r['id']} [{r['category']}] {r['column']}={r['distractor_value']} "
                  f"(distractor column {r['distractor_column']}): {why}")
    print(f"(ii) answer sentence dropped {len(wrong)}/{len(rows)} (rule 0)")
    for r in wrong:
        print(f"   dropped {r['id']} [{r['category']}] {r['column']}={r['answer_value']}: {r['answer']}")
    print(f"distractor sentences dropped outside the 14: {[r['id'] for r in rows if r['distractor'] and not r['numeric_other_column']]}")
    (ROOT / "eval/facttable1/c3b.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", "utf-8")
    ok = len(caught) >= 10 and not wrong
    print("C3b", "PASS" if ok else "NOT MET")


if __name__ == "__main__":
    main()
