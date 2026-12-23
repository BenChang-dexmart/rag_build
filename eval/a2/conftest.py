"""These tests use made-up rows only: opening a sealed file fails, with pytest alone as under run_tests.py."""
import os
import sys

from run_tests import sealed_path


def guard(event, args):
    """The audit event covers open, os.open and Path.read_*, and comes before the file is touched."""
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)) and sealed_path(os.path.abspath(os.fsdecode(args[0]))):
        raise PermissionError(f"eval/a2 tests: sealed path {os.fsdecode(args[0])}")


sys.addaudithook(guard)
