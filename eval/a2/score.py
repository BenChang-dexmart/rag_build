"""A2 small test, scored against the lines in README.md.

  python -m eval.a2.score JOB                          counts, and JOB/pairs.jsonl + JOB/key.json for two blind judges
  python -m eval.a2.score JOB --verdicts A.jsonl B.jsonl [C.jsonl]    the lines; C settles what A and B judge differently

JOB holds off.jsonl, on.jsonl, rows.jsonl. A verdict line: {"id", "R1", "R2": pass|fail|factual_error|high_risk,
"changed": whether a value, a code, a state, a condition or the rows listed differ between the two replies; other wording
alone is no change}."""
import argparse
import json
import random
import re
from pathlib import Path

from eval.a2.run import read, r, sample

VERDICTS = ("pass", "fail", "factual_error", "high_risk")
DEFAULT = re.compile(r"預設|default", re.I)
CONTROLLER_MAX, PLAIN_MAX, WORSE_MAX = 11, .02, 2


def listed_rows_not_handed_over(x, chunks):
    """(kept, only the model's list): a case or claim on a row of the hand-over list in a reply that is not a hand-off."""
    import hr
    if "handoff" in x["reply"]:
        return False, False
    ids = x["fact"]["trace"]["chunk_ids"]
    kept = any(hr.bind(p, c.get("quote") or "", c.get("text", "")) for p, c in hr.citations(x["reply"] | {"trace": x["fact"]["trace"]})) if x["reply"].get("claims") else False
    cases = r.mvp4.raw_cases(x["fact"]["trace"].get("llm_raw") or "")
    ps = hr.passages(ids)
    return kept, any(hr.bind(ps[c["passage"] - 1], c["quote"], c["text"], fallback=False) for c in cases if 1 <= c["passage"] <= len(ps))


def counts(job):
    rows = {x["id"]: x for x in read(job / "rows.jsonl")}
    off, on = ({x["id"]: x for x in read(job / f"{arm}.jsonl")} for arm in ("off", "on"))
    if bad := [f"{arm} {i}" for arm, got in (("off", off), ("on", on)) for i in rows if i not in got or "error" in got[i]]:
        raise SystemExit(f"not every question has a reply (connection or program error), so nothing is scored: {bad}")
    text = lambda x: x["reply"]["reply"]  # noqa: E731
    differ = [i for i in rows if text(off[i]) != text(on[i])]
    nxt = lambda x: (x["reply"].get("flow") or {}).get("next")  # noqa: E731
    with r.assemble.other_index(r.INDEX if r.INDEX.exists() else Path(".")) as chunks:
        missed = {i: listed_rows_not_handed_over(on[i], chunks) for i in rows}
        whole = [i for i in differ if any(r.mvp4.whole_table(rows[i]["question"], (chunks.get(c.split("+")[0]) or {}).get("section_title") or "")
                                          for c in on[i]["fact"]["trace"]["chunk_ids"])]
    plain = set(sample()["plain"])
    out = {"questions": len(rows), "new outputs": {"off": sum(x["live"] for x in off.values()), "on": sum(x["live"] for x in on.values())},
           "no answer: reply cut off or unreadable": {arm: {i: x["no_answer"] for i, x in got.items() if "no_answer" in x} for arm, got in (("off", off), ("on", on))},
           "controller failed": {arm: [i for i, x in got.items() if (x["reply"].get("flow") or {}).get("reason") == "controller_failed"] for arm, got in (("off", off), ("on", on))},
           "replies that differ": differ, "of them plain": [i for i in differ if i in plain],
           "lists cases": [i for i in rows if "cases" in on[i]["fact"]["trace"]],
           "hand-over: kept row not handed over": [i for i, (kept, _) in missed.items() if kept],
           "hand-over: row only in the model's list": [i for i, (_, listed) in missed.items() if listed],
           "hand-over: only off": [i for i in rows if "handoff" in off[i]["reply"] and "handoff" not in on[i]["reply"]],
           "controller choice changed": [i for i in rows if nxt(off[i]) != nxt(on[i])],
           "whole-table text differs (for reading)": whole}
    return rows, off, on, out


def pairs(job, rows, off, on, differ):
    rng, key, out = random.Random(20261222), {}, []
    asked = [i for i in rows if i in differ or {"target", "target_if_default"} & set(rows[i]["groups"])]
    for i in rng.sample(asked, len(asked)):
        flip = rng.random() < .5
        key[i] = {"R1": "on" if flip else "off", "R2": "off" if flip else "on"}
        reply = {"off": off[i]["reply"]["reply"], "on": on[i]["reply"]["reply"]}
        out.append({"id": i, "question": rows[i]["question"], "expected": rows[i]["expected"], "gold": rows[i]["gold"], **{k: reply[v] for k, v in key[i].items()}})
    (job / "pairs.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), "utf-8")
    (job / "key.json").write_text(json.dumps(key, indent=1) + "\n")
    return asked


def settle(files, key):
    judged = [{x["id"]: x for x in read(f)} for f in files]
    out, open_ = {}, []
    for i, k in key.items():
        votes = [{**{k[s]: v[i][s] for s in ("R1", "R2")}, "changed": v[i]["changed"]} for v in judged if i in v]
        if any(x[a] not in VERDICTS for x in votes for a in ("off", "on")):
            raise SystemExit(f"{i}: unknown verdict")
        if len(votes) > 1 and votes[0] == votes[1]:
            out[i] = votes[0]
        elif len(votes) == 3:
            out[i] = votes[2]
        else:
            open_.append(i)
    if open_:
        raise SystemExit(f"two equal verdicts or a third one needed: {open_}")
    return out


def lines(rows, on, auto, verdicts):
    """The README's lines: name -> (holds, the ids or numbers)."""
    s = sample()
    targets = list(s["target"])
    for i in s["target_if_default"]:
        if any(DEFAULT.search(c["quote"]) for c in on[i]["reply"].get("claims") or []):
            targets.append(i)
    rescued = [i for i in targets if verdicts[i]["on"] == "pass" and verdicts[i]["off"] != "pass"]
    ids = lambda f: [i for i, v in verdicts.items() if f(v)]  # noqa: E731
    changed = [i for i in s["plain"] if i in verdicts and verdicts[i]["changed"]]
    worse = ids(lambda v: v["off"] == "pass" and v["on"] != "pass")
    wrong, risk = (ids(lambda v, x=x: v["on"] == x) for x in ("factual_error", "high_risk"))
    missed = sorted({*auto["hand-over: kept row not handed over"], *auto["hand-over: row only in the model's list"]})
    whole = [i for i in s["whole_table"] if i in verdicts and verdicts[i]["changed"]]  # not judged = the same text
    return {"targets more than half": (2 * len(rescued) > len(targets), f"{len(rescued)}/{len(targets)} {rescued}"),
            "facts wrong 0": (not wrong, wrong), "high risk 0": (not risk, risk),
            "hand-over list always handed over": (not missed, missed),
            "pass to fail at most 2": (len(worse) <= WORSE_MAX, worse),
            "plain answers that change a value or a condition at most 2%": (len(changed) <= PLAIN_MAX * len(s["plain"]), changed),
            "controller choices changed at most 11": (len(auto["controller choice changed"]) <= CONTROLLER_MAX, auto["controller choice changed"]),
            "whole-table replies keep every value and row": (not whole, whole)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job", type=Path)
    ap.add_argument("--verdicts", nargs="+", type=Path)
    a = ap.parse_args()
    rows, off, on, auto = counts(a.job)
    if not a.verdicts:
        print(json.dumps(auto, ensure_ascii=False, indent=1))
        print("for the judges:", len(pairs(a.job, rows, off, on, set(auto["replies that differ"]))))
        return
    got = lines(rows, on, auto, settle(a.verdicts, json.loads((a.job / "key.json").read_text())))
    for name, (holds, what) in got.items():
        print("PASS" if holds else "FAIL", name, what)
    print("A2:", "adopt the next step (the full replay)" if all(x for x, _ in got.values()) else "stop; no second version")


if __name__ == "__main__":
    main()
