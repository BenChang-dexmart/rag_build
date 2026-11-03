"""PH-4 item 3: drop new sealed questions whose evidence repeats an MVP-3 question; prints counts and ids only, never text.

    python3 eval/mvp5_overlap.py            # writes /data/mvp5-sealed/mvp5_holdout.jsonl (refuses to overwrite)
    python3 eval/mvp5_overlap.py mvp6       # PH-7: /data/mvp6-sealed/mvp6_holdout.jsonl, also against the PH-4 set
    python3 eval/mvp5_overlap.py mvp7       # PH-9: also against the PH-4 and PH-7 sets
"""
import collections
import json
import sys
from pathlib import Path

SET = sys.argv[1] if len(sys.argv) > 1 else "mvp5"
OLD = [Path("eval/mvp3_dev.jsonl"), Path("/data/mvp3-sealed/mvp3_holdout.jsonl")] + \
    [Path(f"/data/mvp{n}-sealed/mvp{n}_holdout.jsonl") for n in range(5, int(SET[3:]))]
NEW = sorted(Path(f"/data/{SET}-sealed/jobs").glob("h*/questions.jsonl"))
OUT = Path(f"/data/{SET}-sealed/{SET}_holdout.jsonl")


def ws(s: str) -> str:
    return " ".join(s.replace("<br>", " ").replace("|", " ").split())


def evid(r: dict) -> list[tuple[str, int, str]]:
    return [(e["doc_id"], e["page"], ws(e["text"])) for e in r.get("evidence") or []]


def overlaps(a, b) -> bool:
    return a[:2] == b[:2] and (a[2] in b[2] or b[2] in a[2])


def main() -> None:
    if OUT.exists():
        sys.exit(f"REFUSED: {OUT} exists")
    old = [e for f in OLD for r in map(json.loads, f.read_text("utf-8").splitlines()) for e in evid(r)]
    keep, drop = [], []
    for f in NEW:
        for r in map(json.loads, f.read_text("utf-8").splitlines()):
            (drop if any(overlaps(e, o) for e in evid(r) for o in old) else keep).append(r)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep), "utf-8")
    OUT.chmod(0o600)
    print(f"kept {len(keep)}, dropped {len(drop)}: {[r['id'] for r in drop]}")
    print("kept per (lang, category):", sorted(collections.Counter((r["lang"], r["category"]) for r in keep).items()))


if __name__ == "__main__":
    assert overlaps(("d", 1, "abc def"), ("d", 1, "xx abc def yy")) and not overlaps(("d", 1, "abc"), ("d", 2, "abc"))
    main()
