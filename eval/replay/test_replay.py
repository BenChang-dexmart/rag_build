import json
from unittest.mock import MagicMock, Mock

import pytest

from eval.replay import replay


def sample():
    chunks = {k: dict(chunk_id=k, text=k, doc_id="ev-um", title="Manual", pages=[1, 1])
              for k in ("alpha", "beta", "unused")}
    trace = dict(route=["ev"], gate=None, searched=None, chunk_ids=["beta", "alpha"],
                 status="answer", dropped=[], llm_raw="old")
    row = dict(id="fixture", set="sample", step="flow", phase=8, fact=dict(trace=trace, model="old"),
               reply=dict(flow=dict(next="finish", reason="")), wall_s=1, llm_calls=2, at="")
    return row, chunks


@pytest.mark.parametrize("think", ["on", "off"])
def test_reader(think):
    row, chunks = sample()
    raw = '{"status":"insufficient","claims":[]}'
    fake = Mock(return_value=raw)
    result = replay.run_row(row, "test", chunks, fake, "reader", think, 432)
    args = fake.call_args.kwargs
    assert args["messages"] == replay.mvp4.messages("test", [chunks["beta"], chunks["alpha"]])
    assert args["extra_body"] == {"chat_template_kwargs": {"enable_thinking": think == "on"}}
    assert args["max_tokens"] == 432
    assert result.keys() == row.keys() | {"replay_model", "think", "prompt_sha256"}
    assert len(result["prompt_sha256"]) == 64
    assert result["fact"]["trace"]["llm_raw"] == raw
    assert result["reply"]["reply"] == result["fact"]["reply"]
    assert result["llm_calls"] == 1


def test_missing():
    row, chunks = sample()
    del chunks["alpha"]
    fake = Mock()
    assert replay.run_row(row, "test", chunks, fake, "reader", "off")["missing"] == ["alpha"]
    fake.assert_not_called()


def test_wire(monkeypatch):
    fake = MagicMock()
    fake.return_value.__enter__.return_value.read.return_value = b'{"choices":[{"message":{"content":"ok"}}]}'
    monkeypatch.setattr(replay.urllib.request, "urlopen", fake)
    extra = {"chat_template_kwargs": {"enable_thinking": False}}
    assert replay.complete("http://fake/v1", extra_body=extra, model="test") == "ok"
    req = fake.call_args.args[0]
    assert req.full_url == "http://fake/v1/chat/completions"
    assert json.loads(req.data) == dict(extra, model="test")


def test_dry_rebuild_and_strict_evidence():
    row, chunks = sample()
    row["fact"]["trace"]["searched"] = ["unused"]
    row["fact"]["trace"]["gate"] = "protocol"
    row["fact"]["trace"]["llm_raw"] = '{"status":"insufficient","claims":[]}'
    row["fact"]["trace"]["route"] = ["omx"]
    result = replay.run_row(row, "test", chunks, None, "archive", "off")
    assert result["llm_calls"] == 0
    assert result["fact"]["trace"] == dict(row["fact"]["trace"], status="abstain")
    assert result["reply"]["reply"] != "old"


def test_ids(tmp_path):
    path = tmp_path / "ids"
    path.write_text("one\ntwo\n")
    assert replay.parse_ids(str(path)) == replay.parse_ids("one,two") == {"one", "two"}


def test_s1_uses_run2_claim_text():
    groups = {"group": [{"text": "12", "quote": "13"}]}
    assert replay.run2_values("", groups, []) == {"group": replay.infer_scope.s1_tokens("12")}


def test_widen_reads_next_chunk_once():
    row, chunks = sample()
    first, second = "manual:s01:c01", "manual:s01:c02"
    for cid, text in [(first, "intro"), (second, "table")]:
        chunks[cid] = dict(chunks["alpha"], chunk_id=cid, text=text, n_chars=len(text))
    fake = Mock(return_value='{"status":"insufficient","claims":[]}')
    for ids, expected in [([first], [first+"+"+second]), ([first, second], [first, second])]:
        row["fact"]["trace"]["chunk_ids"] = ids
        result = replay.run_row(row, "test", chunks, fake, "reader", "off", 2000)
        assert result["fact"]["trace"]["chunk_ids"] == ids
        passages = [replay.mvp4.passage(cid, chunks) for cid in expected]
        assert fake.call_args.kwargs["messages"] == replay.mvp4.messages("test", passages)


def test_think_required(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr("sys.argv", ["replay", "--matrix", "input", "--out", str(tmp_path), "--dry-check"])
    with pytest.raises(SystemExit) as exc:
        replay.main()
    assert exc.value.code == 2
    assert "--think" in capsys.readouterr().err


@pytest.mark.parametrize("s1", [False, True])
@pytest.mark.parametrize("custom", [False, True])
def test_token_budgets(s1, custom):
    row, chunks = sample()
    if s1:
        row["fact"]["trace"].update(searched=[], s1={"searched_groups": []})
    fake = Mock(return_value='{"status":"insufficient","claims":[]}')
    budgets = {"fact_max_tokens": 123, "s1_max_tokens": 456} if custom else {}
    replay.run_row(row, "test", chunks, fake, "reader", "off", **budgets)
    assert fake.call_args.kwargs["max_tokens"] == ((123, 456) if custom else (3500, 4000))[s1]
