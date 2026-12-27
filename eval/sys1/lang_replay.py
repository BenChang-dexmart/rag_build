"""The language of every recorded reply, decided again from the record (reply_language.py), beside the one it was sent in. No model.

  python eval/sys1/lang_replay.py [--labels LABELS.json] RECORDS.jsonl ...

LABELS: {the message as typed: its label}, what the wish call would give; without one the sentence patterns stand in. Lists each reply whose language
changes, and the messages that name a language with the label they got."""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import reply_language as rl  # noqa: E402
import wish  # noqa: E402


def chats(paths: list[str]) -> dict[str, list[dict]]:
    """conversation -> its requests in order, each once: a host's log of a day is copied more than once."""
    seen, out = set(), collections.defaultdict(list)
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if '"kind": "request"' not in line and '"kind":"request"' not in line:
                    continue
                r = json.loads(line)
                if r.get("kind") == "request" and r["request_id"] not in seen and isinstance(r.get("question"), str) and isinstance(r.get("view"), dict):
                    seen.add(r["request_id"])
                    body = r["view"]["body"]
                    out[r.get("conversation_id") or r["request_id"]].append(  # the rest of a record is not kept: it is most of the file
                        {"question": r["question"], "ts": r["ts_start"], "trace": {}, "asked": r.get("question_asked"), "id": r["request_id"],
                         "view": {"body": {"desk": body.get("desk"), "lang": body.get("lang"), "text": (body.get("text") or "")[:160]}}})
    return {k: sorted(v, key=lambda r: r["ts"]) for k, v in out.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels")
    ap.add_argument("records", nargs="+")
    a = ap.parse_args()
    known = json.loads(Path(a.labels).read_text("utf-8")) if a.labels else {}
    n, changed, wishes = 0, [], []
    for cid, recs in chats(a.records).items():
        for i, r in enumerate(recs):
            q = r["question"]
            label = known.get(q) or (wish.by_rule(q) if wish.names_one(q) else rl.NONE)
            r["trace"] = {"lang": {"wish": label}}
            if wish.names_one(q):
                wishes.append((label, q in known, q))
            new, was = rl.decide(recs[:i], q, label)[0], r["view"]["body"]["lang"]
            n += was is not None
            if was not in (None, new):
                changed.append((cid[:8], i + 1, was, new, label, q, recs[i - 1]["question"] if i else "", r["view"]["body"]["desk"]))
    print(f"{n} replies, {len(changed)} change their language")
    for c in changed:
        print(json.dumps(c, ensure_ascii=False))
    print(f"--- {len(wishes)} messages name a language")
    for (label, given, q), times in collections.Counter(wishes).most_common():
        print(times, label, "" if given else "(by rule)", "|", q)


if __name__ == "__main__":
    main()
