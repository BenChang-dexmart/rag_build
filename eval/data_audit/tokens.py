r"""Data-Audit-1 step 2: per-page value tokens, PDF vs cleaned md, both directions. Read-only.

Needs pdfplumber (not in the project venv; the audit used a scratch venv: python3 -m venv pv && pv/bin/pip install pdfplumber).
PDF side: pdfplumber words whose centre lies inside the layout.json crop band (running header/footer removed); words inside
a figures.json box are counted separately (figure text). md side: corpus_v3/src/<doc>.md page body and fig blocks, with
cleaner notes ([原印 …], [中英版…], [手冊…], [待確認…], [依…]) removed. Tokens: digit runs (\d+(\.\d+)?) after NFKC, and
hex addresses ([0-9A-F]{3,4}h). TOC pages (headings.json toc_pages) are skipped.
  missing: PDF body tokens with a higher count than in the md page (body + fig blocks) -> dropped content
  fig_missing: figure-box tokens absent from the whole md page -> values left in a figure
  extra: md tokens (outside notes) absent from the PDF page text -> conversion errors (or tokens on another page)
  pv/bin/python eval/data_audit/tokens.py [doc ...] > OUT.json
  pv/bin/python eval/data_audit/tokens.py --refilter OUT.json > REFILTERED.json
"""
import json, re, sys, unicodedata
from collections import Counter
from pathlib import Path
import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
C3 = ROOT / "corpus_v3"
DOCS = json.loads((C3 / "docs.json").read_text("utf-8"))["docs"]
NOTE = re.compile(r"\[(?:原印|中英版|手冊|待確認|依|截圖|註|新版|舊版|英文版|中文版)[^\]]*\]")
NUM = re.compile(r"\d+(?:\.\d+)?")
HEXA = re.compile(r"(?<![0-9A-Za-z])([0-9A-F]{3,4})h(?![0-9A-Za-z])")


def toks(text: str) -> Counter:
    t = unicodedata.normalize("NFKC", text).replace("<br>", " ")
    return Counter(NUM.findall(t)) + Counter(h.zfill(4) + "h" for h in HEXA.findall(t.replace(" h", "h")))


def md_pages(doc: str) -> dict[int, str]:
    p = re.split(r"<!-- page (\d+) -->", (C3 / "src" / f"{doc}.md").read_text("utf-8"))
    return {int(p[i]): NOTE.sub(" ", re.sub(r"<!--.*?-->", " ", p[i + 1], flags=re.S)) for i in range(1, len(p), 2)}


def audit(doc: str) -> dict:
    g = C3 / "gates" / doc
    crop = json.loads((g / "layout.json").read_text("utf-8"))["crop"]
    figs = json.loads((g / "figures.json").read_text("utf-8"))["pages"]
    toc = set(json.loads((g / "headings.json").read_text("utf-8")).get("toc_pages") or [])
    md = md_pages(doc)
    res, pdf_tok, pdf_raw = {}, {}, {}
    with pdfplumber.open(C3 / DOCS[doc]["source_pdf"]) as pdf:
        split = {}
        for n, page in enumerate(pdf.pages, 1):
            boxes = [f["bbox"] for f in (figs.get(str(n)) or {}).get("figures", [])]
            body, fig, allw = [], [], []
            for w in page.extract_words(keep_blank_chars=False, use_text_flow=True):
                cy, cx = (w["top"] + w["bottom"]) / 2, (w["x0"] + w["x1"]) / 2
                if not crop[0] <= cy <= crop[1]:
                    continue
                allw.append(w["text"])
                (fig if any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in boxes) else body).append(w["text"])
            split[n] = (toks(" ".join(body)), toks(" ".join(fig)))
            pdf_tok[n], pdf_raw[n] = toks(" ".join(allw)), unicodedata.normalize("NFKC", "".join(allw))
    mt = {n: toks(t) for n, t in md.items()}
    for n, (pb, pf) in split.items():
        if n in toc:
            continue
        m = mt.get(n, Counter())
        near = lambda k, src: any(src.get(q, Counter())[k] for q in (n - 1, n + 1))
        missing = {k: v - m[k] for k, v in pb.items() if v > m[k]}
        miss_abs = {k: v for k, v in missing.items() if not near(k, mt)}
        fig_missing = sorted(k for k in pf if m[k] == 0 and not near(k, mt))
        extra = sorted(k for k in m if pdf_tok[n][k] == 0 and k.replace("h", "") not in pdf_raw[n] and not near(k, pdf_tok))
        if miss_abs or fig_missing or extra or missing:
            res[n] = {"missing": miss_abs, "missing_nearby": {k: v for k, v in missing.items() if k not in miss_abs},
                      "fig_missing": fig_missing, "extra": extra, "pdf_tokens": sum(pdf_tok[n].values())}
    return res


def refilter(path: str) -> dict:
    """Second opinion for `extra`: drop a token that pdftotext -layout prints on the page or a neighbour (pdfplumber and
    poppler split some words differently). Pages whose crop band has < 5 PDF tokens are image pages (md from a figure read)."""
    import subprocess
    d, out = json.loads(Path(path).read_text("utf-8")), {}
    for doc, pages in d.items():
        t = subprocess.run(["pdftotext", "-layout", str(C3 / DOCS[doc]["source_pdf"]), "-"], capture_output=True, text=True).stdout
        txt = {n: re.sub(r"\s", "", unicodedata.normalize("NFKC", p)) for n, p in enumerate(t.split("\f"), 1)}
        for p, r in pages.items():
            n = int(p)
            near = "".join(txt.get(q, "") for q in (n - 1, n, n + 1))
            ex = [k for k in r["extra"] if k.rstrip("h") not in near]
            out.setdefault(doc, {})[p] = {"extra": ex, "image_page": r["pdf_tokens"] < 5, "missing": r["missing"],
                                          "fig_missing": r["fig_missing"]}
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--refilter"]:  # second pass over a saved run: tokens.py --refilter OUT.json > REFILTERED.json
        print(json.dumps(refilter(sys.argv[2]), ensure_ascii=False, indent=0))
    else:
        out = {d: audit(d) for d in (sys.argv[1:] or sorted(DOCS))}
        print(json.dumps(out, ensure_ascii=False, indent=0))
