"""Benchmark-10 item 1 (FF1 BLOCKER; ruling 1; Codex A2 change 1): every new sealed path against every sealed-path guard.

New sealed paths: the three set files (holdout_v7_gate, holdout_v7_fact10, holdout_v7_ident), the work dir bv10/ and its
contents, and the stores v7a, v7b, v7c, v8. Each is asserted against every guard in an explicit expected table (match / no
match / recorded exception / not applicable). The one recorded exception is package.SEALED for the v7 files (frozen; gap
already recorded in deploy/config.py). The test also opens each new sealed path under gen1_sealed.watch() (inside a temporary
mirror, never the real sealed files) and checks the recorded hit, and tests the permitted gen10 brief / plan exceptions
separately. It fails when a module-level guard is added or renamed without being listed here. deploy/config.py is read with
ast (another developer works in deploy/; it is not imported).
"""
from __future__ import annotations

import ast
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

import benchmark  # noqa: E402
import gen1  # noqa: E402
import gen1_host  # noqa: E402
import gen1_sealed  # noqa: E402
import gen1_sets  # noqa: E402
import lookup  # noqa: E402
import package  # noqa: E402
import sealed_replay  # noqa: E402

SD = "/home/ben/dexmart-rag-sealed"
FILES = {"G": "eval/holdout_v7_gate.jsonl", "F": "eval/holdout_v7_fact10.jsonl", "I": "eval/holdout_v7_ident.jsonl"}
WORKDIR = {"bv10": f"{SD}/bv10/", "inventory": f"{SD}/bv10/inventory.jsonl", "assign": f"{SD}/bv10/assign.jsonl",
           "ledger": f"{SD}/bv10/ledger.jsonl", "marks": f"{SD}/bv10/marks.json", "draft": f"{SD}/bv10/draft/W001.jsonl",
           "bundle": f"{SD}/bv10/refs/bundle.jsonl", "canaries": f"{SD}/bv10/canaries.json"}
STORES = {k: f"index/gpu-sealed-{k}/records.jsonl" for k in ("v7a", "v7b", "v7c", "v8")}
EXEMPT = {"gen10": f"{SD}/bv10/gen10.py", "plan": f"{SD}/bv10/plan.json"}  # the only exceptions (gen1_sealed.ALLOWED)


def deploy_sealed() -> tuple:
    tree = ast.parse((ROOT / "deploy" / "config.py").read_text("utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SEALED" for t in node.targets):
            return tuple(ast.literal_eval(node.value))
    raise AssertionError("deploy/config.SEALED not found")


def substr(guard: tuple):
    return lambda p: any(s in p for s in guard)


# guard -> matcher over a path string
GUARDS = {
    "gen1_sealed.PATTERN": lambda p: bool(gen1_sealed.PATTERN.search(p)) and not gen1_sealed.ALLOWED.search(p),
    "lookup.SEALED": lookup._sealed,
    "deploy/config.SEALED": substr(deploy_sealed()),
    "package.SEALED": substr(package.SEALED),
    "gen1.SEALED_PATTERNS": substr(gen1.SEALED_PATTERNS),
    "benchmark.sealed": lambda p: benchmark.sealed(Path(p)),
}
EXCEPTION = "recorded exception"
NA = "n/a"


def expected(guard: str, kind: str, name: str):
    """True = must match, False = must not, EXCEPTION = recorded exception (must not match, reason in the docstring),
    NA = the guard does not apply to this path kind."""
    if guard == "package.SEALED" and kind == "file":
        return EXCEPTION
    if guard == "benchmark.sealed":
        return True if kind == "file" else NA  # a file-name prefix check for question files
    return True


class EveryGuardEveryPath(unittest.TestCase):
    def table(self):
        rows = [("file", n, p) for n, p in FILES.items()] + [("workdir", n, p) for n, p in WORKDIR.items()] + \
               [("store", n, p) for n, p in STORES.items()]
        return rows

    def test_expected_table(self):
        for kind, name, path in self.table():
            for g, fn in GUARDS.items():
                want = expected(g, kind, name)
                if want is NA:
                    continue
                got = fn(path)
                with self.subTest(guard=g, path=name):
                    self.assertEqual(got, want is True, f"{g} on {name}: {got} (expected {want})")

    def test_new_names_are_the_gen1_sets_constants(self):
        self.assertEqual(gen1_sets.HOLDOUT_V7_FACT10, ROOT / FILES["F"])
        self.assertEqual(gen1_sets.HOLDOUT_V7_IDENT, ROOT / FILES["I"])
        self.assertEqual(gen1_sets.HOLDOUT_V7_GATE, benchmark.HOLDOUT_V7_GATE)
        self.assertEqual(benchmark.HOLDOUT_V7_GATE, ROOT / FILES["G"])
        self.assertEqual(str(gen1_sets.BV10_DIR) + "/", WORKDIR["bv10"])

    def test_old_ident_name_was_outside_two_guards(self):
        """The reason for the rename (item 1): holdout_v8_ident was outside lookup.SEALED and deploy/config.SEALED."""
        old = "eval/holdout_v8_ident.jsonl"
        self.assertFalse(lookup._sealed(old))
        self.assertFalse(substr(deploy_sealed())(old))

    def test_package_exception_is_only_the_v7_files(self):
        for p in list(WORKDIR.values()) + list(STORES.values()):
            self.assertTrue(substr(package.SEALED)(p), p)
        for p in FILES.values():
            self.assertFalse(substr(package.SEALED)(p), p)


class Stores(unittest.TestCase):
    def test_single_source_and_derivations(self):
        keys = ("v7a", "v7b", "v7c", "v8")
        self.assertEqual(tuple(gen1_sets.SEALED_STORES), keys)
        self.assertEqual(tuple(sealed_replay.STORES), keys)
        self.assertEqual(gen1_host.SEALED_KEYS, keys)
        self.assertEqual(tuple(gen1.SEALED), keys)
        for k, s in gen1_sets.SEALED_STORES.items():
            self.assertEqual(sealed_replay.STORES[k]["dir"], s["dir"])
            self.assertEqual(sealed_replay.STORES[k]["questions"], Path(s["questions"][0]))
            self.assertEqual(sealed_replay.STORES[k]["needs_gate2"], s["needs_gate2"])
            self.assertEqual(gen1_host.SEALED_SET[k], s["set"])
            self.assertEqual(gen1.SEALED[k], ROOT / "index" / s["dir"])
            self.assertTrue(gen1_host.QFILE_SEALED.search(f"gpu_job/gen1_p3_{k}.json"))
            self.assertTrue(gen1_host.SEALED_RE.match(f"gpu_job/gen1_out/records_{k}/gemma-fp8/records.jsonl"))
            self.assertEqual(f"index/{s['dir']}/records.jsonl", STORES[k])
        self.assertEqual([k for k, s in gen1_sets.SEALED_STORES.items() if s["needs_gate2"]], ["v7a"])
        self.assertEqual(Path(gen1_sets.SEALED_STORES["v7c"]["questions"][0]), ROOT / FILES["F"])
        self.assertEqual(Path(gen1_sets.SEALED_STORES["v8"]["questions"][0]), ROOT / FILES["I"])
        self.assertEqual(Path(gen1_sets.SEALED_STORES["v7b"]["questions"][0]), benchmark.HOLDOUT_V7_FACT)


class WatchOpens(unittest.TestCase):
    """Codex A2 change 1: actually open each new sealed path under gen1_sealed.watch() (temporary mirror)."""

    def mirror(self) -> tuple[Path, dict]:
        d = Path(tempfile.mkdtemp())
        paths = {}
        for n, rel in FILES.items():
            paths[n] = d / rel
        for n, p in WORKDIR.items():
            if p.endswith("/"):
                continue
            paths[n] = d / "dexmart-rag-sealed" / p.split("dexmart-rag-sealed/")[1]
        for n, rel in STORES.items():
            paths[n] = d / rel
        for n, p in EXEMPT.items():
            paths[n] = d / "dexmart-rag-sealed" / p.split("dexmart-rag-sealed/")[1]
        paths["gen9"] = d / "dexmart-rag-sealed" / "bv9" / "gen9.py"
        for p in paths.values():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x\n", "utf-8")
        return d, paths

    def test_every_new_sealed_path_is_recorded(self):
        _, paths = self.mirror()
        for n, p in paths.items():
            if n in EXEMPT:
                continue
            with gen1_sealed.watch() as hits:
                with open(p, encoding="utf-8") as f:
                    f.read()
            with self.subTest(path=n):
                self.assertEqual(hits, [str(p)])

    def test_gen10_brief_and_plan_are_the_only_exceptions(self):
        _, paths = self.mirror()
        with gen1_sealed.watch() as hits:
            for n in EXEMPT:
                with open(paths[n], encoding="utf-8") as f:
                    f.read()
        self.assertEqual(hits, [])
        self.assertTrue(gen1_sealed.ALLOWED.search(EXEMPT["gen10"]) and gen1_sealed.ALLOWED.search(EXEMPT["plan"]))
        for p in (f"{SD}/bv10/plan.json.tmp", f"{SD}/bv10/pilot/plan.json", f"{SD}/bv10/gen10.pyc", f"{SD}/bv10/pilot_plan.json",
                  f"{SD}/bv9/gen9.py", f"{SD}/bv9/plan.json"):
            self.assertFalse(gen1_sealed.ALLOWED.search(p), p)

    def test_bv9_files_are_no_longer_exempt(self):
        _, paths = self.mirror()
        with gen1_sealed.watch() as hits:
            with open(paths["gen9"], encoding="utf-8") as f:
                f.read()
        self.assertEqual(hits, [str(paths["gen9"])])


KNOWN_GUARDS = {("gen1_sealed.py", "PATTERN"), ("gen1_sealed.py", "ALLOWED"), ("lookup.py", "SEALED"),
                ("deploy/config.py", "SEALED"), ("package.py", "SEALED"), ("gen1.py", "SEALED_PATTERNS"), ("gen1.py", "SEALED"),
                ("gen1_sets.py", "SEALED_STORES"), ("sealed_replay.py", "STORES"), ("gen1_host.py", "SEALED_KEYS"),
                ("gen1_host.py", "SEALED_SET"), ("gen1_host.py", "QFILE_SEALED"), ("gen1_host.py", "SEALED_RE"),
                ("mvp3_gpu.py", "SEALED_RX")}
NOT_PATH_GUARDS = {("gen1_judge.py", "SEALED_ROOT"), ("llm1.py", "SEALED_V6"), ("llm1_host.py", "SEALED_V6"),
                   ("gpu.py", "GPU_SEALED_V5"), ("sealed_replay.py", "NOT_SEALED"),
                   ("mvp4.py", "SEALED_DIR"), ("mvp4.py", "SEALED_Q"), ("eval/mvp4_score.py", "SEALED")}  # store paths / message text, not guards


class Mvp3PackCheck(unittest.TestCase):
    def test_sealed_and_old_question_files_are_refused(self):
        """mvp3_gpu exits on import without DEXRAG_MVP=3 (and package.py fails under it), so read SEALED_RX from source."""
        src = (ROOT / "mvp3_gpu.py").read_text("utf-8")
        rx = re.compile(ast.literal_eval(re.search(r"^SEALED_RX = re\.compile\((r\"[^\"]*\")\)", src, re.M).group(1)))
        for n in ("eval/mvp3_holdout.jsonl", "x/mvp3-sealed/a.json", "eval/mvp_dev.jsonl", "eval/benchmark_v7.json",
                  "eval/dev_v5.jsonl"):
            self.assertTrue(rx.search(n), n)
        self.assertIsNone(rx.search("eval/mvp3_dev.jsonl"))
        self.assertIn('n.endswith((".json", ".jsonl")) and SEALED_RX.search(n)', src)  # pack_check still applies it


class GuardInventory(unittest.TestCase):
    def test_no_unlisted_guard(self):
        """A module-level *SEALED* name, gen1_sealed PATTERN / ALLOWED or sealed_replay STORES that is not listed fails."""
        found = set()
        files = [p for p in ROOT.glob("*.py") if not p.name.startswith("test_")] + list((ROOT / "eval").glob("*.py")) + \
            [ROOT / "deploy" / "config.py"]
        for p in files:
            rel = str(p.relative_to(ROOT))
            for m in re.finditer(r"^([A-Z][A-Z0-9_]*)\s*(?::[^=\n]*)?=", p.read_text("utf-8"), re.M):
                n = m.group(1)
                if "SEALED" in n or (rel == "gen1_sealed.py" and n in ("PATTERN", "ALLOWED")) or \
                        (rel == "sealed_replay.py" and n == "STORES"):
                    found.add((rel, n))
        self.assertEqual(found - KNOWN_GUARDS - NOT_PATH_GUARDS, set(), "new or renamed sealed guard: list it in this test")
        self.assertEqual(KNOWN_GUARDS - found, set(), "a listed guard was removed or renamed")


if __name__ == "__main__":
    unittest.main()
