#!/usr/bin/env python3
"""PDF -> Markdown with docling. Runs ONLY inside rag/.venv (P1 item 2);
pipeline.py calls it, nothing else imports it.

Writes into <out_dir>:
  <stem>.md          whole-document Markdown (docling export, untouched)
  <stem>.pages.json  {"docling", "models", "pdf_sha256", "pages": {"<page_no>": "<markdown of that page>"}};
                     "models" records what the run used (P1 decision 36); joining the
                     pages with a blank line gives exactly <stem>.md, so page
                     provenance survives splitting into chapter files

  <stem>.structure.json  {"models", "pdf_sha256", "markdown_sha256", "document"}: the full DoclingDocument
                     (item labels such as section_header / page_header, page numbers, bounding boxes), kept for
                     cleaning and structuring (P1 decision 39); markdown_sha256 is the sha256 of <stem>.md

Usage: .venv/bin/python convert_pdf.py <pdf> <out_dir>
"""
import hashlib
import json
import sys
from importlib.metadata import version
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter
from huggingface_hub import scan_cache_dir

PACKAGES = ("docling", "docling-core", "docling-ibm-models", "docling-parse", "rapidocr", "torch")


def models(converter: DocumentConverter) -> dict:
    """Package versions, the OCR option this converter uses and the cached docling-project model snapshots
    (all of them, if several)."""
    snaps = {r.repo_id: sorted(v.commit_hash for v in r.revisions)
             for r in sorted(scan_cache_dir().repos, key=lambda r: r.repo_id) if r.repo_id.startswith("docling-project/")}
    ocr = converter.format_to_options[InputFormat.PDF].pipeline_options.ocr_options.kind
    return {"packages": {p: version(p) for p in PACKAGES}, "ocr": ocr, "hf_snapshots": snaps}


def main() -> int:
    pdf, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    converter = DocumentConverter()
    doc = converter.convert(pdf).document
    full = doc.export_to_markdown()
    pages = {str(n): md for n in sorted(doc.pages) if (md := doc.export_to_markdown(page_no=n))}
    assert "\n\n".join(pages.values()) == full, "per-page export does not rebuild the document"
    (out / f"{pdf.stem}.md").write_text(full + "\n", encoding="utf-8", newline="\n")
    (out / f"{pdf.stem}.pages.json").write_text(
        json.dumps({"docling": version("docling"), "models": models(converter), "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(), "pages": pages}, ensure_ascii=False, indent=0) + "\n",
        encoding="utf-8", newline="\n")
    md_bytes = (full + "\n").encode("utf-8")
    (out / f"{pdf.stem}.structure.json").write_text(
        json.dumps({"models": models(converter), "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
                    "markdown_sha256": hashlib.sha256(md_bytes).hexdigest(), "document": doc.export_to_dict()},
                   ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{pdf.name}: {len(pages)} pages, docling {version('docling')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
