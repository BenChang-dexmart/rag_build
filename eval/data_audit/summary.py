"""Data-Audit-1: per-manual summary table of docs/data-audit-2026-11-24.md (markdown on stdout). Read-only.
Inputs are the JSON outputs of tables.py, clean.py and align.py (both runs); the hand-triaged instance lists below are
the audit's PDF-checked conclusions, kept explicit so the table can be regenerated.
  DEXRAG_MVP=3 python3 eval/data_audit/summary.py TABLES.json CLEAN.json ALIGN_ALL.json ALIGN_SS.json
"""
import json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import lookup_v3  # noqa: E402

# B, hand-triaged against the PDF (see the defect ids in the audit doc)
B_TWO_ROW_HEADER = ["bvp-com-en", "bvp-com-zh", "dev-com-en", "dev-com-zh", "lc1-com", "ev-com-en", "ev-um"]  # DA-04
B_DUP_DATA_COLS = {"canopen-en": 4, "dev-um-zh": 1, "lc1-com": 1}                                              # DA-07, tables
B_DETACHED_TRUE = ["bvp-com-en", "bvp-com-zh", "ev-com-en", "ev-com-en"]                                      # DA-06
B_OTHER = ["bvp-com-zh", "ev-ss-en"]                                                                           # DA-17, DA-08
# (ev-um p50 duplicate 06-02 row, found visually, is a DA-05 fragment and is counted by the fragment rule below)
D_LABEL = {"canopen-en": 3, "canopen-zh": 3, "cia402": 1, "dev-ss": 1, "bvp-ss-en": 1, "oms2-ss": 1, "m1-ss": 1, "omx-mit": 1}  # DA-03/11/14
E_NEW = {"dev-com-en": 3, "lc1-com": 1, "canopen-en": 1, "bvp-com-zh": 1, "dev-um-en": 1, "dev-um-zh": 1}      # 5.2/DA-13/DA-21
F_SPLIT = re.compile(r"\d{1,3} \d{1,3}|[A-Z] /[A-Z/]+|0 61 Ch")                                                # DA-01 kinds
DUP_HEADING = re.compile(r"^#+ (\d+(?:\.\d+)*) (?:\1 |\d+(?:\.\d+)*\.? )")                                     # DA-15
# 最高 is derived from the defect ids behind each column: 🔴 = DA-01/DA-02 docs; 🟡 = any B, C or D instance (DA-03..09, 11, 14
# are all 🟡 except DA-16/17), a 🟡 E item (DA-12, 13, 21) or a [判讀] label (DA-10); otherwise ⚪.
RED = {"m1-um-en", "dev-com-en"}
E_YELLOW = {"lc1-com", "bvp-com-zh", "dev-um-en", "dev-um-zh"}
# doc -> tables eyeballed against the rendered page (audit doc section 1, visual check 2026-11-24)
VISUAL = {"ev-um": 9, "bvp-ss-en": 15, "bvp-ss-zh": 10, "dev-ss": 13, "ev-ss-zh": 12, "lc1-ss": 9, "rms1-cal": 4,
          "afs-ss-en": 1, "oms2-ss": 1}


def main(tables_json, clean_json, align_all, align_ss):
    T = json.loads(Path(tables_json).read_text("utf-8"))
    C = json.loads(Path(clean_json).read_text("utf-8"))
    A1 = json.loads(Path(align_all).read_text("utf-8"))
    A2 = json.loads(Path(align_ss).read_text("utf-8"))
    docs = json.loads((ROOT / "corpus_v3" / "docs.json").read_text("utf-8"))["docs"]
    recs = lookup_v3.build()
    B, Cc, F, E = Counter(), Counter(), Counter(), Counter()
    for d in B_TWO_ROW_HEADER + B_DETACHED_TRUE + B_OTHER:
        B[d] += 1
    B.update(B_DUP_DATA_COLS)
    tab = [r for r in recs if r["kind"] == "table"]
    for a, b in zip(tab, tab[1:]):  # DA-05 page-split fragments
        if (a["doc_id"] == b["doc_id"] and b["page"] == a["page"] + 1 and a["key"] == b["key"] and not b["cont"]
                and sum(not x.strip() for x in b["row"]) > sum(not x.strip() for x in a["row"])):
            B[b["doc_id"]] += 1
    for t in T["tables"]:
        if "NOTE_AFTER" in {f[0] for f in t["find"]}:
            Cc[t["doc"]] += 1
    for r in tab:
        h = [x for x in r["header"] if x]
        if len(set(h)) < len(h) or any(not x for x in r["header"]):
            Cc[r["doc_id"]] += 1
    for d, fs in C.items():
        for f in fs:
            F[d] += f["t"] in ("RAW_LAYOUT", "REF_ERROR", "BAD_CHAR", "XREF") or (f["t"] == "SPLIT_NUM" and bool(F_SPLIT.fullmatch(f["text"])))
    src_text = {}
    for d in docs:
        src = src_text[d] = (ROOT / "corpus_v3" / "src" / f"{d}.md").read_text("utf-8")
        F[d] += sum(1 for ln in src.splitlines() if DUP_HEADING.match(ln))
        E[d] = len(re.findall(r"\[(?:手冊疑似錯誤|手冊不一致|中英版不一致)", src)) + E_NEW.get(d, 0)
    lk = Counter(r["doc_id"] for r in recs)
    print("| 手冊 | 頁 | md 表格 | lookup 列 | 已比對表格（自動／目視） | A | B | C | D | E（註記＋新） | F | 最高 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    tot = Counter()
    for d in sorted(docs):
        auto = max(A1.get(d, {}).get("counts", {}).get("pdf_tables_compared", 0), A2.get(d, {}).get("counts", {}).get("pdf_tables_compared", 0))
        vals = dict(p=docs[d]["pages"], t=T["per_doc"][d]["tables"], l=lk[d], B=B[d], C=Cc[d], D=D_LABEL.get(d, 0), E=E[d], F=F[d])
        tot.update(vals)
        yellow = vals["B"] or vals["C"] or vals["D"] or d in E_YELLOW or "[判讀]" in src_text[d]
        sev = "🔴" if d in RED else "🟡" if yellow else "⚪"
        print(f"| {d} | {vals['p']} | {vals['t']} | {vals['l']} | {auto}／{VISUAL.get(d, 0)} | 0 | {vals['B']} | {vals['C']} | {vals['D']} | {vals['E']} | {vals['F']} | {sev} |")
    print(f"| 合計 | {tot['p']} | {tot['t']} | {tot['l']} | | 0 | {tot['B']} | {tot['C']} | {tot['D']} | {tot['E']} | {tot['F']} | |")


if __name__ == "__main__":
    main(*sys.argv[1:5])
