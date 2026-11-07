#!/usr/bin/env python3
"""Build the dimension-reader worklist; render a PDF page only if its crop is absent."""
import argparse
import json
import subprocess
from pathlib import Path

try:
    from .dim_rows import ROOT, SRC, source_tables
except ImportError:
    from dim_rows import ROOT, SRC, source_tables

OUT = ROOT / "corpus_v3/dimlabels"
MAIN_FIGS = Path("/data/Dexmart/rag/corpus_v3/figs")


def build_worklist(src, docs_file, figs, pages_dir):
    docs = json.loads(Path(docs_file).read_text(encoding="utf-8"))["docs"]
    items, crops, rendered, page_images = [], set(), set(), set()
    for table in source_tables(src):
        doc, fig = table["doc"], table["fig"]
        page, = table["pages"]
        crop = Path(figs) / doc / f"{fig}.png"
        if crop.is_file():
            images = [str(crop.resolve())]
            crops.add(str(crop.resolve()))
            image_kind = "crop"
        else:
            target = Path(pages_dir) / f"{doc}-p{page}.png"
            if not target.is_file():
                pdf = (Path(docs_file).parent / docs[doc]["source_pdf"]).resolve()
                target.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-singlefile",
                                "-r", "150", "-png", str(pdf), str(target.with_suffix(""))],
                               check=True, capture_output=True)
                if not target.is_file():
                    raise RuntimeError(f"pdftoppm did not create {target}")
                rendered.add(str(target.resolve()))
            images = [str(target.resolve())]
            page_images.add(str(target.resolve()))
            image_kind = "page"
        items.append({"doc": doc, "page": page, "fig": fig, "language": docs[doc]["language"],
                      "images": images, "image_kind": image_kind,
                      "rows": [{k: r[k] for k in ("row", "label", "value")} for r in table["rows"]]})
    stats = {"tables": len(items), "rows": sum(len(t["rows"]) for t in items),
             "images_found": len(crops), "page_images": len(page_images), "images_rendered": len(rendered)}
    return items, stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src", type=Path, default=SRC)
    p.add_argument("--docs", type=Path, default=ROOT / "corpus_v3/docs.json")
    p.add_argument("--figs", type=Path, default=MAIN_FIGS)
    p.add_argument("--pages", type=Path, default=OUT / "pages")
    p.add_argument("--out", type=Path, default=OUT / "worklist.json")
    args = p.parse_args()
    items, stats = build_worklist(args.src, args.docs, args.figs, args.pages)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
