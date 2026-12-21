"""S1 same-value fix (docs/briefs/2026-12-16/noprod_clarify_diag.md): infer_scope.s1_reply compares the series by what
the manual prints (the claims' quoted rows, cut to the question's key), not by the model's sentences, and a series
whose passages print the key but got no claim makes the groups uncomparable. Recorded inputs of GPU run 2
(eval/s1_same/fixtures.json: the question, the passages the model saw, its raw output). CPU only, no torch."""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "s1_same")]
os.environ.setdefault("DEXRAG_MVP", "3")

import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import s1_replay as replay  # noqa: E402  (eval/s1_same/s1_replay.py: the server's S1 branch on a recorded row)
import retrieve  # noqa: E402

FIX = json.loads((ROOT / "eval" / "s1_same" / "fixtures.json").read_text("utf-8"))
BY_ID = {c["chunk_id"]: c for c in retrieve.load_chunks()}


def run(cid: str, drop_chunks: tuple[str, ...] = ()) -> tuple[dict, str, dict]:
    f = FIX[cid]
    keep = [i for i, c in enumerate(f["chunk_ids"]) if c not in drop_chunks]
    raw = json.loads(f["llm_raw"])
    renum = {i + 1: n + 1 for n, i in enumerate(keep)}  # a passage taken out: the claims' passage numbers follow
    raw["claims"] = [{**c, "passage": renum[c["passage"]]} for c in raw["claims"] if c["passage"] in renum]
    fact = {"trace": {"chunk_ids": [f["chunk_ids"][i] for i in keep], "llm_raw": json.dumps(raw, ensure_ascii=False),
                      "s1": {"searched_groups": f["searched_groups"]}}}
    os.environ.pop("DEXRAG_TRUTH1", None)
    ans, gate = replay.replay(f["question"], fact, BY_ID)
    return ans, gate, f


class SameValue(unittest.TestCase):
    def test_np024_meanings_differ_by_series_so_each_is_listed(self):
        """02-10: AFS 'Analog Speed Setting Min. Limit', EV '轉速調整方法', the others a gain; the sentences carried only
        the id, so run 2 said 數值相同."""
        ans, gate, f = run("np-024")
        self.assertEqual(f["run2_gate"], "s1_same")
        self.assertEqual((ans["status"], gate), ("answer", "s1_differ"))  # operator 2026-12-21: listed, not asked back
        self.assertNotIn("數值相同", ans["reply"])
        for name in ("AFS", "EV"):
            self.assertTrue(any(name in c["text"] for c in ans["claims"]), name)

    def test_np026_dev_and_ev_print_different_items(self):
        """EV's claim quotes a prose sentence (no 05-07 row in its passage): since round 3 (PM: a quote no row of the
        passage holds leaves its series empty) the groups are uncomparable, never s1_same. Coordinator 2026-12-21: listed
        series by series, no longer asked back."""
        ans, gate, _f = run("np-026")
        self.assertEqual((ans["status"], gate, len(ans["claims"])), ("answer", "s1_uncomparable", 2))
        self.assertNotIn("數值相同", ans["reply"])

    def test_np029_a_series_printing_the_key_without_a_claim_is_not_silently_left_out(self):
        """EV's 'Motor poles' row was in the passages, the model wrote no EV claim; run 2 answered for the other four.
        Coordinator 2026-12-21: the others are listed and the reply says EV prints the number too, unconfirmed."""
        ans, gate, _f = run("np-029")
        self.assertEqual(ans["status"], "answer")
        self.assertRegex(ans["reply"], r"The EV manuals print this number too, but it could not be confirmed")
        self.assertEqual(gate, "s1_uncomparable")

    def test_a_key_printed_the_same_in_every_series_still_says_same(self):
        """np-029 without EV's passage: BVP, DEV (its 01-02 part of the 01-02 / 01-18 row), LC1 and M1 print the same
        Hall sequence row, in zh and en."""
        ev = next(c for c in FIX["np-029"]["chunk_ids"] if c.startswith("ev-"))
        ans, gate, _f = run("np-029", drop_chunks=(ev,))
        self.assertEqual((ans["status"], gate), ("answer", "s1_same"))
        self.assertEqual(mvp4.lang(FIX["np-029"]["question"]), "en")
        self.assertIn("with the same value", ans["reply"])

    def test_a_value_printed_the_same_in_zh_and_en_manuals_still_says_same(self):
        """dn-024 (humidity, no key in the question): nine series, zh '< 85 % RH（無冷凝）', en '< 85% RH
        (non-condensing)': run 2 said same, and so does the fix."""
        ans, gate, f = run("dn-024")
        self.assertEqual((ans["status"], gate), (f["run2_status"], "s1_same"))

    def test_round3_a_fragment_quote_compares_the_row_it_sits_in_never_the_fragment(self):
        """PM round 3 (3): BVP and DEV claims both quote "100" for 06-01 while their passages print it differently
        ("100 ms", "100，單位 0.1 s"). The fragment's own tokens are equal; the rows (cut to 06-01) are not, and a
        fragment no row of its passage holds (prose) leaves its series uncomparable. Never s1_same. The passage texts
        are synthetic (the real 06-01 rows print the defaults 1 and 101, and BVP's chunk has no "100")."""
        q = "06-01 的預設值是多少？"
        bvp, dev = (BY_ID[c] for c in ("bvp-com-en:UM-01-S0608-rev1.4:s023:c000", "dev-com-en:UM-01-S0605-rev1.0:s029:c000"))
        cases = [  # (bvp text, dev text, expected gate)
            ("06-01 的預設值為 100 ms。", "06-01 預設值 100，單位 0.1 s。", "s1_uncomparable"),
            ("| 06-01 | Stop time | 100 ms |", "| 06-01 | 停止時間 | 100，單位 0.1 s |", "s1_differ"),
            ("| 06-01 | Stop time | 100 ms |", "| 06-01 | 停止時間 | 100 ms |", "s1_same"),
        ]
        cases += [  # a cut-off row naming the key (pipes, no value cell) is a fragment too: the passage row decides
            ("| 06-01 | Stop time | 100 ms |", "| 06-01 | 停止時間 | 100，單位 0.1 s |", "s1_differ",
             "| 06-01 | Stop time |", "| 06-01 | 停止時間 |"),
            ("| 06-01 | Stop time | 100 ms |", "| 06-01 | 停止時間 | 100 ms |", "s1_same",
             "06-01 | Stop time", "| 06-01 | 停止時間 | 100 ms |")]
        for tb, td, want, *quotes in cases:
            qb, qd = quotes or ("100", "100")
            with self.subTest(bvp=tb, dev=td, quotes=(qb, qd)):
                ps = [bvp | {"text": tb}, dev | {"text": td}]
                ans = {"status": "answer", "reply": "1. …", "dropped": [], "claims": [
                    {"text": "BVP 06-01 預設值 100 ms。", "passage": 1, "quote": qb, "cite": [bvp["doc_id"], 1, 1]},
                    {"text": "DEV 06-01 預設值 100，單位 0.1 s。", "passage": 2, "quote": qd, "cite": [dev["doc_id"], 1, 1]}]}
                groups = [infer_scope.s1_group(infer_scope.scope.passage_scope(p)) for p in ps]
                self.assertEqual(len(set(groups)), 2)
                _reply, gate, _detail = infer_scope.s1_reply(q, json.dumps({"status": "answer"}), ans, ps, groups)
                self.assertEqual(gate, want)

    def test_decide_is_unchanged(self):
        a, b = frozenset({"1"}), frozenset({"2"})
        self.assertEqual(infer_scope.decide({"x": a, "y": a}, False, False), ("answer", "s1_same"))
        self.assertEqual(infer_scope.decide({"x": a, "y": b}, False, False), ("clarify", "s1_differ"))
        self.assertEqual(infer_scope.decide({"x": a, "y": frozenset()}, False, False), ("clarify", "s1_uncomparable"))


if __name__ == "__main__":
    unittest.main()
