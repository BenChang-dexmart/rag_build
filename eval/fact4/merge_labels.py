#!/usr/bin/env python3
"""Merge independent dimension reads; default dry run, --write applies.

Only empty or previously [判讀] label cells are editable. Original printed labels
are preserved. Missing entries are null. Counts cover editable rows: agree12
means identical non-null first reads; tiebreak means read3 agrees with one
non-null first read; empty means no agreement. All inputs are validated before writes.
"""
import argparse
import json
import re
from pathlib import Path

try:
    from .dim_rows import NUMBER, ROOT, SRC, parse_tables, source_tables
except ImportError:
    from dim_rows import NUMBER, ROOT, SRC, parse_tables, source_tables

VOCAB = ROOT / "corpus_v3/dimlabels/VOCAB.md"
MARKER = "[判讀]"


def vocabulary(path=VOCAB):
    result, language = {}, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line in ("## zh", "## en"):
            language = line[3:]
            result[language] = set()
        elif line.startswith("- ") and language:
            label = line[2:]
            if NUMBER.search(label) or any(c in label for c in "|[]<>\\"):
                raise ValueError("unsafe vocabulary label")
            result[language].add(label)
    if set(result) != {"zh", "en"} or not all(result.values()):
        raise ValueError("vocabulary must define zh and en")
    return result


def read_labels(path, rows, docs, vocab):
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("read must be a JSON array")
    out = {}
    for record in records:
        if not isinstance(record, dict) or set(record) != {"doc", "fig", "row", "label"}:
            raise ValueError("read entries must contain only doc, fig, row, label")
        doc, fig, row, label = (record[k] for k in ("doc", "fig", "row", "label"))
        if not isinstance(doc, str) or not isinstance(fig, str) or type(row) is not int:
            raise ValueError("invalid row identity")
        key = (doc, fig, row)
        if key not in rows:
            raise ValueError(f"unknown dimension row: {key}")
        if key in out:
            raise ValueError(f"duplicate dimension row: {key}")
        language = docs[doc]["language"]
        if label is not None and (not isinstance(label, str) or label not in vocab[language]):
            raise ValueError(f"label outside {language} vocabulary for {key}")
        out[key] = label
    return out


def row_numbers(tables):
    """Preserve table boundaries, row ordering, spelling and multiplicity of numbers."""
    return [[NUMBER.findall(r["label"] + " | " + r["value"]) for r in t["rows"]] for t in tables]


def replace_label(line, label):
    # Replace only the first cell; preserve the complete value cell and line ending.
    return re.sub(r"^(\s*\|)[^|]*(\|)", lambda m: m[1] + " " + label + " " + m[2], line, count=1)


def merge(read1, read2, *, tiebreak=None, src=SRC, docs_file=None, vocab_file=VOCAB, write=False):
    docs_file = docs_file or ROOT / "corpus_v3/docs.json"
    docs = json.loads(Path(docs_file).read_text(encoding="utf-8"))["docs"]
    tables = source_tables(src)
    rows = {(t["doc"], t["fig"], r["row"]): r for t in tables for r in t["rows"]}
    if len(rows) != sum(len(t["rows"]) for t in tables):
        raise ValueError("ambiguous dimension row identity")
    if any(t["kind"] != "dimension" for t in tables):
        raise ValueError("dimension table outside a dimension fig block")
    vocab = vocabulary(vocab_file)
    a, b = [read_labels(path, rows, docs, vocab) for path in (read1, read2)]
    c = read_labels(tiebreak, rows, docs, vocab) if tiebreak is not None else {}
    counts = {"agree12": 0, "tiebreak": 0, "empty": 0}
    edits = {}
    for key, r in rows.items():
        if r["label"] and not r["label"].startswith(MARKER):
            continue
        left, right = a.get(key), b.get(key)
        if left is not None and left == right:
            label = MARKER + " " + left
            counts["agree12"] += 1
        elif c.get(key) is not None and c[key] in (left, right):
            label = MARKER + " " + c[key]
            counts["tiebreak"] += 1
        else:
            label = ""
            counts["empty"] += 1
        if label != r["label"]:
            edits.setdefault(key[0], {})[r["line"]] = label
    pending = []
    for doc, replacements in edits.items():
        path = Path(src) / f"{doc}.md"
        before = path.read_text(encoding="utf-8")
        lines = before.splitlines(keepends=True)
        for line, label in replacements.items():
            lines[line] = replace_label(lines[line], label)
        after = "".join(lines)
        old, new = [parse_tables(text, doc) for text in (before, after)]
        assert row_numbers(old) == row_numbers(new), f"row numbers changed in {doc}"
        assert [[r["value"] for r in t["rows"]] for t in old] == [
            [r["value"] for r in t["rows"]] for t in new], f"value cells changed in {doc}"
        assert NUMBER.findall(before) == NUMBER.findall(after), f"document numbers changed in {doc}"
        pending.append((path, before, after))
    if write:
        for path, before, _ in pending:
            if path.read_text(encoding="utf-8") != before:
                raise ValueError(f"source changed while merging: {path}")
        for path, _, after in pending:
            path.write_text(after, encoding="utf-8")
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("read1", type=Path)
    p.add_argument("read2", type=Path)
    p.add_argument("--tiebreak", type=Path, help="optional third independent read")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    print(json.dumps(merge(args.read1, args.read2, tiebreak=args.tiebreak, write=args.write)))


if __name__ == "__main__":
    main()
