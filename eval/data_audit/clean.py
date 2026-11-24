r"""Data-Audit-1 step 4: text-cleaning findings in corpus_v3/src/*.md. Read-only; needs pdftotext (poppler).

  RAW_LAYOUT   a line outside tables/fig blocks with 2+ runs of 4+ spaces: pdftotext -layout text pasted unconverted
  SPLIT_NUM    a table cell that is digits split by one space (4 188, 63 00) or a letter run split inside a word (S /D, O VP)
  BAD_CHAR     U+FFFD, (cid:n), private-use characters, stray modifier letters (ˊ) on their own line
  REF_ERROR    Word cross-reference errors (錯誤! 找不到參照來源 / Error! Reference source not found)
  CJK_EXTRA    CJK characters in the md page (outside notes and fig blocks) that the PDF page (±1) never prints
  XREF         "see/參考/請參閱 … <n.n>" section numbers that no heading of the doc carries
  FIG_EMPTY    a fig block holding only its caption while the figure box in figures.json holds 3+ number words
  FIG_RASTER   a raster figure whose block holds numbers but has no read2 file (C11 should already catch it)
  python3 eval/data_audit/clean.py > OUT.json
"""
import json, re, subprocess, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
C3 = ROOT / "corpus_v3"
DOCS = json.loads((C3 / "docs.json").read_text("utf-8"))["docs"]
NOTE = re.compile(r"\[(?:原印|中英版|手冊|待確認|依|截圖|註|新版|舊版|英文版|中文版)[^\]]*\]")
CJK = re.compile(r"[一-鿿]")
FIG_OPEN = re.compile(r"<!-- fig doc_id=\S+ page=(\d+) id=(\S+) kind=(\S+) -->")


def pdf_pages(doc):
    pdf = C3 / DOCS[doc]["source_pdf"]
    t = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    return {n: unicodedata.normalize("NFKC", p) for n, p in enumerate(t.split("\f"), 1)}


def audit(doc):
    src = (C3 / "src" / f"{doc}.md").read_text("utf-8")
    pdf = pdf_pages(doc)
    figs = json.loads((C3 / "gates" / doc / "figures.json").read_text("utf-8"))["pages"]
    heads = {m[1] for m in re.finditer(r"^#+\s*(\d+(?:\.\d+)*)", src, re.M)}
    out, page, fig, figtext, figid = [], 0, False, [], None
    md_cjk = defaultdict(Counter)
    for n, ln in enumerate(src.split("\n"), 1):
        if m := re.match(r"<!-- page (\d+) -->", ln):
            page = int(m[1]); continue
        if f := FIG_OPEN.match(ln.strip()):
            fig, figtext, figid = True, [], (int(f[1]), f[2], f[3]); continue
        if ln.strip() == "<!-- /fig -->":
            fig = False
            words = next((x["words"] for x in (figs.get(str(figid[0])) or {}).get("figures", []) if x["id"] == figid[1]), [])
            nums = [w[0] for w in words if re.search(r"\d", w[0])]
            body = [t for t in figtext if not t.startswith("[圖]")]
            if len(nums) >= 3 and not body:
                out.append({"t": "FIG_EMPTY", "page": figid[0], "line": n, "text": f"{figid[1]} kind={figid[2]} words={' '.join(nums[:12])}"})
            continue
        if fig:
            figtext.append(ln.strip()); continue
        if "錯誤!" in ln or "Error! Reference" in ln:
            out.append({"t": "REF_ERROR", "page": page, "line": n, "text": ln.strip()[:120]})
        if re.search(r"�|\(cid:\d+\)|[-]", ln) or re.fullmatch(r"\s*[ˊˋ˙ˇ`´]\s*", ln):
            out.append({"t": "BAD_CHAR", "page": page, "line": n, "text": ln.strip()[:120]})
        if not ln.startswith("|") and len(re.findall(r"\S {4,}\S", ln)) >= 2:
            out.append({"t": "RAW_LAYOUT", "page": page, "line": n, "text": ln.strip()[:140]})
        if ln.startswith("|"):
            for c in ln.split("|")[1:-1]:
                c = c.strip()
                if re.fullmatch(r"\d{1,3} \d{1,3}", c) or re.fullmatch(r"[A-Z] /[A-Z](?:/[A-Z])*|[A-Z] [A-Z]{2,}[a-z]*|[A-Z] [a-z]{3,}.*", c):
                    out.append({"t": "SPLIT_NUM", "page": page, "line": n, "text": c[:60]})
        for m in re.finditer(r"(?:see|refer to|參考|請參閱|參閱|請見|見)\s*(?:section|chapter|章節|第)?\s*[“\"「]?(\d+(?:\.\d+)+)", ln, re.I):
            if m[1] not in heads:
                out.append({"t": "XREF", "page": page, "line": n, "text": m[0][:80]})
        body = NOTE.sub("", re.sub(r"<!--.*?-->", "", ln))
        md_cjk[page].update(CJK.findall(body))
    for p, cnt in md_cjk.items():
        near = "".join(pdf.get(q, "") for q in (p - 1, p, p + 1))
        miss = sorted(ch for ch in cnt if ch not in near)
        if miss:
            out.append({"t": "CJK_EXTRA", "page": p, "line": 0, "text": "".join(miss)[:80]})
    return out


if __name__ == "__main__":
    res = {d: audit(d) for d in sorted(DOCS)}
    print(json.dumps(res, ensure_ascii=False, indent=0))
