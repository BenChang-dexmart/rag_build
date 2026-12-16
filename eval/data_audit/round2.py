"""Run from repository root. Source line numbers, including page markers."""
import json
import re
from pathlib import Path

ROOT = Path("corpus_v3")


def cells(row):
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip()[1:-1])]


def detect():
    for doc in sorted(json.loads((ROOT / "docs.json").read_text())["docs"]):
        lines = (ROOT / "src" / (doc + ".md")).read_text().splitlines()
        fig = False
        prev = None
        for i, line in enumerate(lines, 1):
            if match := re.match(r"<!-- page (\d+)", line):
                page = int(match[1])
            if line.startswith("<!-- fig "):
                fig = True
            if line.startswith("<!-- /fig"):
                fig = False
            if not line.startswith("|"):
                prev = None
                continue
            row = cells(line)
            if prev is None:
                width = len(row)
                if fig and width == 2:
                    body = []
                    for item in lines[i+1:]:
                        if not item.startswith("|"):
                            break
                        body.append(cells(item))
                    if len(body) >= 8 and sum(not x[-1] for x in body) >= .85 * len(body):
                        yield doc, page, i, "figure"
            elif len(row) != width:
                yield doc, page, i, "width"
            elif (not row[0] and width >= 4 and sum(map(bool, row)) == 1
                  or width >= 6 and re.match(r"^\d\d-\d\d$", row[0]) and not any(row[-3:])):
                yield doc, page, i, "split"
            elif not row[-1] and prev[-1] and (
                ("下位" in line and "上位" in lines[i-2])
                or ("low" in line.lower() and "high" in lines[i-2].lower())
                or ("wig-wag" in line.lower() and "wig-wag" in lines[i-2].lower())
            ):
                yield doc, page, i, "span"
            prev = row


if __name__ == "__main__":
    for hit in detect():
        print(*hit)
