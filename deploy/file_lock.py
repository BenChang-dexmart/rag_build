"""Exclusive lock on a dedicated lock file."""
import os
from contextlib import contextmanager

if os.name == "nt":
    import msvcrt
    import time
else:
    import fcntl


@contextmanager
def exclusive(fd):
    if os.name == "nt":
        os.lseek(fd, 0, os.SEEK_SET)
        while True:
            try:
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                break
            except PermissionError:
                time.sleep(0.1)
    else:
        fcntl.flock(fd, fcntl.LOCK_EX)
    try:
        yield
    finally:
        if os.name == "nt":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_UN)
