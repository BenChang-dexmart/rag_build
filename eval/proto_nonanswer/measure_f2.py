"""F2 on every dev question with the patched series_check.verdict (worktree on sys.path): differs off vs on.
Run from rag/: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/proto_nonanswer/measure_f2.py <worktree>"""
import os, sys
from pathlib import Path
sys.path[:0] = [sys.argv[1], str(Path(__file__).resolve().parents[1] / "diag_pre1")]
import series_check
from extract import qs, judges
n = 0
for i, q in sorted(qs.items()):
    os.environ["RAG_F2_NAMED_SUBINDEX"] = ""
    a = series_check.verdict(q["question"])
    os.environ["RAG_F2_NAMED_SUBINDEX"] = "1"
    b = series_check.verdict(q["question"])
    if a and a["differs"] and series_check.named_subs(q["question"]):
        n += 1
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values()))
        print(i, "differs", a["differs"], "->", b["differs"], "FLIP" if bool(a["differs"]) != bool(b["differs"]) else "same", "| judges", lab)
print("questions with differs and a named sub-index:", n)
