"""deploy.release.T48_CODE / T48_DATA / T48_PROMPTS against what the t48 service imports and opens. A file missing there is
not pinned and not in the cloud pack (cloudtrial/pack.py takes its code from T48_CODE), so the host cannot start."""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from deploy import release
from deploy.config import REPO, T48

ENTRIES = ("deploy/worker.py", "demo/server.py", "flow.py", "hr.py")  # worker: build_t48_factory
# (importer, imported): why the service never runs that import
# answer_check comes in through mvp_answer, of which the service uses _FILLER (demo/server.py) and so only the module level
NOT_SERVED = {("answer_check.py", "g1a.py"): "inside g1a_valid(), called by check() only: grading a Generation-1 answer",
              ("answer_check.py", "generate.py"): "inside check(): grading a Generation-1 answer",
              ("answer_check.py", "lookup.py"): "inside segments(), _index() and _check_lookup(): the same grading",
              ("answer_check.py", "package2.py"): "inside _index(): the same grading",
              ("eval/bv2.py", "lookup.py"): "inside the Benchmark-9 planning functions, run by hand to make question sets",
              ("deploy/answer.py", "package.py"): "inside run_guards(), stub_generator() and rebind(): the search backend's "
                                                  "answer mode; t48 uses guard_id() only"}


def covered(path: str) -> bool:
    return any(path == x or path.startswith(x + "/") for x in (*release.T48_CODE, *release.T48_DATA, *release.T48_PROMPTS))


def imported(path: str) -> set[str]:
    """Repository files `path` imports anywhere in its text, inside functions too."""
    names = set()
    for n in ast.walk(ast.parse((REPO / path).read_text("utf-8"))):
        if isinstance(n, ast.Import):
            names |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            pkg = Path(path).parent.parts
            base = ".".join([*(pkg[:len(pkg) - n.level + 1] if n.level else ()), *([n.module] if n.module else [])])
            names |= {base} | {f"{base}.{a.name}" for a in n.names}
        elif (isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in ("import_module", "__import__")
              and n.args and isinstance(n.args[0], ast.Constant)):
            names.add(n.args[0].value)
    out = set()
    for name in names:
        parts = name.split(".")
        for k in range(1, len(parts) + 1):  # a package's __init__ runs too
            p = "/".join(parts[:k])  # eval/ is on sys.path too (retrieve.py, answer_check.py): `import bv2`
            out |= {f for d in ("", "eval/") for f in (f"{d}{p}.py", f"{d}{p}/__init__.py") if (REPO / f).is_file()}
    return out


class TestPins(unittest.TestCase):
    def test_every_module_the_service_can_import_is_pinned(self):
        seen, todo = {}, [(e, "entry") for e in ENTRIES]
        while todo:
            path, by = todo.pop()
            if path not in seen:
                seen[path] = by
                todo += [(x, path) for x in imported(path) if (path, x) not in NOT_SERVED]
        self.assertEqual({p: f"imported by {by}" for p, by in seen.items() if not covered(p)}, {})
        self.assertTrue({"mvp4.py", "reason.py", "retrieve.py", "truth_check.py", "series_check.py", "turn.py"} <= set(seen))

    def test_the_exclusions_are_still_in_the_source(self):
        for importer, module in NOT_SERVED:
            self.assertIn(module, imported(importer))

    def test_every_repository_file_a_running_service_opens_is_pinned(self):
        if importlib.util.find_spec("torch") is None or not (REPO / "index_mvp3" / "chunks.jsonl").exists():
            self.skipTest("needs torch and index_mvp3")
        env = os.environ | {"DEXRAG_MVP": T48["env"]["DEXRAG_MVP"]}
        p = subprocess.run([sys.executable, "-m", "deploy.tests.files_t48"], cwd=str(REPO), env=env, capture_output=True,
                           text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        out = json.loads(p.stdout.split("T48-FILES ")[1])
        self.assertEqual([r for r in out["routes"] if r[0]], [], p.stderr[-2000:])  # every question got a reply
        self.assertTrue({"hr_registry.json", "index_mvp3/chunks.jsonl", "llm1_prompts/flow/turn_system.txt"} <= set(out["files"]))
        self.assertEqual([f for f in out["files"] if not covered(f)], [])


if __name__ == "__main__":
    unittest.main()
