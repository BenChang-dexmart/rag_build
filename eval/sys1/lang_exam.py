"""How often the language of the reply is decided right (reply_language.py), on chats with the language wanted for every message. No model.

  python eval/sys1/lang_exam.py CHATS.jsonl [LABELS.json]

CHATS: {"id", "kind", "said": [{"q", "want": "zh" | "en"}]}. LABELS: {"d025/1": "English", ...}, the wish of a message as a model without fault would
give it; a message that names a language and is not in it is an error. Prints the rate with the labels and the rate with the sentence patterns
that stand in when the model gives none."""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import reply_language as rl  # noqa: E402
import wish  # noqa: E402


def run(chats: list[dict], label) -> list[tuple]:
    """(the message's id, kind, text, wanted, decided, label) of every message; the labels of the earlier ones are kept as the record keeps them."""
    out = []
    for c in chats:
        records = []
        for n, m in enumerate(c["said"], 1):
            said = label(f"{c['id']}/{n}", m["q"])
            out.append((f"{c['id']}/{n}", c["kind"], m["q"], m["want"], rl.decide(records, m["q"], said)[0], said))
            records.append({"question": m["q"], "trace": {"lang": {"wish": said}}})
    return out


def main(chats: str, labels: str | None = None) -> None:
    chats = [json.loads(x) for x in Path(chats).read_text("utf-8").splitlines() if x.strip()]
    ways = {"patterns": lambda _, q: wish.by_rule(q) if wish.names_one(q) else rl.NONE}
    if labels:
        known = json.loads(Path(labels).read_text("utf-8"))
        ways = {"labels": lambda at, q: known[at] if wish.names_one(q) else rl.NONE} | ways
        if idle := [f"{c['id']}/{n}" for c in chats for n, m in enumerate(c["said"], 1) if f"{c['id']}/{n}" in known and not wish.names_one(m["q"])]:
            print("labelled, but no name of a language is found in:", idle)
    for way, label in ways.items():
        rows = run(chats, label)
        wrong = [r for r in rows if r[3] != r[4]]
        print(f"{way}: {len(rows) - len(wrong)}/{len(rows)} = {100 * (1 - len(wrong) / len(rows)):.1f} % | wrong by kind {dict(collections.Counter(r[1] for r in wrong))}")
        for r in wrong:
            print("  ", r[0], r[1], "| wanted", r[3], "got", r[4], "| label", r[5], "|", r[2])


if __name__ == "__main__":
    main(*sys.argv[1:])
