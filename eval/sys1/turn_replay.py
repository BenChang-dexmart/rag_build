"""The model's stored replies about whole chats through the real check (turn.check): which are looked up, and which go the way they
go today and why. CPU, no model; loads the manuals' words, so not beside a host run.

  python eval/sys1/turn_replay.py turn-out.jsonl [--grades turns-A.jsonl turns-B.jsonl] [--out FILE]

turn-out.jsonl: {"key", "question": the chat as the model got it, "said": its reply, "s"}. A grade is {"id", "verdict", "why"}; anything
but ok / ok-unclear is bad. The stored chats have no state: the one of 您是指 DEV 嗎 is made from the question that brings it."""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import asked  # noqa: E402
import turn  # noqa: E402


def judge(row: dict) -> dict | None:
    rows = [list(m) for m in re.findall(rf"^({turn.CUSTOMER}|{turn.SERVICE}): (.*)$", row["question"], re.M)]
    if sum(who == turn.CUSTOMER for who, _ in rows) < 2:
        return None  # a single message: this step never sees it
    words, rows = rows[-1][1], rows[:-1]
    before = next(x for who, x in reversed(rows) if who == turn.CUSTOMER)
    got = asked.spelling(before)
    state = {"pending": before, "candidates": list(got.names), "inferred": False} if got and got.ask else {}
    try:
        said = json.loads(row["said"])
        question = " ".join(said["question"].split())
        why = turn._put_in([x for who, x in rows if who == turn.CUSTOMER], words, state) or (
            turn.check(question, said["other"], words, rows, state, before) if said["understood"] else "not understood")
    except Exception as e:  # noqa: BLE001 — as turn.read
        said, question, why = {}, None, type(e).__name__
    return {"key": row["key"], "why": why, "other": said.get("other"), "words": words, "question": question}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("said")
    ap.add_argument("--grades", nargs="*", default=[])
    ap.add_argument("--out")
    a = ap.parse_args()
    lines = lambda p: [json.loads(x) for x in Path(p).read_text("utf-8").splitlines() if x.strip()]  # noqa: E731
    bad = collections.defaultdict(list)
    for p in a.grades:
        for g in lines(p):
            if g["verdict"] not in ("ok", "ok-unclear"):
                bad[g["id"]].append(g["verdict"])
    got = [r | {"bad": bad.get(r["key"], [])} for x in lines(a.said) if (r := judge(x))]
    if a.out:
        Path(a.out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got), "utf-8")
    print("chats", len(got), "| looked up", sum(not r["why"] for r in got), "| of these graded bad", sum(not r["why"] and bool(r["bad"]) for r in got))
    print(collections.Counter(str(r["why"]).split(":")[0] for r in got).most_common())
    for title, keep in (("NOT USED", lambda r: r["why"]), ("USED AND GRADED BAD", lambda r: not r["why"] and r["bad"])):
        print("##", title)
        for r in filter(keep, got):
            print(r["key"], "|", r["why"] or "", "|", ",".join(r["bad"]) or "ok", "|", r["words"], "->", r["question"])


if __name__ == "__main__":
    main()
