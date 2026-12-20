"""The comparison of the two controller prompts, on the CPU with a made-up model."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

import flow
import reason
from eval.fixround import controller
from eval.replay import reader
from eval.replay.test_reader import launcher

FACT = {"status": "answer", "reply": "RS-485 時為 500 公尺。", "claims": [{"text": "RS-485 時為 500 公尺。", "title": "T", "pages": [1, 1]}]}


def row(i, **change):
    return {"id": i, "set": "g5", "question": f"ZX-100 {i}", "stored": "finish", "ask": False, "h1": False, "fact": FACT} | change


ROWS = [*(row(i, ask=True) for i in controller.TARGETS), *(row(f"plain-{n}") for n in range(20)),
        row("handed", h1=True, stored=None), row("none", fact=dict(FACT, status="abstain")), row("broken")]


def model(fires, broken=()):
    """Answers ask_condition on the named questions when its schema has the choice, else finish."""
    def endpoint(messages, schema, url, name, template=None):
        assert (url, name, template) == ("http://llm", "served", {"enable_thinking": False})
        i = re.search(r"Question: ZX-100 (\S+)", messages[1]["content"])[1]
        new = "ask_condition" in schema["properties"]["next"]["enum"]
        assert new == (messages[0]["content"] == flow.PROMPT_V3.read_text("utf-8"))
        assert new or messages[0]["content"] == flow.PROMPT_V2.read_text("utf-8")
        assert i != "handed"
        if i in broken:
            raise OSError("down")
        return json.dumps({"reason": "r", "next": "ask_condition" if new and i in fires else "finish"})
    return endpoint


def session(tmp_path, monkeypatch, endpoint, deadline=None):
    monkeypatch.setattr(reason, "endpoint_llm", endpoint)
    controller.write(tmp_path / "in.jsonl", ROWS)
    monkeypatch.setattr(sys, "argv", ["controller", "run", "--input", str(tmp_path / "in.jsonl"), "--base-url", "http://llm", "--model",
                                      "served", "--deadline", str(deadline or int(time.time()) + 60), "--out", str(tmp_path / "out")])
    try:
        controller.main()
        failed = False
    except SystemExit:
        failed = True
    return controller.read(tmp_path / "out/matrix.jsonl"), json.loads((tmp_path / "out/summary.json").read_text())["ALL"], failed


def test_each_question_has_both_choices(tmp_path, monkeypatch):
    rows, total, failed = session(tmp_path, monkeypatch, model({*controller.TARGETS[:3], "plain-1", "none"}))
    assert [r["id"] for r in rows] == [r["id"] for r in ROWS] and not failed
    assert (total["total"], total["errors"], total["not_run"]) == (len(ROWS), 0, 0)
    by = {r["id"]: r for r in rows}
    assert (by["plain-1"]["old"]["next"], by["plain-1"]["new"]["next"]) == ("finish", "ask_condition")
    assert by["none"]["new"]["next"] == "finish"  # no fact answer
    assert by["handed"]["old"] is by["handed"]["new"] is None
    got = controller.report(rows)
    assert (got["targets_fired"], got["other_answered_fired"], got["other_answered"]) == (list(controller.TARGETS[:3]), ["plain-1"], 21)
    assert got["L5"] and got["h1_exits"] == 1


@pytest.mark.parametrize("fires", [controller.TARGETS[:2], [*controller.TARGETS, "plain-1", "plain-2", "plain-3"]])
def test_the_line_fails_below_three_targets_and_above_ten_percent(tmp_path, monkeypatch, fires):
    assert not controller.report(session(tmp_path, monkeypatch, model(fires))[0])["L5"]


def test_a_failed_call_is_counted_and_the_line_does_not_pass(tmp_path, monkeypatch):
    rows, total, failed = session(tmp_path, monkeypatch, model(controller.TARGETS, broken=["broken"]))
    assert failed and total["errors"] == 2
    got = controller.report(rows)
    assert got["failed_calls"] == ["broken"] and not got["L5"]


def test_nothing_is_asked_after_the_deadline(tmp_path, monkeypatch):
    rows, total, failed = session(tmp_path, monkeypatch, model([]), deadline=1)  # reader.run_group's last resort
    assert [r["id"] for r in rows] == ["handed"] and total["not_run"] == len(ROWS) - 1 and not failed


ARGS = ["--only", "v1", "--controller"]


def test_the_plan_is_v1s_with_the_controller_run():
    def plan(*args):
        return subprocess.check_output(["bash", "gpu_value.sh", "--dry-run", *args], text=True).splitlines()
    v1, got = plan("--only", "v1"), plan(*ARGS, "21:00", "60")
    assert "Taiwan 21:00 cap 60m" in got[0] and got[2:4] == v1[2:4] and len(got) == 5
    assert f"logs -> {reader.CONTROLLER_OUT} ;" in got[1] and "/gpu_job/fix-round/controller/ ;" in got[1]
    assert "eval.fixround.controller run" in got[4] and got[4].endswith("--out controller/v1/replay")


@pytest.mark.parametrize("args", [["--controller"], ["--only", "v2", "--controller"], [*ARGS, "--g3"]])
def test_it_takes_v1_only(args):
    assert subprocess.run(["bash", "gpu_value.sh", "--dry-run", *args], capture_output=True).returncode == 2


def test_the_launcher_does_not_fetch_over_finished_results(tmp_path):
    done = tmp_path / "gpu_job/fix-round/controller/DONE"
    done.parent.mkdir(parents=True)
    done.touch()
    result = launcher(tmp_path, *ARGS)
    assert result.returncode == 2 and "results exist" in result.stderr
    assert "shutdown" in (tmp_path / "sudo.log").read_text()


def test_the_host_hands_the_mode_to_the_reader(tmp_path):
    from eval.replay.test_reader import test_host_passes_the_group_to_the_reader as host
    host(tmp_path, ["v1", "--controller"])
    assert (tmp_path / "home/value/controller").is_dir() and "shutdown" in (tmp_path / "sudo.log").read_text()
