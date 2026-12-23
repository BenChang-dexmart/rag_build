"""suite_pack.py: a sealed path never goes in, and what comes out of the archive is a clean checkout of the commit."""
import contextlib
import io
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import suite_pack


class SuitePack(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)

    def test_sealed_and_holdout_paths_are_refused(self):
        for rel in ("gate5-sealed/facts.jsonl", "gpu_job/holdout_g2/q.jsonl", "gpu_job/mvp4_Sealed/q.jsonl"):
            f = self.d / rel
            f.parent.mkdir(parents=True)
            f.write_text("x", "utf-8")
            with self.assertRaises(SystemExit, msg=rel):
                suite_pack.inputs([rel], [self.d], "data")
            with self.assertRaises(SystemExit, msg=rel):  # as a file of a directory too
                suite_pack.inputs([rel.split("/")[0]], [self.d], "data")

    def test_a_missing_input_is_an_error(self):
        with self.assertRaises(SystemExit):
            suite_pack.inputs(["index/none.jsonl"], [self.d], "data")

    def test_the_archive_is_a_clean_checkout_with_its_inputs(self):
        src, to = self.d / "src", self.d / "out" / "suite.tgz"
        (src / "index").mkdir(parents=True)
        (src / "index" / "a.jsonl").write_text("{}\n", "utf-8")
        with mock.patch.multiple(suite_pack, SOURCES=[src, src], MAIN_INPUTS=["index/a.jsonl"], MODELS=(), PURE=(), OLD_COMMIT="HEAD"), \
                mock.patch.multiple(suite_pack.run_tests, SETUP=["index"], INDEX_SHA={}), \
                mock.patch.object(sys, "argv", ["suite_pack.py", "HEAD", "--to", str(to)]), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(suite_pack.main(), 0)
        with tarfile.open(to) as tar:
            tar.extractall(self.d / "host", filter="data")
        host = self.d / "host"
        rag = host / "data" / "suite" / "rag"

        def git(*a):
            return subprocess.run(["git", "-C", str(rag), *a], check=True, capture_output=True, text=True, encoding="utf-8").stdout
        git("config", "core.filemode", "false")  # Windows has no x bit
        git("checkout", "-q", "-f", "HEAD")
        self.assertEqual(git("rev-parse", "HEAD").strip(), (host / "COMMIT").read_text("utf-8").strip())
        self.assertEqual((git("status", "--porcelain"), git("rev-list", "--count", "HEAD").strip()), ("", "1"))
        self.assertTrue((rag / "run_tests.py").exists() and (rag / "index" / "a.jsonl").exists() and (host / "data/Dexmart/rag/index/a.jsonl").exists())
        self.assertNotIn(b"\r", (host / "suite_host.sh").read_bytes())


if __name__ == "__main__":
    unittest.main()
