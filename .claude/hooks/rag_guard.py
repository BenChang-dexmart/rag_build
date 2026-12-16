#!/usr/bin/env python3
"""rag PreToolUse guard (operator 2026-12-16): Codex writes code, Claude only accepts; Codex briefs are complete.

1. Claude (main or any Claude subagent) may not Edit/Write code or question-set files in the rag repository or its
   worktrees under /data/tmp/dx/ -- hand it to Codex (codex:codex-rescue). Docs (.md), reviews and briefs stay open.
2. An Agent call to codex:codex-rescue must follow docs/CODEX_BRIEF.md: cite it and carry the five headings.
Codex itself runs through Bash in the codex plugin and is not affected.
"""
from __future__ import annotations

import json
import re
import sys

ROOTS = ("/data/Dexmart/rag/", "/data/tmp/dx/")
CODE = re.compile(r"\.(py|sh|mjs|js|ts|jsonl|toml|cfg|ini|service)$")
HEADINGS = ("GOAL:", "FILES:", "ACCEPTANCE:", "CONSTRAINTS:", "DELIVER:")
BRIEF = "docs/CODEX_BRIEF.md"


def deny(reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))
    sys.exit(0)


def check(event: dict) -> str | None:
    tool, inp = event.get("tool_name", ""), event.get("tool_input") or {}
    if tool in ("Edit", "Write", "NotebookEdit", "MultiEdit"):
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        if path.startswith(ROOTS) and CODE.search(path) and "/.claude/" not in path:
            return (f"rag_guard: {path} is code or a question set. Operator 2026-12-16: Codex writes code, Claude only "
                    f"accepts. Dispatch it to Codex (Agent subagent_type codex:codex-rescue) with a brief that follows "
                    f"{BRIEF}.")
    if tool == "Agent" and inp.get("subagent_type") == "codex:codex-rescue":
        prompt = inp.get("prompt") or ""
        missing = [h for h in HEADINGS if h not in prompt]
        if BRIEF not in prompt or missing:
            return (f"rag_guard: Codex brief incomplete (operator 2026-12-16: 「指派任務時請說明清楚讓codex 可以一次改好」). "
                    f"Cite {BRIEF} and include all five headings; missing: {', '.join(missing) or 'the citation'}.")
    return None


if __name__ == "__main__":
    reason = check(json.load(sys.stdin))
    if reason:
        deny(reason)
