"""Data-Audit-1 step 1 (docs/data-audit-2026-11-24.md): staleness and page completeness, read-only.

For every doc in corpus_v3/docs.json: PDF present + sha256, pdfinfo pages vs docs.json pages vs last `<!-- page N -->`
in corpus_v3/src, empty md pages, built corpus_v3/<doc>.md vs src (sha of build input is not stored, so we compare the
chunk source_sha256 in index_mvp3/chunks.jsonl to the built file), lookup_v3.jsonl vs an in-memory lookup_v3.build().
Writes nothing in the repository; prints JSON to stdout.
  python3 eval/data_audit/stale.py > OUT.json
"""
import hashlib, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEXRAG_MVP", "3")
C3 = ROOT / "corpus_v3"
docs = json.loads((C3 / "docs.json").read_text("utf-8"))["docs"]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
out = {"docs": {}, "folder_pdfs_not_in_docs": [], "lookup": {}, "chunks": {}}

folder = C3 / ".." / "驅動器手冊2" / "驅動器手冊"
used = {(C3 / d["source_pdf"]).resolve() for d in docs.values()}
out["folder_pdfs_not_in_docs"] = sorted(p.name for p in folder.glob("*.pdf") if p.resolve() not in used)

chunks = [json.loads(x) for x in (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]
for doc, d in sorted(docs.items()):
    pdf = (C3 / d["source_pdf"]).resolve()
    r = {"pdf_exists": pdf.exists()}
    if pdf.exists():
        r["sha_ok"] = sha(pdf) == d["pdf_sha256"]
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
        r["pdf_pages"] = int(re.search(r"Pages:\s+(\d+)", info)[1])
    src = (C3 / "src" / f"{doc}.md").read_text("utf-8")
    parts = re.split(r"<!-- page (\d+) -->", src)
    pages = {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}
    r["docs_pages"], r["md_last_page"] = d["pages"], max(pages)
    r["md_missing_pages"] = [p for p in range(1, d["pages"] + 1) if p not in pages]
    strip = lambda t: re.sub(r"<!--.*?-->|\s", "", t, flags=re.S)
    r["md_empty_pages"] = [p for p, t in pages.items() if len(strip(t)) < 15]
    built = C3 / f"{doc}.md"
    bsha = sha(built) if built.exists() else None
    cs = {c["source_sha256"] for c in chunks if c["doc_id"] == doc}
    r["chunks"] = sum(c["doc_id"] == doc for c in chunks)
    r["chunk_sha_matches_built"] = cs == {bsha}
    r["gates"] = sorted(p.name for p in (C3 / "gates" / doc).glob("*.json")) if (C3 / "gates" / doc).exists() else []
    out["docs"][doc] = r

import lookup_v3
fresh = lookup_v3.build()
disk = [json.loads(x) for x in lookup_v3.OUT.read_text("utf-8").splitlines()]
strip_id = lambda r: json.dumps({k: v for k, v in r.items() if k != "id"}, ensure_ascii=False, sort_keys=True)
fs, ds = [strip_id(r) for r in fresh], [strip_id(r) for r in disk]
out["lookup"] = {"disk": len(disk), "fresh": len(fresh), "identical": fs == ds,
                 "only_disk": len(set(ds) - set(fs)), "only_fresh": len(set(fs) - set(ds))}
# rebuilding src->built would rewrite files: instead compare built body text to src body (page markers removed)
diff = []
for doc in docs:
    s = re.sub(r"<!--.*?-->", "", (C3 / "src" / f"{doc}.md").read_text("utf-8"), flags=re.S)
    b = (C3 / f"{doc}.md").read_text("utf-8")
    norm = lambda t: re.sub(r"[#\s]", "", t)
    if norm(s) != norm(b):
        diff.append(doc)
out["built_differs_from_src"] = diff
print(json.dumps(out, ensure_ascii=False, indent=1))
