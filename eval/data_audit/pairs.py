"""Data-Audit-1 step 5: zh/en pairs of the same manual, same lookup key: register addresses and default value compared.
In-memory lookup_v3.build(); read-only. Differences are candidates; each one is checked against both PDFs by hand.
  python3 eval/data_audit/pairs.py > OUT.json
"""
import json, os, re, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEXRAG_MVP", "3")
import lookup_v3  # noqa: E402

PAIRS = [("bvp-com-zh", "bvp-com-en"), ("dev-com-zh", "dev-com-en"), ("dev-um-zh", "dev-um-en"),
         ("m1-um-zh", "m1-um-en"), ("canopen-zh", "canopen-en"),
         # same language, between manuals (user manual vs communication manual of one product)
         ("dev-um-zh", "dev-com-zh"), ("dev-um-en", "dev-com-en")]
NOTE = re.compile(r"\[[^\]]*\]")
HEXT = re.compile(r"(?<![0-9A-Za-z])([0-9A-F]{4})h(?![0-9A-Za-z])")
DEF = re.compile(r"default|預設|初始|出廠", re.I)
DESC = re.compile(r"description|描述|說明|內容|function|功能", re.I)


def norm(r):
    h, row = r["header"], [NOTE.sub("", c) for c in r["row"]]
    addr = sorted({m for j, c in enumerate(row) if j < len(h) and not DESC.search(h[j]) for m in HEXT.findall(c)})
    dflt = next((re.sub(r"\s|<br>", "", row[j]) for j, x in enumerate(h) if DEF.search(x) and j < len(row)), None)
    return addr, dflt


def main():
    recs = [r for r in lookup_v3.build() if r["kind"] == "table" and not r["cont"]]
    by = defaultdict(lambda: defaultdict(list))
    for r in recs:
        by[r["doc_id"]][r["key"][0]].append(r)
    out = []
    for zh, en in PAIRS:
        for k in sorted(set(by[zh]) & set(by[en])):
            a, b = [norm(r) for r in by[zh][k]], [norm(r) for r in by[en][k]]
            # only keys with one row per side are compared (multi-row keys are tables with several meanings)
            if len(a) != 1 or len(b) != 1:
                continue
            (za, zd), (ea, ed) = a[0], b[0]
            diff = []
            if za and ea and za != ea:
                diff.append(f"addr zh={za} en={ea}")
            if zd is not None and ed is not None and zd != ed and zd.strip("-") and ed.strip("-"):
                diff.append(f"default zh={zd} en={ed}")
            if diff:
                out.append({"pair": f"{zh}/{en}", "key": k, "zh_page": by[zh][k][0]["page"], "en_page": by[en][k][0]["page"],
                            "diff": diff, "zh": " | ".join(by[zh][k][0]["row"])[:200], "en": " | ".join(by[en][k][0]["row"])[:200]})
    # spec_v3: one (product, model, field, conditions) printed with different ranges in different manuals
    spec = [json.loads(x) for x in (ROOT / "index" / "spec_v3.jsonl").read_text("utf-8").splitlines()]
    grp = defaultdict(list)
    for r in spec:
        if r["kind"] == "spec" and r.get("min") is not None:
            grp[(r["product"].casefold(), r["model"], r["field"])].append(r)
    spec_diff = []
    for k, rs in sorted(grp.items()):
        docs = {r["doc_id"] for r in rs}
        vals = {(r["min"], r["max"], r.get("unit")) for r in rs}
        if len(docs) > 1 and len(vals) > 1:
            spec_diff.append({"key": list(k), "values": sorted({f"{r['doc_id']} p{r['page']}: {r['value']} ({r.get('conditions','')})" for r in rs})})
    print(json.dumps({"rows": out, "spec": spec_diff}, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
