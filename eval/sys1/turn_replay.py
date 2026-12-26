"""The model's stored replies about whole chats through the real reading and check (turn.named, turn.take): which are looked up, and
which go back to the model and why. CPU, no model; loads the manuals' words, so not beside a host run.

  python eval/sys1/turn_replay.py live.jsonl --chats requests.jsonl [--schemas schemas.json] [--grades grades.jsonl] [--out FILE]
  python eval/sys1/turn_replay.py req-DAY.jsonl    a request log of the service; `was`: what the check said when it ran

requests.jsonl: {"key", "messages": what the model was given}; live.jsonl: {"key", "said"}; a grade: {"key", "grade_of_the_new_reading"},
anything but ok is bad. What the program gives the model must be what these chats have, byte for byte. The stored chats have no state:
the one of 您是指 DEV 嗎 is made from the question that brings it. `rules`: what is looked up should the model stay with a reply that
is not used."""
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


def judge(row: dict, asked_: list[dict], schema: dict | None) -> dict:
    """`asked_`: the messages the model was given for this reply."""
    text = asked_[1]["content"]
    rows = [list(m) for m in re.findall(rf"^({turn.CUSTOMER}|{turn.SERVICE})(?: \d+(?: \(the LAST message\))?)?: (.*)$", text, re.M)]
    words, rows = rows[-1][1], rows[:-1]
    typed = [x for who, x in rows if who == turn.CUSTOMER]
    got = asked.spelling(typed[-1])
    state = {"pending": typed[-1], "candidates": list(got.names), "inferred": False} if got and got.ask else {}
    chat = {"rows": rows, "latest": rows[-1][1], "said": [[x] for x in typed], "last": typed[-1], "state": state, "asks": bool(state)}
    names = turn.named(chat["said"], words, state)
    same = turn.given(chat, words, names) == asked_ and (schema is None or json.dumps(turn.shape(names)) == json.dumps(schema))
    return passed(row["key"], row["said"], words, chat) | {"given": same}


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
    """What becomes of the model's first reply. That it is told why and asked again cannot be replayed."""
    from demo import server
    state, last, got, rules = chat["state"] or {}, chat["last"] or "", None, None
    sent = desk.joined(words, state) or {"last": last}
    why = turn._put_in((state.get("pending") or "", last, words), words, sent)
    if not why:
        try:
            got = turn.take(reply, words, chat, turn.named(chat["said"], words, state))
            why = got.why
        except Exception as e:  # noqa: BLE001 — as turn.read
            why = type(e).__name__
        if why:
            rules = server.resolve_followup_question(words, sent, None)  # no engine: only the choice of a series asks it
    return {"key": key, "why": why, "words": words, "rules": rules} | ({k: getattr(got, k) for k in ("kind", "other", "about", "question")} if got else {
        "kind": None, "other": None, "about": None, "question": None}) | {"wrote": json.loads(reply).get("question") if got else None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("said")
    ap.add_argument("--chats")
    ap.add_argument("--schemas")
    ap.add_argument("--grades")
    ap.add_argument("--out")
    a = ap.parse_args()
    lines = lambda p: [json.loads(x) for x in Path(p).read_text("utf-8").splitlines() if x.strip()]  # noqa: E731
    grades = {g["key"]: g["grade_of_the_new_reading"] for g in lines(a.grades)} if a.grades else {}
    chats = {r["key"]: r["messages"] for r in lines(a.chats)} if a.chats else {}
    schemas = {k: v["schema"] for k, v in json.loads(Path(a.schemas).read_text("utf-8")).items()} if a.schemas else {}
    judged = (judge(r, chats[r["key"]], schemas.get(r["key"])) for r in lines(a.said)) if chats else logged(lines(a.said))
    got = [r | {"grade": grades.get(r["key"], "-")} for r in judged]
    if a.out:
        Path(a.out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got), "utf-8")
    if chats:
        print("given to the model as recorded", sum(r["given"] for r in got), "of", len(got), *(r["key"] for r in got if not r["given"]))
    for title, some in (("all", got), ("graded ok", [r for r in got if r["grade"] == "ok"]), ("graded bad", [r for r in got if r["grade"] not in ("ok", "-")]), ("not graded", [r for r in got if r["grade"] == "-"])):
        print(f"{title}: {len(some)} | accepted {sum(not r['why'] for r in some)} | sent back", collections.Counter(str(r["why"]).split(":")[0] for r in some if r["why"]).most_common())
    for title, keep in (("SENT BACK", lambda r: r["why"]), ("USED AND GRADED BAD", lambda r: not r["why"] and r["grade"] not in ("ok", "-")),
                        ("A PRODUCT PUT BEHIND", lambda r: not r["why"] and r["question"] != (r["wrote"] or "").strip()), ("ASKS NOTHING", lambda r: not r["why"] and not r["question"]),
                        ("USED NOW, NOT WHEN IT RAN", lambda r: not r["why"] and r.get("was"))):
        print("##", title)
        for r in filter(keep, got):
            print(r["key"], "|", r["grade"], "|", r["why"] or "", *(["| was:", r["was"]] if "was" in r else []), "|", r["words"], "->", r["question"] or r["wrote"],
                  *(["| the rules:", r["rules"]] if r["rules"] else []))


if __name__ == "__main__":
    main()
