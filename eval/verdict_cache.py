#!/usr/bin/env python3
"""Carry unchanged verdicts, merge independent FE checks, and report deltas.

The tool only reads paths supplied on the command line, plus an adjacent
``<run>.summary.json`` sidecar (exactly that name, no other fallback) when
``report`` was not given an explicit ``--summary``.

Factual-error (FE) rule: an FE counts only when two independent judgements
both say so. Rows from single-judge verdict files (``factual_error: true``
without an ``fe_pending`` key) are normalised to ``factual_error: false`` +
``fe_pending: true`` by :func:`normalize_fe`, which carry, merge and report
all use.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
from typing import Any


REPLY_FIELD = "reply"
TYPE_ORDER = ("selection", "sizing", "no_data", "business", "reasoning", "mixed")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{line_number}: invalid JSON: {exc.msg}") from exc
                if not isinstance(row, dict):
                    raise ValueError(f"{path}:{line_number}: each JSONL row must be an object")
                rows.append(row)
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    return rows


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON summary {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path}: summary must be a JSON object")
    return value


def indexed(rows: list[dict[str, Any]], path: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    by_id: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for row_number, row in enumerate(rows, 1):
        question_id = row.get("id")
        if not isinstance(question_id, str) or not question_id:
            raise ValueError(f"{path}: row {row_number} needs a non-empty string id")
        if question_id in by_id:
            raise ValueError(f"{path}: duplicate id {question_id!r}")
        by_id[question_id] = row
        order.append(question_id)
    return by_id, order


def reply_key(row: dict[str, Any], path: Path) -> str:
    question_id = row.get("id")
    reply = row.get(REPLY_FIELD)
    if not isinstance(question_id, str) or not question_id:
        raise ValueError(f"{path}: run row needs a non-empty string id")
    if not isinstance(reply, str):
        raise ValueError(f"{path}: run row {question_id!r} needs string field {REPLY_FIELD!r}")
    payload = (question_id + "\n" + reply).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    path.write_text(payload, encoding="utf-8")


def write_ids(path: Path, ids: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(question_id + "\n" for question_id in ids), encoding="utf-8")


def normalize_fe(row: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a verdict row whose FE fields obey the two-judgement rule.

    * ``factual_error: true`` without an ``fe_pending`` key is a single-judge
      (legacy) flag: it becomes ``factual_error: false`` + ``fe_pending: true``.
    * ``fe_pending: true`` never counts as an FE, so ``factual_error`` is false.
    * Rows written by ``merge`` (``fe_pending`` present and false) are kept.
    """
    normalized = copy.deepcopy(row)
    if "fe_pending" not in normalized:
        normalized["fe_pending"] = normalized.get("factual_error") is True
    if normalized.get("fe_pending") is True:
        normalized["factual_error"] = False
    return normalized


def counted_fe(row: dict[str, Any]) -> bool:
    return normalize_fe(row).get("factual_error") is True


def pending_fe(row: dict[str, Any]) -> bool:
    return normalize_fe(row).get("fe_pending") is True


def carry(args: argparse.Namespace) -> None:
    new_rows = read_jsonl(args.run)
    previous_rows = read_jsonl(args.prev)
    previous_verdict_rows = read_jsonl(args.prev_verdict)
    new_by_id, new_order = indexed(new_rows, args.run)
    previous_by_id, _ = indexed(previous_rows, args.prev)
    previous_verdict_by_id, _ = indexed(previous_verdict_rows, args.prev_verdict)

    carried: list[dict[str, Any]] = []
    todo: list[str] = []
    second_todo: list[str] = []
    for question_id in new_order:
        current = new_by_id[question_id]
        previous = previous_by_id.get(question_id)
        old_verdict = previous_verdict_by_id.get(question_id)
        current_key = reply_key(current, args.run)
        if previous is not None and old_verdict is not None and reply_key(previous, args.prev) == current_key:
            copied = normalize_fe(old_verdict)
            copied["carried"] = True
            # Store the exact cache key so later reports can compare without
            # needing to inspect or infer anything from the reply text.
            copied["reply_key"] = current_key
            carried.append(copied)
            if copied["fe_pending"] is True:
                second_todo.append(question_id)
        else:
            todo.append(question_id)

    write_jsonl(args.out, carried)
    write_ids(args.todo, todo)
    # Newly judged single FEs are added to this list by `merge --second-todo`.
    write_ids(args.second_todo, second_todo)
    print(f"carried: {len(carried)}")
    print(f"to judge: {len(todo)}")
    print(f"carried FE pending second judgement: {len(second_todo)} [{', '.join(second_todo)}]")


def bool_field(row: dict[str, Any], field: str, source: Path) -> bool:
    # No default: a missing factual_error must not read as "no error" and clear a pending FE.
    if field not in row:
        raise ValueError(f"{source}: {row.get('id')!r} is missing required boolean field {field!r}")
    value = row[field]
    if not isinstance(value, bool):
        raise ValueError(f"{source}: {row.get('id')!r} field {field!r} must be boolean")
    return value


def merge(args: argparse.Namespace) -> None:
    carried_rows = read_jsonl(args.carried)
    judged_rows = read_jsonl(args.judged)
    carried_by_id, carried_order = indexed(carried_rows, args.carried)
    judged_by_id, judged_order = indexed(judged_rows, args.judged)
    overlap = set(carried_by_id) & set(judged_by_id)
    if overlap:
        raise ValueError(f"ids occur in both carried and judged files: {', '.join(sorted(overlap))}")
    # Carried files written before normalisation existed may still hold
    # single-judge FE rows; treat them exactly like `carry` does.
    carried_by_id = {question_id: normalize_fe(row) for question_id, row in carried_by_id.items()}

    second_by_id: dict[str, dict[str, Any]] = {}
    if args.second is not None:
        second_rows = read_jsonl(args.second)
        second_by_id, _ = indexed(second_rows, args.second)
        extra = set(second_by_id) - set(judged_by_id) - set(carried_by_id)
        if extra:
            raise ValueError(
                f"second-judgement ids are absent from carried and judged files: {', '.join(sorted(extra))}"
            )
        settled = sorted(qid for qid in second_by_id if qid in carried_by_id and carried_by_id[qid]["fe_pending"] is not True)
        if settled:
            raise ValueError(f"second-judgement ids are carried without a pending FE: {', '.join(settled)}")

    final_rows: list[dict[str, Any]] = []
    for question_id in carried_order:
        row = carried_by_id[question_id]
        second = second_by_id.get(question_id)
        if second is not None:
            # The carried row holds one FE vote (it is pending); the fresh
            # second judgement either confirms it or clears it.
            row["factual_error"] = bool_field(second, "factual_error", args.second)
            row["fe_pending"] = False
            row["fe_second_judged"] = True
        final_rows.append(row)
    for question_id in judged_order:
        primary = copy.deepcopy(judged_by_id[question_id])
        primary["carried"] = False
        primary_error = bool_field(primary, "factual_error", args.judged)
        second = second_by_id.get(question_id)
        if second is None:
            confirmed_error = False
            pending_error = primary_error
        else:
            second_error = bool_field(second, "factual_error", args.second)
            confirmed_error = primary_error and second_error
            # A primary FE that the second judge does not repeat is cleared.
            # An FE raised only by the second judge is still a single vote.
            pending_error = second_error and not primary_error
            primary["fe_second_judged"] = True
        # Preserve the primary judge's pass decision. Only the counted FE
        # field follows the two-judgement rule; an unresolved FE is separate.
        primary["factual_error"] = confirmed_error
        primary["fe_pending"] = pending_error
        final_rows.append(primary)

    write_jsonl(args.out, final_rows)
    confirmed_ids = [row["id"] for row in final_rows if counted_fe(row)]
    pending_ids = [row["id"] for row in final_rows if pending_fe(row)]
    if args.second_todo is not None:
        write_ids(args.second_todo, pending_ids)
    print(f"merged: {len(final_rows)}")
    print(f"confirmed factual errors: {len(confirmed_ids)} [{', '.join(confirmed_ids)}]")
    print(f"factual errors pending: {len(pending_ids)} [{', '.join(pending_ids)}]")
    if args.second_todo is not None:
        print(f"second-todo: {args.second_todo} ({len(pending_ids)} ids)")


def load_type_info(
    run_rows: list[dict[str, Any]],
    run_path: Path,
    questions_path: Path | None,
    summary_path: Path | None,
) -> tuple[dict[str, str], dict[str, dict[str, int]]]:
    type_by_id: dict[str, str] = {}
    summary_counts: dict[str, dict[str, int]] = {}

    if questions_path is not None:
        questions = read_jsonl(questions_path)
        question_by_id, _ = indexed(questions, questions_path)
        for question_id, question in question_by_id.items():
            question_type = question.get("type")
            if isinstance(question_type, str) and question_type:
                type_by_id[question_id] = question_type

    if summary_path is not None:
        summary = read_json(summary_path)
        per_question = summary.get("per_question")
        if isinstance(per_question, list):
            for row in per_question:
                if isinstance(row, dict) and isinstance(row.get("id"), str) and isinstance(row.get("type"), str):
                    type_by_id.setdefault(row["id"], row["type"])
        by_type = summary.get("by_type")
        if isinstance(by_type, dict):
            for question_type, values in by_type.items():
                if isinstance(question_type, str) and isinstance(values, dict):
                    counts = {key: value for key, value in values.items()
                              if isinstance(key, str) and isinstance(value, int) and not isinstance(value, bool)}
                    if counts:
                        summary_counts[question_type] = counts

    # Some run formats already include their type. This is a final fallback,
    # and never requires opening a question file not named by the caller.
    for row in run_rows:
        if isinstance(row.get("id"), str) and isinstance(row.get("type"), str):
            type_by_id.setdefault(row["id"], row["type"])

    return type_by_id, summary_counts


def adjacent_summary(run_path: Path) -> Path | None:
    # Only the run's own sidecar: a folder-level summary.json may belong to
    # another run and would print its by_type numbers.
    candidate = Path(str(run_path) + ".summary.json")
    return candidate if candidate.is_file() else None


def pass_value(row: dict[str, Any]) -> bool:
    value = row.get("pass")
    if isinstance(value, bool):
        return value
    return row.get("verdict") in ("correct", "partial", "no_answer_ok")


def outcome_signature(row: dict[str, Any]) -> tuple[bool, bool, bool, Any]:
    return (pass_value(row), counted_fe(row), pending_fe(row), row.get("verdict"))


def stored_reply_key(row: dict[str, Any]) -> str | None:
    for field in ("reply_key", "reply_hash"):
        value = row.get(field)
        if isinstance(value, str) and value:
            return value
    return None


def report(args: argparse.Namespace) -> None:
    run_rows = read_jsonl(args.run)
    run_by_id, run_order = indexed(run_rows, args.run)
    verdict_rows = read_jsonl(args.verdict)
    verdict_by_id, _ = indexed(verdict_rows, args.verdict)
    extra = set(verdict_by_id) - set(run_by_id)
    if extra:
        raise ValueError("verdict ids absent from run: " + ", ".join(sorted(extra)))

    summary_path = args.summary or adjacent_summary(args.run)
    type_by_id, summary_counts = load_type_info(run_rows, args.run, args.questions, summary_path)
    all_types = set(type_by_id.values()) | set(summary_counts)
    ordered_types = [typ for typ in TYPE_ORDER if typ in all_types]
    ordered_types.extend(sorted(all_types - set(ordered_types)))

    judged_order = [qid for qid in run_order if qid in verdict_by_id]
    print(f"pass: {sum(pass_value(verdict_by_id[qid]) for qid in judged_order)}/{len(judged_order)} judged")
    if summary_path is not None:
        print(f"by_type (summary: {summary_path}):")
    elif type_by_id:
        print("by_type: no summary; judged pass per type from --questions/run rows:")
    else:
        print("by_type: no summary")
    if type_by_id:
        for question_type in ordered_types:
            run_ids = [qid for qid in run_order if type_by_id.get(qid) == question_type]
            judged_ids = [qid for qid in run_ids if qid in verdict_by_id]
            counts = summary_counts.get(question_type, {})
            n = counts.get("n", len(run_ids))
            metrics = [f"n={n}"]
            for metric in ("answered", "outcome_ok"):
                if metric in counts:
                    metrics.append(f"{metric}={counts[metric]}")
            judged_text = (f"judged pass: {sum(pass_value(verdict_by_id[qid]) for qid in judged_ids)}/{len(judged_ids)}"
                           if judged_ids else "judged pass: n/a")
            print(f"  {question_type}: {judged_text}; " + ", ".join(metrics))
        untyped = [qid for qid in run_order if qid not in type_by_id]
        if untyped:
            judged_ids = [qid for qid in untyped if qid in verdict_by_id]
            passing = sum(pass_value(verdict_by_id[qid]) for qid in judged_ids)
            print(f"  untyped: judged pass {passing}/{len(judged_ids)}; n={len(untyped)}")
    else:
        for question_type in ordered_types:
            counts = summary_counts[question_type]
            metrics = [f"{key}={counts[key]}" for key in ("n", "answered", "outcome_ok") if key in counts]
            print(f"  {question_type}: judged pass: n/a; " + ", ".join(metrics))

    confirmed_ids = [qid for qid in judged_order if counted_fe(verdict_by_id[qid])]
    pending_ids = [qid for qid in judged_order if pending_fe(verdict_by_id[qid])]
    print(f"factual errors confirmed: {len(confirmed_ids)} [{', '.join(confirmed_ids)}]")
    print(f"factual errors pending: {len(pending_ids)} [{', '.join(pending_ids)}]")

    if args.base is None:
        return

    base_rows = read_jsonl(args.base)
    base_by_id, _ = indexed(base_rows, args.base)
    shared_ids = set(verdict_by_id) & set(base_by_id)
    if not shared_ids:
        raise ValueError("base and final verdicts have no ids in common")

    if args.base_run is not None:
        base_run_rows = read_jsonl(args.base_run)
        base_run_by_id, _ = indexed(base_run_rows, args.base_run)
    else:
        base_run_by_id = {}

    reasoning_ids = [qid for qid in run_order if qid in shared_ids and type_by_id.get(qid) == "reasoning"]
    if len(reasoning_ids) == 26:
        comparison_ids, band, label = reasoning_ids, 1, "ai_dev reasoning"
    elif len(run_order) == 30 and len(shared_ids) == 30:
        comparison_ids, band, label = [qid for qid in run_order if qid in shared_ids], 2, "30-item set"
    else:
        comparison_ids, band, label = [qid for qid in run_order if qid in shared_ids], None, "paired items"

    base_pass = sum(pass_value(base_by_id[qid]) for qid in comparison_ids)
    current_pass = sum(pass_value(verdict_by_id[qid]) for qid in comparison_ids)
    diff = current_pass - base_pass
    summary = f"vs base ({label} pass): {base_pass}/{len(comparison_ids)} -> {current_pass}/{len(comparison_ids)} (diff {diff:+d})"
    if args.no_band:
        direction = "no change" if diff == 0 else ("improved" if diff > 0 else "regressed")
        summary += f"; {direction} (--no-band: every change counts)"
    elif band is None:
        summary += "; no configured noise band"
    elif abs(diff) <= band:
        summary += f"; no change (noise band ±{band})"
    elif diff > 0:
        summary += f"; improved (beyond noise band ±{band})"
    else:
        summary += f"; regressed (beyond noise band ±{band})"
    print(summary)

    flips = []
    for question_id in run_order:
        if question_id not in shared_ids:
            continue
        current = verdict_by_id[question_id]
        previous = base_by_id[question_id]
        if outcome_signature(current) == outcome_signature(previous):
            continue

        current_key = reply_key(run_by_id[question_id], args.run)
        previous_key = None
        if question_id in base_run_by_id:
            previous_key = reply_key(base_run_by_id[question_id], args.base_run)
        if previous_key is None:
            previous_key = stored_reply_key(previous)
        if previous_key is not None:
            reply_changed = current_key != previous_key
        elif current.get("carried") is True:
            reply_changed = False
        elif current.get("carried") is False:
            reply_changed = True
        else:
            reply_changed = None

        changes = []
        for field, label_text, getter in (
            ("pass", "pass", pass_value),
            ("factual_error", "factual_error", counted_fe),
            ("fe_pending", "fe_pending", pending_fe),
        ):
            before, after = getter(previous), getter(current)
            if before != after:
                changes.append(f"{label_text} {str(before).lower()}->{str(after).lower()}")
        if previous.get("verdict") != current.get("verdict"):
            changes.append(f"verdict {previous.get('verdict')}->{current.get('verdict')}")
        type_label = type_by_id.get(question_id, "untyped")
        changed_label = "unknown" if reply_changed is None else str(reply_changed).lower()
        flips.append(f"  {question_id} [{type_label}]: {', '.join(changes)}; reply_changed={changed_label}")

    print("per-id flips:")
    if flips:
        print("\n".join(flips))
    else:
        print("  none")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    carry_parser = subparsers.add_parser("carry", help="reuse verdicts whose exact reply text is unchanged")
    carry_parser.add_argument("--run", type=Path, required=True, help="new run JSONL")
    carry_parser.add_argument("--prev", type=Path, required=True, help="previous run JSONL")
    carry_parser.add_argument("--prev-verdict", type=Path, required=True, help="previous verdict JSONL")
    carry_parser.add_argument("--out", type=Path, required=True, help="carried verdict output JSONL")
    carry_parser.add_argument("--todo", type=Path, required=True, help="one changed or unjudged id per line")
    carry_parser.add_argument("--second-todo", type=Path, required=True,
                              help="carried ids whose FE is pending a second judgement, one per line")
    carry_parser.set_defaults(func=carry)

    merge_parser = subparsers.add_parser("merge", help="combine carried and newly judged verdicts")
    merge_parser.add_argument("--carried", type=Path, required=True)
    merge_parser.add_argument("--judged", type=Path, required=True)
    merge_parser.add_argument("--second", type=Path,
                              help="fresh independent judgement JSONL (ids from judged or pending carried rows)")
    merge_parser.add_argument("--second-todo", type=Path,
                              help="write ids still pending a second FE judgement after this merge")
    merge_parser.add_argument("--out", type=Path, required=True)
    merge_parser.set_defaults(func=merge)

    report_parser = subparsers.add_parser("report", help="summarize pass, type, FE, and baseline changes")
    report_parser.add_argument("--verdict", type=Path, required=True, help="final verdict JSONL")
    report_parser.add_argument("--run", type=Path, required=True, help="matching run JSONL")
    report_parser.add_argument("--base", type=Path, help="baseline verdict JSONL")
    report_parser.add_argument("--base-run", type=Path, help="baseline run JSONL for exact reply-change reporting")
    report_parser.add_argument("--no-band", action="store_true",
                               help="disable the noise band: every pass change counts (sealed sets)")
    report_parser.add_argument("--questions", type=Path, help="question set JSONL with id and type")
    report_parser.add_argument("--summary", type=Path, help="summary JSON containing by_type/per_question")
    report_parser.set_defaults(func=report)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
