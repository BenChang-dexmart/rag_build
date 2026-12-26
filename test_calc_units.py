"""A written calculation in rad/s is recomputed as one in r/min is; nothing else is let through."""
import pytest

import mvp4

ROW = "| 07-24: MIT_VMax | 0 | 單位: 0.1 rad / s |"


def release(text, quote=ROW, question="07-24 填 300 是多快"):
    return mvp4.computed_release({"text": text, "quote": quote}, quote, text, quote, question, lambda rest: not mvp4.NUM_RX.search(rest))


@pytest.mark.parametrize("text", ["速度為 300 × 0.1 rad/s = 30.0 rad/s。", "速度為 300 × 0.1 rad / s = 30 rad / s。"])
def test_a_right_one_is_kept(text):
    assert release(text)


@pytest.mark.parametrize("text", [
    "速度為 300 × 0.1 rad/s = 300 rad/s。",  # another result
    "速度為 300 × 0.01 rad/s = 3 rad/s。",  # a step the row does not print
    "速度為 200 × 0.1 rad/s = 20 rad/s。",  # a value nobody named
    "速度為 300 × 0.1 rad/s = 30 r/min。",  # another unit
    "速度為 300 × 0.1 = 30 rad/s，最大 50。",  # one more number
    "速度為 30.0 rad/s。"])  # no calculation
def test_a_wrong_one_is_dropped(text):
    assert not release(text)
