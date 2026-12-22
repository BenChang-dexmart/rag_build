"""The scorer's lines at their limits, and the job's promise not to touch the host's power."""
import json
import re
from pathlib import Path

import pytest

from eval.a2 import score
from eval.a2.run import ON, sample, stored_rows
from eval.a2.sample import changed_by_the_switch

S = sample()
AUTO = {"hand-over: kept row not handed over": [], "controller choice changed": [], "whole-table reply changed": []}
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
    ({}, "", {"controller choice changed": list(range(12))}, "controller choices changed at most 11"),
    ({}, "", {"whole-table reply changed": ["x"]}, "whole-table replies unchanged")])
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


def test_the_job_leaves_the_host_as_it_is():
    code = "\n".join(x for x in Path("gpu_a2.sh").read_text("utf-8").splitlines() if not x.lstrip().startswith("#"))
    assert not re.search(r"shutdown|poweroff|reboot|halt\b|on-active|aws|gpu_up", code)
    assert ON["properties"]["cases"]["maxItems"] == 8 and len({i for v in S.values() for i in v}) == 270 and len(S["plain"]) == 200


def test_the_whole_table_line_can_fail():
    """Every question of its group asks for a whole table by the test score.py applies, and the switch changes its request."""
    rows = {x["id"]: x for x in stored_rows()}
    with score.r.assemble.other_index(score.r.INDEX) as chunks:
        whole = [i for i, x in rows.items() if any(score.r.mvp4.whole_table(x["question"], (chunks.get(c.split("+")[0]) or {}).get("section_title") or "")
                                                   for c in x["fact"]["trace"].get("chunk_ids") or [])]
    assert sorted(whole) == sorted(S["whole_table"]) and len(whole) == 7
    assert all(changed_by_the_switch(rows[i]["fact"]["trace"]) and rows[i]["groups"] == ["whole_table"] for i in whole)
