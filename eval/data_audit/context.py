"""Data-Audit-1 step 7 (coordinator 2026-11-24): what the answer model actually sees, on CPU.

Same passage assembly as demo/server.py DemoEngine.retrieve_chunks (rule route -> search_route -> scope.in_scope cut to 10
-> own_manual_first -> mvp4.widen -> mvp4.exact with the scope keep -> mvp4.passage -> mvp4.messages), with ONE
substitution: the ranking is the BM25 lane alone (retrieve.BM25 with the server's analyzer), not the GPU T48 fusion +
reranker. So WHICH passages appear is a proxy; HOW each passage is rendered (header line, 適用 label, Lookup row lines,
欄名=值 pairs) is the live code path. Read-only, dev questions only (no sealed set).

Per Lookup-row block: manual title, section, page, 適用 label, header row, 欄名=值 pairs; flags empty/duplicate column
names, a sub-header row used as data, a header-less label, notes/units of the source table missing. Per question: whether
the answer value (dev_table answer_value / mvp3_dev answer_key / dev_proto expected) appears in any passage.
  DEXRAG_MVP=3 python3 eval/data_audit/context.py [--dump DIR] > OUT.json
"""
import json, os, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "demo"))
os.chdir(ROOT)
for k, v in {"DEXRAG_MVP": "3", "DEXRAG_ROUTE": "rule"}.items():
    os.environ.setdefault(k, v)
import retrieve, mvp4, scope  # noqa: E402

SHARED = ("canopen",)  # demo/server.py SHARED_MANUALS (checked below)
try:
    import server as _srv  # noqa: E402
    SEARCH_ROUTE, OWN_FIRST = _srv.search_route, _srv.own_manual_first
except Exception:  # torch etc. missing: same two pure functions, copied
    def SEARCH_ROUTE(route):
        if not any(f not in scope.PROTOCOL_FAMILIES for f in route):
            return list(route)
        return list(route) + [f for f in SHARED if f not in route]

    def OWN_FIRST(hits, route):
        out, i = [], 0
        while i < len(hits):
            j = i
            while j < len(hits) and hits[j][0] == hits[i][0]:
                j += 1
            out += sorted(hits[i:j], key=lambda h: h[1].get("product_id") not in route)
            i = j
        return out

CHUNKS = retrieve.load_chunks()
BY_ID = {c["chunk_id"]: c for c in CHUNKS}
RULE = retrieve.Analyzer(retrieve.DEFAULT)
BM = retrieve.BM25(CHUNKS, analyzer=retrieve.Analyzer(retrieve.DEFAULT))
FORCED = [None]
_orig = BM.analyzer.route
BM.analyzer.route = lambda text: list(FORCED[0]) if FORCED[0] is not None else _orig(text)


def assemble(q):
    route = RULE.route(q)
    if not route:
        return route, []
    FORCED[0] = SEARCH_ROUTE(route)
    try:
        names = scope.named(q, route)
        product = any(f not in scope.PROTOCOL_FAMILIES for f in route)
        hits = BM.search(q, 10) if not product else [h for h in BM.search(q, 200) if scope.in_scope(h[1], names)][:10]
        hits = OWN_FIRST(hits, route)
        ids = mvp4.widen([c["chunk_id"] for _, c in hits], BY_ID)
        keep = (lambda x: scope.in_scope(mvp4.passage(x, BY_ID), names)) if product else None
        ids = mvp4.exact(q, route, ids, BY_ID, keep) + ids
        return route, [mvp4.passage(c, BY_ID) for c in ids]
    finally:
        FORCED[0] = None


def norm(t):
    return re.sub(r"\s|<br>|\*", "", t or "").casefold()


def answer_of(x):
    for k in ("answer_value", "expected", "answer_key"):
        if x.get(k):
            v = str(x[k]).strip().rstrip("。.")
            return v if len(norm(v)) <= 30 else None  # long free-text keys are not a single cell
    return None


SEPL = re.compile(r"^\|[\s:\-|]+\|\s*$")


def headless(text):
    """A table block in the chunk whose first row is not followed by a separator row: rows without column names."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith("|") and (i == 0 or not lines[i - 1].startswith("|")) and not SEPL.match(ln):
            if not (i + 1 < len(lines) and SEPL.match(lines[i + 1])):
                return True
    return False


def corpus_headless():
    """Over all chunks: how many hold a table fragment without its header row."""
    n = [c["chunk_id"] for c in CHUNKS if headless(c["text"])]
    return {"chunks": len(CHUNKS), "headless": len(n), "by_doc": Counter(x.split(":")[0] for x in n), "examples": n[:8]}


def population():
    """Every Lookup row and every chunk rendered by mvp4.block, as the model would see it (ranking-independent)."""
    c = Counter()
    labels = Counter()
    for cid in mvp4.lookup_recs():
        p = mvp4.passage(cid, BY_ID)
        b = mvp4.block(1, p)
        r = mvp4.lookup_recs()[cid]
        lab = b.split("\n")[1]
        labels[lab.split("｜")[0][:40]] += 1
        c["lookup"] += 1
        c["lookup_label_empty"] += lab.strip() in ("[適用：]", "")
        c["lookup_label_all_series"] += "全部系列" in lab
        c["lookup_label_unknown"] += "待確認" in lab
        c["lookup_no_section"] += not p.get("section_title")
        c["lookup_empty_colname"] += any(not h.strip() for h in r["header"])
        c["lookup_dup_colname"] += len(set(h for h in r["header"] if h.strip())) < len([h for h in r["header"] if h.strip()])
        c["lookup_pairs_suppressed"] += cid in mvp4.no_pairs()
        c["lookup_br_in_pairs"] += cid not in mvp4.no_pairs() and "<br>" in b.split("\n")[-1]
        c["lookup_section_dup_number"] += bool(re.match(r"^(\d+(?:\.\d+)*) (?:\1 |\d+(?:\.\d+)*\.? )", p.get("section_title") or ""))
    for ch in CHUNKS:
        b = mvp4.block(1, ch)
        head = b.split("\n")[0]
        c["chunk"] += 1
        c["chunk_label_empty"] += "｜適用：" not in head
        c["chunk_label_all_series"] += "全部系列" in head
        c["chunk_label_unknown"] += "待確認" in head
        c["chunk_no_section"] += not ch.get("section_title")
        c["chunk_section_dup_number"] += bool(re.match(r"^(\d+(?:\.\d+)*) (?:\1 |\d+(?:\.\d+)*\.? )", ch.get("section_title") or ""))
        c["chunk_table_no_header"] += headless(ch["text"])
    return {"counts": c, "lookup_labels": labels.most_common(20)}


def main():
    dump = Path(sys.argv[sys.argv.index("--dump") + 1]) if "--dump" in sys.argv else None
    picks = []
    for f, n in (("eval/mvp3_dev.jsonl", 10), ("eval/proto/dev_proto.jsonl", 10), ("eval/table/dev_table.jsonl", 12)):
        qs = [json.loads(x) for x in Path(f).read_text("utf-8").splitlines()]
        qs = [x for x in qs if (x.get("expected_gate") or "PASS") == "PASS"]
        step = max(1, len(qs) // n)
        picks += qs[::step][:n]
    tot, per = Counter(), []
    for x in picks:
        route, ps = assemble(x["question"])
        msgs = mvp4.messages(x["question"], ps) if ps else []
        text = msgs[1]["content"] if msgs else ""
        blocks = [mvp4.block(i, c) for i, c in enumerate(ps, 1)]
        ans = answer_of(x)
        gold = x.get("gold") or x.get("evidence") or []
        gp = {(g["doc_id"], g["page"]) for g in gold}
        have = {(c["doc_id"], p) for c in ps for p in range(c["pages"][0], c["pages"][-1] + 1)}
        gq = [norm(g.get("quote") or g.get("text") or "") for g in gold]
        rec = {"id": x["id"], "route": route, "passages": len(ps), "lookup_rows": 0, "answer": ans,
               "answer_present": (norm(ans) in norm(text)) if ans else None,
               "gold_page_present": bool(gp & have) if gp else None,
               "gold_quote_present": any(q and q in norm(text) for q in gq) if gq else None, "flags": []}
        if dump:
            dump.mkdir(parents=True, exist_ok=True)
            (dump / f"{x['id']}.txt").write_text(x["question"] + "\n\n" + "\n\n".join(blocks), "utf-8")
        seen = Counter()
        for c, b in zip(ps, blocks):
            seen[norm(c["text"])] += 1
            if not str(c.get("chunk_id")).startswith("L"):
                tot["chunk_blocks"] += 1
                if headless(c["text"]):
                    rec["flags"].append(("CHUNK_TABLE_NO_HEADER", c["chunk_id"])); tot["chunk_table_no_header"] += 1
                if "｜適用：" not in b.split("\n")[0]:
                    rec["flags"].append(("CHUNK_NO_LABEL", c["chunk_id"])); tot["chunk_no_label"] += 1
                if not c.get("section_title"):
                    tot["chunk_no_section"] += 1
                continue
            rec["lookup_rows"] += 1; tot["lookup_blocks"] += 1
            r = mvp4.lookup_recs()[c["chunk_id"]]
            lab = b.split("\n")[1]
            if "全部系列" in lab:
                rec["flags"].append(("LABEL_ALL_SERIES", c["chunk_id"])); tot["label_all_series"] += 1
            if "待確認" in lab:
                tot["label_unknown_series"] += 1
            if not c.get("section_title"):
                rec["flags"].append(("ROW_NO_SECTION", c["chunk_id"])); tot["row_no_section"] += 1
            h = r["header"]
            if any(not x.strip() for x in h):
                rec["flags"].append(("ROW_EMPTY_COLNAME", c["chunk_id"])); tot["row_empty_colname"] += 1
            if len(set(h)) < len(h):
                rec["flags"].append(("ROW_DUP_COLNAME", c["chunk_id"])); tot["row_dup_colname"] += 1
            if r["id"] in mvp4.no_pairs():
                tot["row_pairs_suppressed"] += 1
            cells = [v for v in r["row"][1:] if v.strip()]
            if cells and all(re.fullmatch(r"(?i)bit\s*\d+|upper|lower|上位|下位|-", v.strip()) for v in cells):
                rec["flags"].append(("ROW_IS_SUBHEADER", c["chunk_id"])); tot["row_is_subheader"] += 1
            if r["cont"]:
                tot["row_cont"] += 1
            if len(r["row"]) != len(h):
                rec["flags"].append(("ROW_NCOLS", c["chunk_id"])); tot["row_ncols"] += 1
            if re.search(r"\b\d \d{2}\b|[A-Z] /[A-Z]", " ".join(r["row"])):
                rec["flags"].append(("ROW_SPLIT_TOKEN", c["chunk_id"])); tot["row_split_token"] += 1
        dups = sum(v - 1 for v in seen.values() if v > 1)
        if dups:
            rec["flags"].append(("DUP_PASSAGES", dups)); tot["dup_passages"] += dups
        tot["questions"] += 1
        tot["answer_checked"] += ans is not None
        tot["answer_present"] += bool(rec["answer_present"])
        tot["gold_checked"] += rec["gold_page_present"] is not None
        tot["gold_page_present"] += bool(rec["gold_page_present"])
        tot["gold_quote_present"] += bool(rec["gold_quote_present"])
        tot["passages"] += len(ps)
        tot["no_route"] += not route
        per.append(rec)
    print(json.dumps({"totals": tot, "corpus_headless": corpus_headless(), "population": population(), "questions": per}, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
