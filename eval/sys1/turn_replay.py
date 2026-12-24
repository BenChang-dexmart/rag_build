"""The model's stored replies about whole chats through the real check (turn.check): which are looked up, and which go back to the
model and why. CPU, no model; loads the manuals' words, so not beside a host run.

  python eval/sys1/turn_replay.py turn-out.jsonl [--grades turns-A.jsonl turns-B.jsonl] [--out FILE]
  python eval/sys1/turn_replay.py req-DAY.jsonl    a request log of the service; `was`: what the check said when it ran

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
import desk  # noqa: E402
import turn  # noqa: E402


def judge(row: dict) -> dict | None:
    rows = [list(m) for m in re.findall(rf"^({turn.CUSTOMER}|{turn.SERVICE}): (.*)$", row["question"], re.M)]
    if sum(who == turn.CUSTOMER for who, _ in rows) < 2:
        return None  # a single message: this step never sees it
    words, rows = rows[-1][1], rows[:-1]
    typed = [x for who, x in reversed(rows) if who == turn.CUSTOMER]
    got = asked.spelling(typed[0])
    state = {"pending": typed[0], "candidates": list(got.names), "inferred": False} if got and got.ask else {}
    return passed(row["key"], row["said"], words, {"rows": rows, "latest": rows[-1][1], "subjects": typed, "last": typed[0], "state": state})


def logged(records: list[dict]):
    """Every reply of the model in a request log, against the chat as it is given now: the customer's own words, all of them."""
    talks = collections.defaultdict(list)
    for r in records:
        if r.get("kind") == "request" and isinstance(r.get("view"), dict):
            talks[r.get("conversation_id")].append(r)
    for key, recs in talks.items():
        recs.sort(key=lambda r: r["ts_start"])
        for n, r in enumerate(recs):
            said = ((r.get("trace") or {}).get("turn") or {}).get("said")
            if said and n:
                last = next((x["question_asked"] for x in reversed(recs[:n]) if x.get("question_asked") and not str(x.get("route_kind")).startswith("desk_")), None)
                was = r["trace"]["turn"]
                yield passed(f"{key[:8]}/{n + 1}", said, " ".join(r["question"].split()), turn.chat(recs[:n], last, r.get("state"))) | {"was": was.get("why") or ""}


def passed(key: str, reply: str, words: str, chat: dict) -> dict:
    """What the check says of the model's first reply. That it is told why and asked again cannot be replayed."""
    state, last = chat["state"] or {}, chat["last"] or ""
    waiting = state.get("pending") or ""
    try:
        said = json.loads(reply)
        question = " ".join(said["question"].split())
        why = turn._put_in((waiting, last, words), words, desk.joined(words, state)) or ("not understood" if not said["understood"] else turn.check(
            question, said["other"], words, chat["rows"], chat["latest"], chat["subjects"], state, waiting or last))
    except Exception as e:  # noqa: BLE001 — as turn.read
        said, question, why = {}, None, type(e).__name__
    return {"key": key, "why": why, "other": said.get("other"), "words": words, "question": question}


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
    stored = lines(a.said)
    judged = logged(stored) if any("kind" in x for x in stored) else filter(None, map(judge, stored))
    got = [r | {"bad": bad.get(r["key"], [])} for r in judged]
    if a.out:
        Path(a.out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got), "utf-8")
    print("chats", len(got), "| looked up", sum(not r["why"] for r in got), "| of these graded bad", sum(not r["why"] and bool(r["bad"]) for r in got))
    print(collections.Counter(str(r["why"]).split(":")[0] for r in got).most_common())
    for title, keep in (("NOT USED", lambda r: r["why"]), ("USED AND GRADED BAD", lambda r: not r["why"] and r["bad"]),
                        ("USED NOW, NOT WHEN IT RAN", lambda r: not r["why"] and r.get("was"))):
        print("##", title)
        for r in filter(keep, got):
            print(r["key"], "|", r["why"] or "", *(["| was:", r["was"]] if "was" in r else []), "|", ",".join(r["bad"]) or "ok", "|", r["words"], "->", r["question"])


if __name__ == "__main__":
    main()
