from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).with_name("verdict_cache.py")
ROOT = SCRIPT.parents[1]


def dump_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def invoke(*args: str | Path) -> str:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *(str(arg) for arg in args)],
        check=True,
        text=True,
        capture_output=True,
    )
    return result.stdout


def run_key(row: dict) -> str:
    return hashlib.sha256((row["id"] + "\n" + row["reply"]).encode("utf-8")).hexdigest()


def test_carry_reuses_exact_reply_and_lists_changed_ids(tmp_path: Path) -> None:
    previous_run = tmp_path / "previous.jsonl"
    new_run = tmp_path / "new.jsonl"
    previous_verdict = tmp_path / "previous.verdict.jsonl"
    carried_path = tmp_path / "carried.jsonl"
    todo_path = tmp_path / "todo.ids"
    dump_jsonl(previous_run, [{"id": "same", "reply": "unchanged\nreply"}, {"id": "changed", "reply": "old"}])
    dump_jsonl(new_run, [{"id": "same", "reply": "unchanged\nreply"}, {"id": "changed", "reply": "new"}])
    dump_jsonl(previous_verdict, [
        {"id": "same", "pass": True, "factual_error": False, "verdict": "correct"},
        {"id": "changed", "pass": False, "factual_error": True, "verdict": "wrong"},
    ])

    output = invoke(
        "carry", "--run", new_run, "--prev", previous_run,
        "--prev-verdict", previous_verdict, "--out", carried_path, "--todo", todo_path,
        "--second-todo", tmp_path / "second.ids",
    )

    carried = load_jsonl(carried_path)
    assert len(carried) == 1
    assert carried[0]["id"] == "same"
    assert carried[0]["pass"] is True
    assert carried[0]["carried"] is True
    assert carried[0]["reply_key"] == run_key({"id": "same", "reply": "unchanged\nreply"})
    assert todo_path.read_text(encoding="utf-8") == "changed\n"
    assert "carried: 1" in output
    assert "to judge: 1" in output


def test_carry_sends_ids_without_previous_verdict_to_judge(tmp_path: Path) -> None:
    previous_run = tmp_path / "previous.jsonl"
    new_run = tmp_path / "new.jsonl"
    previous_verdict = tmp_path / "previous.verdict.jsonl"
    carried_path = tmp_path / "carried.jsonl"
    todo_path = tmp_path / "todo.ids"
    dump_jsonl(previous_run, [{"id": "unjudged", "reply": "same"}])
    dump_jsonl(new_run, [{"id": "unjudged", "reply": "same"}])
    dump_jsonl(previous_verdict, [])

    invoke(
        "carry", "--run", new_run, "--prev", previous_run,
        "--prev-verdict", previous_verdict, "--out", carried_path, "--todo", todo_path,
        "--second-todo", tmp_path / "second.ids",
    )

    assert load_jsonl(carried_path) == []
    assert todo_path.read_text(encoding="utf-8") == "unjudged\n"


def test_merge_confirms_only_two_fe_votes_and_lists_pending(tmp_path: Path) -> None:
    carried_path = tmp_path / "carried.jsonl"
    judged_path = tmp_path / "judged.jsonl"
    second_path = tmp_path / "second.jsonl"
    final_path = tmp_path / "final.jsonl"
    run_path = tmp_path / "run.jsonl"
    questions_path = tmp_path / "questions.jsonl"
    dump_jsonl(carried_path, [{"id": "carried", "pass": True, "factual_error": False, "carried": True}])
    dump_jsonl(judged_path, [
        {"id": "confirmed", "pass": False, "verdict": "correct", "factual_error": True},
        {"id": "disputed", "pass": True, "verdict": "correct", "factual_error": False},
        {"id": "single", "pass": False, "verdict": "wrong", "factual_error": True},
        {"id": "clean", "pass": True, "verdict": "correct", "factual_error": False},
    ])
    dump_jsonl(second_path, [
        {"id": "confirmed", "pass": False, "verdict": "wrong", "factual_error": True},
        {"id": "disputed", "pass": True, "verdict": "correct", "factual_error": True},
        {"id": "clean", "pass": True, "verdict": "correct", "factual_error": False},
    ])

    output = invoke("merge", "--carried", carried_path, "--judged", judged_path, "--second", second_path, "--out", final_path)
    rows = {row["id"]: row for row in load_jsonl(final_path)}

    assert rows["confirmed"]["factual_error"] is True
    assert rows["confirmed"]["fe_pending"] is False
    assert rows["disputed"]["factual_error"] is False
    assert rows["disputed"]["fe_pending"] is True
    assert rows["single"]["factual_error"] is False
    assert rows["single"]["fe_pending"] is True
    assert rows["single"]["pass"] is False  # the primary judge's pass decision is preserved
    assert rows["clean"]["factual_error"] is False
    assert rows["clean"]["fe_pending"] is False
    assert rows["carried"]["carried"] is True
    assert "confirmed factual errors: 1 [confirmed]" in output
    assert "factual errors pending: 2 [disputed, single]" in output

    ids = list(rows)
    dump_jsonl(run_path, [{"id": question_id, "reply": f"reply {question_id}"} for question_id in ids])
    dump_jsonl(questions_path, [{"id": question_id, "type": "reasoning"} for question_id in ids])
    report_output = invoke("report", "--verdict", final_path, "--run", run_path, "--questions", questions_path)
    assert "factual errors confirmed: 1 [confirmed]" in report_output
    assert "factual errors pending: 2 [disputed, single]" in report_output


def test_merge_with_only_non_error_primary_has_no_pending_fe(tmp_path: Path) -> None:
    carried_path = tmp_path / "carried.jsonl"
    judged_path = tmp_path / "judged.jsonl"
    final_path = tmp_path / "final.jsonl"
    dump_jsonl(carried_path, [])
    dump_jsonl(judged_path, [{"id": "ok", "pass": True, "verdict": "correct", "factual_error": False}])

    invoke("merge", "--carried", carried_path, "--judged", judged_path, "--out", final_path)
    row = load_jsonl(final_path)[0]
    assert row["factual_error"] is False
    assert row["fe_pending"] is False


def test_report_uses_30_item_noise_band_and_shows_reply_change(tmp_path: Path) -> None:
    run_path = tmp_path / "run.jsonl"
    base_run_path = tmp_path / "base-run.jsonl"
    verdict_path = tmp_path / "final.verdict.jsonl"
    base_verdict_path = tmp_path / "base.verdict.jsonl"
    questions_path = tmp_path / "questions.jsonl"

    base_run = [{"id": f"q-{i:02}", "reply": f"base {i}"} for i in range(30)]
    current_run = [dict(row) for row in base_run]
    current_run[0]["reply"] = "changed reply"
    base_verdict = [{"id": row["id"], "pass": i >= 2, "verdict": "correct" if i >= 2 else "wrong", "factual_error": False}
                    for i, row in enumerate(base_run)]
    current_verdict = [dict(row) for row in base_verdict]
    for i in (0, 1):
        current_verdict[i]["pass"] = True
        current_verdict[i]["verdict"] = "correct"
        current_verdict[i]["carried"] = False if i == 0 else True
    questions = [{"id": row["id"], "type": "reasoning"} for row in base_run]
    dump_jsonl(base_run_path, base_run)
    dump_jsonl(run_path, current_run)
    dump_jsonl(base_verdict_path, base_verdict)
    dump_jsonl(verdict_path, current_verdict)
    dump_jsonl(questions_path, questions)

    output = invoke(
        "report", "--verdict", verdict_path, "--run", run_path, "--base", base_verdict_path,
        "--base-run", base_run_path, "--questions", questions_path,
    )

    assert "30-item set pass): 28/30 -> 30/30 (diff +2); no change (noise band ±2)" in output
    assert "q-00 [reasoning]" in output and "reply_changed=true" in output
    assert "q-01 [reasoning]" in output and "reply_changed=false" in output


def test_report_ai_dev_reasoning_26_uses_one_item_noise_band(tmp_path: Path) -> None:
    run_path = tmp_path / "run.jsonl"
    verdict_path = tmp_path / "final.jsonl"
    base_path = tmp_path / "base.jsonl"
    questions_path = tmp_path / "questions.jsonl"
    runs = [{"id": f"rd-{i:03}", "reply": f"reply {i}"} for i in range(26)]
    base = [{"id": row["id"], "pass": i < 12, "verdict": "correct" if i < 12 else "wrong", "factual_error": False}
            for i, row in enumerate(runs)]
    current = [dict(row) for row in base]
    current[25]["pass"] = True
    current[25]["verdict"] = "correct"
    questions = [{"id": row["id"], "type": "reasoning"} for row in runs]
    dump_jsonl(run_path, runs)
    dump_jsonl(verdict_path, current)
    dump_jsonl(base_path, base)
    dump_jsonl(questions_path, questions)

    output = invoke("report", "--verdict", verdict_path, "--run", run_path, "--base", base_path, "--questions", questions_path)
    assert "ai_dev reasoning pass): 12/26 -> 13/26 (diff +1); no change (noise band ±1)" in output


def test_report_reads_type_counts_from_adjacent_summary(tmp_path: Path) -> None:
    run_path = tmp_path / "run.jsonl"
    verdict_path = tmp_path / "final.jsonl"
    dump_jsonl(run_path, [{"id": "s1", "reply": "one"}, {"id": "s2", "reply": "two"}])
    dump_jsonl(verdict_path, [
        {"id": "s1", "pass": True, "verdict": "correct", "factual_error": False},
        {"id": "s2", "pass": False, "verdict": "wrong", "factual_error": False},
    ])
    summary_path = Path(str(run_path) + ".summary.json")
    summary_path.write_text(json.dumps({
        "by_type": {"selection": {"n": 1}, "sizing": {"n": 1}},
        "per_question": [{"id": "s1", "type": "selection"}, {"id": "s2", "type": "sizing"}],
    }), encoding="utf-8")

    output = invoke("report", "--verdict", verdict_path, "--run", run_path)
    assert f"by_type (summary: {summary_path}):" in output
    assert "selection: judged pass: 1/1; n=1" in output
    assert "sizing: judged pass: 0/1; n=1" in output


def test_report_ignores_folder_summary_json(tmp_path: Path) -> None:
    run_path = tmp_path / "run.jsonl"
    verdict_path = tmp_path / "final.jsonl"
    dump_jsonl(run_path, [{"id": "s1", "reply": "one"}])
    dump_jsonl(verdict_path, [{"id": "s1", "pass": True, "verdict": "correct", "factual_error": False}])
    # A folder-level summary.json belongs to some other run; it must not be used.
    (tmp_path / "summary.json").write_text(json.dumps({
        "by_type": {"selection": {"n": 99, "answered": 98}},
        "per_question": [{"id": "s1", "type": "selection"}],
    }), encoding="utf-8")

    output = invoke("report", "--verdict", verdict_path, "--run", run_path)
    assert "by_type: no summary" in output
    assert "selection" not in output
    assert "n=99" not in output
    assert "pass: 1/1 judged" in output


def write_legacy_fe_fixture(tmp_path: Path) -> dict[str, Path]:
    """Previous run judged by one judge: two FE rows without fe_pending."""
    paths = {name: tmp_path / name for name in (
        "previous.jsonl", "new.jsonl", "previous.verdict.jsonl", "carried.jsonl", "todo.ids", "second.ids",
    )}
    dump_jsonl(paths["previous.jsonl"], [
        {"id": "fe-a", "reply": "same a"},
        {"id": "fe-b", "reply": "same b"},
        {"id": "ok", "reply": "same ok"},
        {"id": "new-fe", "reply": "old"},
        {"id": "new-ok", "reply": "old"},
    ])
    dump_jsonl(paths["new.jsonl"], [
        {"id": "fe-a", "reply": "same a"},
        {"id": "fe-b", "reply": "same b"},
        {"id": "ok", "reply": "same ok"},
        {"id": "new-fe", "reply": "changed"},
        {"id": "new-ok", "reply": "changed"},
    ])
    dump_jsonl(paths["previous.verdict.jsonl"], [
        {"id": "fe-a", "pass": False, "verdict": "wrong", "factual_error": True},
        {"id": "fe-b", "pass": False, "verdict": "partial", "factual_error": True},
        {"id": "ok", "pass": True, "verdict": "correct", "factual_error": False},
        {"id": "new-fe", "pass": True, "verdict": "correct", "factual_error": False},
        {"id": "new-ok", "pass": True, "verdict": "correct", "factual_error": False},
    ])
    return paths


def run_carry(paths: dict[str, Path]) -> str:
    return invoke(
        "carry", "--run", paths["new.jsonl"], "--prev", paths["previous.jsonl"],
        "--prev-verdict", paths["previous.verdict.jsonl"], "--out", paths["carried.jsonl"],
        "--todo", paths["todo.ids"], "--second-todo", paths["second.ids"],
    )


def test_carried_single_judge_fe_is_never_confirmed_and_is_pending(tmp_path: Path) -> None:
    paths = write_legacy_fe_fixture(tmp_path)
    output = run_carry(paths)

    carried = {row["id"]: row for row in load_jsonl(paths["carried.jsonl"])}
    for question_id in ("fe-a", "fe-b"):
        assert carried[question_id]["factual_error"] is False
        assert carried[question_id]["fe_pending"] is True
        assert carried[question_id]["pass"] is False  # judge's pass decision kept
    assert carried["ok"]["fe_pending"] is False
    assert paths["second.ids"].read_text(encoding="utf-8") == "fe-a\nfe-b\n"
    assert paths["todo.ids"].read_text(encoding="utf-8") == "new-fe\nnew-ok\n"
    assert "carried FE pending second judgement: 2 [fe-a, fe-b]" in output

    judged = tmp_path / "judged.jsonl"
    final = tmp_path / "final.jsonl"
    dump_jsonl(judged, [
        {"id": "new-fe", "pass": False, "verdict": "wrong", "factual_error": True},
        {"id": "new-ok", "pass": True, "verdict": "correct", "factual_error": False},
    ])
    merged = invoke("merge", "--carried", paths["carried.jsonl"], "--judged", judged, "--out", final)
    assert "confirmed factual errors: 0 []" in merged
    assert "factual errors pending: 3 [fe-a, fe-b, new-fe]" in merged

    report = invoke("report", "--verdict", final, "--run", paths["new.jsonl"])
    assert "factual errors confirmed: 0 []" in report
    assert "factual errors pending: 3 [fe-a, fe-b, new-fe]" in report

    # Reporting straight off a legacy single-judge verdict file never confirms either.
    legacy = invoke("report", "--verdict", paths["previous.verdict.jsonl"], "--run", paths["previous.jsonl"])
    assert "factual errors confirmed: 0 []" in legacy
    assert "factual errors pending: 2 [fe-a, fe-b]" in legacy


def test_merge_normalises_legacy_rows_in_an_old_carried_file(tmp_path: Path) -> None:
    carried = tmp_path / "carried.jsonl"
    judged = tmp_path / "judged.jsonl"
    final = tmp_path / "final.jsonl"
    second_todo = tmp_path / "second.ids"
    dump_jsonl(carried, [{"id": "old", "pass": False, "factual_error": True, "carried": True}])
    dump_jsonl(judged, [])

    output = invoke("merge", "--carried", carried, "--judged", judged, "--out", final, "--second-todo", second_todo)
    row = load_jsonl(final)[0]
    assert row["factual_error"] is False and row["fe_pending"] is True
    assert "confirmed factual errors: 0 []" in output
    assert second_todo.read_text(encoding="utf-8") == "old\n"


def test_pending_fe_full_path_second_judgement_confirms_or_clears(tmp_path: Path) -> None:
    paths = write_legacy_fe_fixture(tmp_path)
    run_carry(paths)

    judged = tmp_path / "judged.jsonl"
    first_final = tmp_path / "first.final.jsonl"
    full_second_todo = tmp_path / "second.full.ids"
    dump_jsonl(judged, [
        {"id": "new-fe", "pass": False, "verdict": "wrong", "factual_error": True},
        {"id": "new-ok", "pass": True, "verdict": "correct", "factual_error": False},
    ])
    # First judge: merge without --second lists every id needing a second judgement.
    invoke("merge", "--carried", paths["carried.jsonl"], "--judged", judged,
           "--out", first_final, "--second-todo", full_second_todo)
    assert full_second_todo.read_text(encoding="utf-8") == "fe-a\nfe-b\nnew-fe\n"

    # Fresh second judge sees only those ids; it confirms fe-a and new-fe, clears fe-b.
    second = tmp_path / "second.jsonl"
    dump_jsonl(second, [
        {"id": "fe-a", "factual_error": True, "fe_type": "manual_fact"},
        {"id": "fe-b", "factual_error": False, "fe_type": "none"},
        {"id": "new-fe", "factual_error": True, "fe_type": "model_mapping"},
    ])
    final = tmp_path / "final.jsonl"
    after_second = tmp_path / "second.after.ids"
    output = invoke("merge", "--carried", paths["carried.jsonl"], "--judged", judged, "--second", second,
                    "--out", final, "--second-todo", after_second)
    rows = {row["id"]: row for row in load_jsonl(final)}
    assert rows["fe-a"]["factual_error"] is True and rows["fe-a"]["fe_pending"] is False
    assert rows["fe-b"]["factual_error"] is False and rows["fe-b"]["fe_pending"] is False
    assert rows["new-fe"]["factual_error"] is True and rows["new-fe"]["fe_pending"] is False
    assert rows["fe-b"]["pass"] is False  # clearing the FE does not rewrite the pass decision
    assert "confirmed factual errors: 2 [fe-a, new-fe]" in output
    assert "factual errors pending: 0 []" in output
    assert after_second.read_text(encoding="utf-8") == ""

    report = invoke("report", "--verdict", final, "--run", paths["new.jsonl"])
    assert "factual errors confirmed: 2 [fe-a, new-fe]" in report
    assert "factual errors pending: 0 []" in report

    # A resolved row carried into the next run stays resolved (fe_pending key present).
    next_prev_verdict = tmp_path / "next.prev.verdict.jsonl"
    dump_jsonl(next_prev_verdict, list(rows.values()))
    next_second = tmp_path / "next.second.ids"
    invoke(
        "carry", "--run", paths["new.jsonl"], "--prev", paths["new.jsonl"], "--prev-verdict", next_prev_verdict,
        "--out", tmp_path / "next.carried.jsonl", "--todo", tmp_path / "next.todo.ids", "--second-todo", next_second,
    )
    assert next_second.read_text(encoding="utf-8") == ""
    next_carried = {row["id"]: row for row in load_jsonl(tmp_path / "next.carried.jsonl")}
    assert next_carried["fe-a"]["factual_error"] is True


def test_merge_second_rejects_unknown_or_non_pending_carried_ids(tmp_path: Path) -> None:
    paths = write_legacy_fe_fixture(tmp_path)
    run_carry(paths)
    judged = tmp_path / "judged.jsonl"
    dump_jsonl(judged, [])
    for bad_id, message in (("nowhere", "absent from carried and judged"), ("ok", "carried without a pending FE")):
        second = tmp_path / f"second-{bad_id}.jsonl"
        dump_jsonl(second, [{"id": bad_id, "factual_error": True}])
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "merge", "--carried", str(paths["carried.jsonl"]), "--judged", str(judged),
             "--second", str(second), "--out", str(tmp_path / "final.jsonl")],
            text=True, capture_output=True,
        )
        assert result.returncode != 0
        assert message in result.stderr


def run_merge(*args: str | Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "merge", *(str(arg) for arg in args)],
        text=True, capture_output=True,
    )


@pytest.mark.parametrize("target", ["fe-a", "new-fe"])  # fe-a: pending carried row; new-fe: newly judged FE
@pytest.mark.parametrize("extra", [{}, {"fe": True}], ids=["id-only", "wrong-key-fe"])
def test_merge_second_row_without_factual_error_is_rejected(tmp_path: Path, target: str, extra: dict) -> None:
    paths = write_legacy_fe_fixture(tmp_path)
    run_carry(paths)
    judged = tmp_path / "judged.jsonl"
    second = tmp_path / "second.jsonl"
    final = tmp_path / "final.jsonl"
    dump_jsonl(judged, [{"id": "new-fe", "pass": False, "verdict": "wrong", "factual_error": True}])
    dump_jsonl(second, [{"id": target, **extra}])

    result = run_merge("--carried", paths["carried.jsonl"], "--judged", judged, "--second", second, "--out", final)
    assert result.returncode != 0
    assert f"'{target}'" in result.stderr
    assert str(second) in result.stderr
    assert "'factual_error'" in result.stderr
    assert not final.exists()  # nothing is written, so a pending FE is never silently cleared


def test_merge_judged_row_without_factual_error_is_rejected(tmp_path: Path) -> None:
    carried = tmp_path / "carried.jsonl"
    judged = tmp_path / "judged.jsonl"
    final = tmp_path / "final.jsonl"
    dump_jsonl(carried, [])
    dump_jsonl(judged, [{"id": "no-fe", "pass": True, "verdict": "correct"}])

    result = run_merge("--carried", carried, "--judged", judged, "--out", final)
    assert result.returncode != 0
    assert "'no-fe'" in result.stderr
    assert str(judged) in result.stderr
    assert "'factual_error'" in result.stderr
    assert not final.exists()


def test_judged_fe_cleared_by_second_judge_is_not_confirmed(tmp_path: Path) -> None:
    carried = tmp_path / "carried.jsonl"
    judged = tmp_path / "judged.jsonl"
    second = tmp_path / "second.jsonl"
    final = tmp_path / "final.jsonl"
    second_todo = tmp_path / "second.ids"
    dump_jsonl(carried, [])
    dump_jsonl(judged, [{"id": "new-fe", "pass": False, "verdict": "wrong", "factual_error": True}])
    dump_jsonl(second, [{"id": "new-fe", "factual_error": False, "fe_type": "none"}])

    output = invoke("merge", "--carried", carried, "--judged", judged, "--second", second,
                    "--out", final, "--second-todo", second_todo)
    row = load_jsonl(final)[0]
    assert row["factual_error"] is False
    assert row["fe_pending"] is False
    assert row["fe_second_judged"] is True
    assert row["pass"] is False  # the primary judge's pass decision is preserved
    assert "confirmed factual errors: 0 []" in output
    assert "factual errors pending: 0 []" in output
    assert second_todo.read_text(encoding="utf-8") == ""


def test_report_no_band_counts_every_change(tmp_path: Path) -> None:
    run_path = tmp_path / "run.jsonl"
    verdict_path = tmp_path / "final.jsonl"
    base_path = tmp_path / "base.jsonl"
    runs = [{"id": f"s-{i:02}", "reply": f"reply {i}"} for i in range(30)]
    base = [{"id": row["id"], "pass": True, "verdict": "correct", "factual_error": False} for row in runs]
    current = [dict(row) for row in base]
    for i in (0, 1):
        current[i]["pass"] = False
        current[i]["verdict"] = "wrong"
    dump_jsonl(run_path, runs)
    dump_jsonl(verdict_path, current)
    dump_jsonl(base_path, base)

    banded = invoke("report", "--verdict", verdict_path, "--run", run_path, "--base", base_path)
    assert "30/30 -> 28/30 (diff -2); no change (noise band ±2)" in banded
    unbanded = invoke("report", "--verdict", verdict_path, "--run", run_path, "--base", base_path, "--no-band")
    assert "30/30 -> 28/30 (diff -2); regressed (--no-band: every change counts)" in unbanded
    assert "s-00 [untyped]" in unbanded and "s-01 [untyped]" in unbanded


REPLAYS = [
    (
        "ai_dev",
        "gpu_job/reason1_out/night_2026-11-06/ai_dev_off_qwen3.6-27b-int4_g2g.jsonl",
        "gpu_job/reason1_out/night_2026-11-06/ai_dev_g2g.verdict.jsonl",
        "gpu_job/reason1_out/night_2026-11-06c/ai_dev_off_qwen3.6-27b-int4_g2i.jsonl",
        "gpu_job/reason1_out/night_2026-11-06c/ai_dev_g2i.verdict.jsonl",
        "eval/reason1/ai_dev.jsonl",
    ),
    (
        "dev_g3",
        "gpu_job/reason1_out/night_2026-11-06/dev_g3_off_qwen3.6-27b-int4_g2g.jsonl",
        "gpu_job/reason1_out/night_2026-11-06/dev_g3_g2g.verdict.jsonl",
        "gpu_job/reason1_out/night_2026-11-06c/dev_g3_off_qwen3.6-27b-int4_g2i.jsonl",
        "gpu_job/reason1_out/night_2026-11-06c/dev_g3_g2i.verdict.jsonl",
        "eval/graph1/dev_g3.jsonl",
    ),
    (
        "dev_g4",
        "gpu_job/reason1_out/night_2026-11-06/dev_g4_off_qwen3.6-27b-int4_g2g.jsonl",
        "gpu_job/reason1_out/night_2026-11-06/dev_g4_g2g.verdict.jsonl",
        "gpu_job/reason1_out/night_2026-11-06c/dev_g4_off_qwen3.6-27b-int4_g2i.jsonl",
        "gpu_job/reason1_out/night_2026-11-06c/dev_g4_g2i.verdict.jsonl",
        "eval/graph1/dev_g4.jsonl",
    ),
]


def judgement_signature(row: dict) -> tuple:
    # Compare under the same FE normalisation the tool applies, so a legacy
    # single-judge FE carried as pending is not counted as a flip.
    sys.path.insert(0, str(SCRIPT.parent))
    try:
        from verdict_cache import normalize_fe
    finally:
        sys.path.pop(0)
    row = normalize_fe(row)
    return row.get("pass"), row.get("verdict"), row.get("factual_error"), row.get("fe_pending")


@pytest.mark.parametrize("name,prev_run_rel,prev_verdict_rel,new_run_rel,new_verdict_rel,questions_rel", REPLAYS)
def test_optional_g2g_to_g2i_replay(
    tmp_path: Path,
    name: str,
    prev_run_rel: str,
    prev_verdict_rel: str,
    new_run_rel: str,
    new_verdict_rel: str,
    questions_rel: str,
) -> None:
    paths = [ROOT / rel for rel in (prev_run_rel, prev_verdict_rel, new_run_rel, new_verdict_rel, questions_rel)]
    missing = [str(path.relative_to(ROOT)) for path in paths if not path.is_file()]
    if missing:
        pytest.skip("optional GPU replay files absent: " + ", ".join(missing))
    previous_run_path, previous_verdict_path, new_run_path, new_verdict_path, questions_path = paths

    carried_path = tmp_path / f"{name}.carried.jsonl"
    todo_path = tmp_path / f"{name}.todo.ids"
    second_todo_path = tmp_path / f"{name}.second.ids"
    full_second_todo_path = tmp_path / f"{name}.second-full.ids"
    judged_path = tmp_path / f"{name}.judged.jsonl"
    final_path = tmp_path / f"{name}.final.jsonl"
    previous_verdict_rows = load_jsonl(previous_verdict_path)
    judged_population = {row["id"] for row in previous_verdict_rows}
    previous_run_by_id = {row["id"]: row for row in load_jsonl(previous_run_path)}
    new_run_by_id = {row["id"]: row for row in load_jsonl(new_run_path)}
    previous_judged_run_path = tmp_path / f"{name}.previous-judged-run.jsonl"
    new_judged_run_path = tmp_path / f"{name}.new-judged-run.jsonl"
    dump_jsonl(previous_judged_run_path, [previous_run_by_id[qid] for qid in previous_run_by_id if qid in judged_population])
    dump_jsonl(new_judged_run_path, [new_run_by_id[qid] for qid in new_run_by_id if qid in judged_population])
    invoke(
        "carry", "--run", new_judged_run_path, "--prev", previous_judged_run_path,
        "--prev-verdict", previous_verdict_path, "--out", carried_path, "--todo", todo_path,
        "--second-todo", second_todo_path,
    )

    todo_ids = todo_path.read_text(encoding="utf-8").splitlines()
    second_todo_ids = second_todo_path.read_text(encoding="utf-8").splitlines()
    new_verdict_by_id = {row["id"]: row for row in load_jsonl(new_verdict_path)}
    dump_jsonl(judged_path, [new_verdict_by_id[question_id] for question_id in todo_ids])
    merge_output = invoke("merge", "--carried", carried_path, "--judged", judged_path, "--out", final_path,
                          "--second-todo", full_second_todo_path)

    previous_verdict_by_id = {row["id"]: row for row in previous_verdict_rows}
    final_by_id = {row["id"]: row for row in load_jsonl(final_path)}
    identical_ids = {
        question_id for question_id in judged_population & new_run_by_id.keys() & previous_run_by_id.keys()
        if run_key(new_run_by_id[question_id]) == run_key(previous_run_by_id[question_id])
        and question_id in previous_verdict_by_id
    }
    carried_rows = load_jsonl(carried_path)
    carried_ids = {row["id"] for row in carried_rows}
    flips_among_identical = sum(
        judgement_signature(final_by_id[question_id]) != judgement_signature(previous_verdict_by_id[question_id])
        for question_id in identical_ids
    )
    full_second_ids = full_second_todo_path.read_text(encoding="utf-8").splitlines()

    assert carried_ids == identical_ids
    assert flips_among_identical == 0
    assert set(todo_ids) == judged_population - identical_ids
    assert len(final_by_id) == len(judged_population)
    # No carried or newly judged single FE is ever confirmed without a second judgement.
    assert not any(row["factual_error"] is True for row in final_by_id.values())
    assert set(second_todo_ids) == {row["id"] for row in carried_rows if row["fe_pending"] is True}
    assert set(second_todo_ids) <= set(full_second_ids)
    assert "confirmed factual errors: 0 []" in merge_output

    report_output = invoke(
        "report", "--verdict", final_path, "--run", new_run_path, "--base", previous_verdict_path,
        "--base-run", previous_run_path, "--questions", questions_path,
    )
    assert "per-id flips:" in report_output
    print(
        f"\nREPLAY {name}: carried={len(carried_ids)} todo={len(todo_ids)} "
        f"carry-second-todo={second_todo_ids} merge-second-todo={full_second_ids} "
        f"same-reply-flips={flips_among_identical}\n{merge_output}{report_output}"
    )

