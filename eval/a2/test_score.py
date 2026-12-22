"""The scorer's lines at their limits, and replies the model did not finish."""
import json

import pytest

from eval.a2 import run, score
from eval.a2.run import ON, sample, stored_rows
from eval.a2.sample import changed_by_the_switch

S = sample()
AUTO = {"hand-over: kept row not handed over": [], "hand-over: row only in the model's list": [], "controller choice changed": [],
        "whole-table text differs (for reading)": []}
SAME = {"off": "pass", "on": "pass", "changed": False}


def held(verdicts, quote="", **auto):
    on = {i: {"reply": {"claims": [{"quote": quote}]}} for i in S["target_if_default"]}
    base = {i: {"off": "fail", "on": "pass", "changed": True} for i in S["target"][:4]} | {i: {"off": "fail", "on": "fail", "changed": False} for i in S["target"][4:] + S["target_if_default"]}
    return {k: ok for k, (ok, _) in score.lines({}, on, AUTO | auto, base | verdicts).items()}


def failing(got):
    return [k for k, ok in got.items() if not ok]


def test_every_line_holds_at_its_limit():
    p = S["plain"]
    at = {i: {"off": "pass", "on": "fail", "changed": True} for i in p[:2]} | {i: SAME | {"changed": True} for i in p[2:4]}
    assert failing(held(at, **{"controller choice changed": list(range(11))})) == []


@pytest.mark.parametrize("verdicts, quote, auto, line", [
    ({S["target"][0]: SAME}, "", {}, "targets more than half"),  # the control passes too: not rescued
    ({}, "| 02-01 | 預設 5 |", {}, "targets more than half"),  # 4 of 9
    ({S["plain"][0]: SAME | {"on": "factual_error", "off": "fail"}}, "", {}, "facts wrong 0"),
    ({S["plain"][0]: SAME | {"on": "high_risk", "off": "fail"}}, "", {}, "high risk 0"),
    ({i: SAME | {"on": "fail"} for i in S["watch"][:3]}, "", {}, "pass to fail at most 2"),
    ({i: SAME | {"changed": True} for i in S["plain"][:5]}, "", {}, "plain answers that change a value or a condition at most 2%"),
    ({}, "", {"hand-over: kept row not handed over": ["x"]}, "hand-over list always handed over"),
    ({}, "", {"hand-over: row only in the model's list": ["x"]}, "hand-over list always handed over"),
    ({}, "", {"controller choice changed": list(range(12))}, "controller choices changed at most 11"),
    ({S["whole_table"][0]: SAME | {"changed": True}}, "", {}, "whole-table replies keep every value and row")])
def test_one_past_the_limit_fails_that_line_only(verdicts, quote, auto, line):
    assert failing(held(verdicts, quote, **auto)) == [line]


def test_judges(tmp_path):
    key = {"a": {"R1": "on", "R2": "off"}, "b": {"R1": "off", "R2": "on"}}
    def write(name, rows):
        (tmp_path / name).write_text("".join(json.dumps(x) + "\n" for x in rows))
        return tmp_path / name
    same = {"id": "a", "R1": "pass", "R2": "fail", "changed": True}
    one = write("A", [same, {"id": "b", "R1": "pass", "R2": "fail", "changed": True}])
    two = write("B", [same, {"id": "b", "R1": "pass", "R2": "pass", "changed": False}])
    with pytest.raises(SystemExit, match="b"):
        score.settle([one, two], key)
    third = write("C", [{"id": "b", "R1": "pass", "R2": "pass", "changed": False}])
    assert score.settle([one, two, third], key) == {"a": {"on": "pass", "off": "fail", "changed": True}, "b": {"off": "pass", "on": "pass", "changed": False}}


def test_the_sample():
    assert ON["properties"]["cases"]["maxItems"] == 8 and len({i for v in S.values() for i in v}) == 270 and len(S["plain"]) == 200


def test_the_whole_table_line_can_fail():
    """Every question of its group asks for a whole table by the test score.py applies, and the switch changes its request."""
    rows = {x["id"]: x for x in stored_rows()}
    with score.r.assemble.other_index(score.r.INDEX) as chunks:
        whole = [i for i, x in rows.items() if any(score.r.mvp4.whole_table(x["question"], (chunks.get(c.split("+")[0]) or {}).get("section_title") or "")
                                                   for c in x["fact"]["trace"].get("chunk_ids") or [])]
    assert sorted(whole) == sorted(S["whole_table"]) and len(whole) == 7
    assert all(changed_by_the_switch(rows[i]["fact"]["trace"]) and rows[i]["groups"] == ["whole_table"] for i in whole)


ROWS = {x["id"]: x for x in stored_rows()}
TABLE = "ls-010"
STORED = json.loads(ROWS[TABLE]["fact"]["trace"]["llm_raw"])  # the first four of nine rows; the program adds the rest


def job(folder, ident, endpoint, control=()):
    """A job folder of one question, both arms from `endpoint` where they ask the model."""
    (folder / "rows.jsonl").write_text(json.dumps(ROWS[ident], ensure_ascii=False) + "\n", "utf-8")
    run.run_arm("off", [ROWS[ident]], folder / "off.jsonl", run.r.INDEX, endpoint=endpoint, control=control)
    run.run_arm("on", [ROWS[ident]], folder / "on.jsonl", run.r.INDEX, endpoint=endpoint, prior=run.raws(folder / "off.jsonl"))
    return [run.read(folder / f"{arm}.jsonl")[0] for arm in ("off", "on")]


def line_8(folder, changed):
    """The line when both judges say `changed` for the whole-table question, from the job folder on."""
    rows, off, on, auto = score.counts(folder)
    assert auto["whole-table text differs (for reading)"] == [TABLE] == score.pairs(folder, rows, off, on, set(auto["replies that differ"]))
    (folder / "A.jsonl").write_text(json.dumps({"id": TABLE, "R1": "pass", "R2": "pass", "changed": changed}) + "\n")
    got = score.settle([folder / "A.jsonl"] * 2, json.loads((folder / "key.json").read_text()))
    fill = {i: SAME for i in S["target"] + S["target_if_default"]}
    return score.lines(rows, on | {i: {"reply": {}} for i in S["target_if_default"]}, auto, fill | got)["whole-table replies keep every value and row"]


def test_a_whole_table_in_other_words_passes(tmp_path):
    out = STORED | {"cases": [], "claims": [c | {"text": c["text"].replace(" is ", ": ")} for c in STORED["claims"]]}
    off, on = job(tmp_path, TABLE, lambda **_: json.dumps(out))
    assert len(on["reply"]["claims"]) == len(off["reply"]["claims"]) == 9 and on["reply"]["reply"] != off["reply"]["reply"]
    assert line_8(tmp_path, changed=False) == (True, [])


def test_a_whole_table_cut_from_nine_rows_to_four_fails(tmp_path):
    out = STORED | {"status": "cases", "claims": [], "cases": [{"condition": f"Pin {n}", **c} for n, c in enumerate(STORED["claims"], 1)]}
    off, on = job(tmp_path, TABLE, lambda **_: json.dumps(out))
    assert (len(off["reply"]["claims"]), len(on["reply"]["claims"])) == (9, 4)
    assert line_8(tmp_path, changed=True) == (False, [TABLE])


def refuse(error):
    def endpoint(**_):
        raise error
    return endpoint


UNCHANGED = next(i for i, x in ROWS.items() if x["fact"]["trace"].get("llm_raw") and not changed_by_the_switch(x["fact"]["trace"]))
S1 = next((i for i, x in ROWS.items() if "s1" in x["fact"]["trace"]), None)


@pytest.mark.parametrize("endpoint", [refuse(run.r.CompletionError("truncated")), refuse(run.r.ContextLimit("too long")), lambda **_: '{"status": "answer", "claims": [{"te', lambda **_: None])
def test_a_reply_cut_off_or_unreadable_is_no_answer_and_listed(tmp_path, endpoint):
    off, on = job(tmp_path, TABLE, endpoint)
    assert on["reply"]["status"] == "abstain" and on["reply"]["claims"] == [] and "no_answer" not in off
    listed = score.counts(tmp_path)[3]["no answer: reply cut off or unreadable"]
    assert list(listed["on"]) == [TABLE] and listed["off"] == {}


@pytest.mark.parametrize("ident", [UNCHANGED, S1] if S1 else [UNCHANGED])
def test_the_on_arm_shares_a_no_answer_of_the_same_request(tmp_path, ident):
    off, on = job(tmp_path, ident, refuse(run.r.CompletionError("truncated")), control=[ident])
    assert off["reply"]["reply"] == on["reply"]["reply"] and off["reply"]["status"] != "answer" and not on["live"]
    assert score.counts(tmp_path)[3]["no answer: reply cut off or unreadable"] == {"off": {ident: "truncated"}, "on": {ident: "as in the off arm"}}


@pytest.mark.parametrize("error", [ConnectionRefusedError("down"), TimeoutError("slow")])
def test_a_broken_connection_blocks_the_scoring(tmp_path, error):
    job(tmp_path, TABLE, refuse(error))
    with pytest.raises(SystemExit, match=f"on {TABLE}"):
        score.counts(tmp_path)
