"""run_tests.py --compare: what counts as worse than the baseline."""
import contextlib
import io
import unittest

import run_tests


def run(status: dict) -> dict:
    return {"commit": "c0ffee0", "tests": {k: {"status": v} for k, v in status.items()}}


def files(**status) -> dict:
    return run({f"test_{k}.py::test_it": v for k, v in status.items()})


class Compare(unittest.TestCase):
    def compare(self, base, now, only=None) -> tuple[int, str]:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = run_tests.compare(base, now, only)
        return code, out.getvalue()

    def test_a_removed_or_renamed_test_file_is_a_lost_pass(self):
        code, out = self.compare(files(ok="passed", other="passed"), files(other="passed"))
        self.assertEqual(code, 1)
        self.assertIn("test_ok.py::test_it", out)

    def test_only_looks_at_the_named_files(self):
        self.assertEqual(self.compare(files(ok="passed", other="passed"), files(other="passed"), ["test_other.py"])[0], 0)

    def test_a_new_failure_and_a_pass_that_became_a_skip_are_worse(self):
        for now in ("failed", "error", "skipped"):
            with self.subTest(now=now):
                self.assertEqual(self.compare(files(ok="passed"), files(ok=now))[0], 1)

    def test_a_known_failure_and_a_fixed_one_are_not_worse(self):
        for now in ("failed", "error", "passed"):
            with self.subTest(now=now):
                self.assertEqual(self.compare(files(ok="failed"), files(ok=now))[0], 0)

    def test_an_unstable_test_is_shown_and_not_counted(self):
        i = run_tests.UNSTABLE[0]
        code, out = self.compare(run({i: "passed"}), run({i: "failed"}))
        self.assertEqual(code, 0)
        self.assertIn(i, out)


if __name__ == "__main__":
    unittest.main()
