#!/usr/bin/env python3
"""PDF -> Markdown with docling. Runs ONLY inside rag/.venv (P1 item 2);
pipeline.py calls it, nothing else imports it.

Writes into <out_dir>:
  <stem>.md          whole-document Markdown (docling export, untouched)
  <stem>.pages.json  {"<page_no>": "<markdown of that page>"}; joining the
                     pages with a blank line gives exactly <stem>.md, so page
                     provenance survives splitting into chapter files

Usage: .venv/bin/python convert_pdf.py <pdf> <out_dir>
"""
import hashlib
import json
import sys
from importlib.metadata import version
from pathlib import Path

from docling.document_converter import DocumentConverter


def main() -> int:
    pdf, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    doc = DocumentConverter().convert(pdf).document
    full = doc.export_to_markdown()
    pages = {str(n): md for n in sorted(doc.pages) if (md := doc.export_to_markdown(page_no=n))}
    assert "\n\n".join(pages.values()) == full, "per-page export does not rebuild the document"
    (out / f"{pdf.stem}.md").write_text(full + "\n", encoding="utf-8", newline="\n")
    (out / f"{pdf.stem}.pages.json").write_text(
        json.dumps({"docling": version("docling"), "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(), "pages": pages}, ensure_ascii=False, indent=0) + "\n",
        encoding="utf-8", newline="\n")
    print(f"{pdf.name}: {len(pages)} pages, docling {version('docling')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
