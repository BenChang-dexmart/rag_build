"""eval/run3/assemble3.py on a local fixture (CPU, no model): rows made by the real demo/server.py _ask_fact and
flow.ask, ON rows (`<set>_rn`) with DEXRAG_ROWNUM=1 and the model's row-form output, OFF rows with it unset and the
quote-form output, as matrix.py run --flow writes them on the host."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT)]
os.environ.setdefault("DEXRAG_MVP", "3")

import assemble3 as A3  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402

CHUNKS = [json.loads(x) for x in (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]
SW2 = next(c for c in CHUNKS if c["doc_id"] == "dev-ss" and "SW2 通訊 ID 設定 (D 版以後)" in c["text"])
Q = "DEV D 版 SW2-1 ON、SW2-2 OFF 時軸 1 的 ID？"
TAG = next(t for t, (d, ls) in mvp4.row_tags([SW2])[0].items() if ls[0] == 246)  # |5|6|0|1|
QUOTE = json.dumps({"status": "answer", "answer_type": "concise",
                    "claims": [{"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": "|5|6|0|1|"}]}, ensure_ascii=False)


def row_raw(tag: str) -> str:
    return json.dumps({"status": "answer", "answer_type": "concise",
                       "claims": [{"passage": 1, "row": tag, "key": "5", "columns": ["軸 1 ID"]}]}, ensure_ascii=False)


# id -> (set, model output OFF, model output ON)
CASES = {"rq-1": ("dev_rowq", QUOTE, row_raw(TAG)), "rq-2": ("dev_rowq", QUOTE, row_raw("R99")),
         "d-1": ("dev150", QUOTE, row_raw("R99")),
         "ds2-001": ("dev_sibling2", QUOTE, row_raw(TAG))}


def served(cid: str, on: bool) -> dict:
    import flow
    from demo import server
    s, off_out, on_out = CASES[cid]
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.lock, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), {}, None, "m", "m"
    e.rule, e.chunks = retrieve.Analyzer(retrieve.DEFAULT), CHUNKS
    e.retrieve_chunks = lambda q: (["dev"], [SW2["chunk_id"]], [SW2])
    e.call_llm = lambda q, messages, schema=None, max_tokens=None: on_out if on else off_out
    facts, saved = [], e._ask_fact
    e._ask_fact = lambda *a, **k: facts.append(saved(*a, **k)) or facts[-1]
    with patch.dict(os.environ, {"DEXRAG_ONESERIES": "1", "DEXRAG_ROWPRINT": "0"}):
        os.environ.pop("DEXRAG_ROWNUM", None)
        if on:
            os.environ["DEXRAG_ROWNUM"] = "1"
        reply = flow.ask(e, Q, ctl={"next": "finish", "reason": "fixture"})
    return {"id": cid, "set": s, "step": "flow", "phase": 8, "reply": reply, "fact": facts[0], "wall_s": 10.0 if on else 9.0}


class TableFacts(unittest.TestCase):
    def test_a_row_fact_dropped_for_its_passage_counts_in_the_denominator(self):
        """Round 3 (1): 2 passages, the model cites passage 9 in the row form; mvp4.check drops it before row_fact."""
        out = {"text": json.dumps({"status": "answer", "answer_type": "concise",
                                   "claims": [{"passage": 9, "row": "R1", "key": "x", "columns": []}]})}
        with patch.dict(os.environ, {"DEXRAG_ROWNUM": "1", "DEXRAG_ROWPRINT": "0"}):
            ans = mvp4.answer({"id": "t", "question": Q}, out, [SW2, SW2])
        c = A3.table_facts(ans)
        self.assertEqual(c, {"dropped: row form: passage out of range": 1})
        self.assertEqual(A3.rate(c), 0.0)


@unittest.skipUnless(importlib.util.find_spec("torch"), "demo server requires torch")
class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        run3, run2 = cls.tmp / "run3", cls.tmp / "run2"
        for cid, (s, _o, _n) in CASES.items():
            rows = [(run2 / s, served(cid, False)), (run3 / (s + "_rn"), served(cid, True))]
            if s == "dev_rowq":
                rows.append((run3 / s, served(cid, False)))
            for d, row in rows:
                d.mkdir(parents=True, exist_ok=True)
                with open(d / "matrix.jsonl", "a") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
        qs = {cid: Q for cid in CASES}
        by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
        run2rows = {r["id"]: r for _, r in A3.A2.read_rows(run2)}
        cls.out, cls.pairs, cls.summary = A3.assemble(A3.A2.read_rows(run3), run2rows, qs, by_id)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_every_stored_reply_rebuilds_with_its_own_switch(self):
        self.assertEqual(self.summary["mismatch_ids"], [])
        self.assertEqual(self.summary["rows"], {"on": 4, "off": 2})

    def test_the_rate_counts_dropped_row_facts_in_its_denominator(self):
        """A dropped row fact (rq-2: a tag the passage does not show) counts in the denominator: 1 printed of 2."""
        n = self.summary["new_sets"]
        self.assertEqual(n["per_set"]["dev_rowq"]["on"], {"printed: row form": 1,
                                                          "dropped: row form: row tag not in passage": 1})
        self.assertEqual(n["per_set"]["dev_rowq"]["off"], {"dropped: quote form on a table row": 2})  # the number check
        self.assertEqual((n["on_rate"], n["stop_rule_rate_below_0.9"], n["target_0.95_met"]), (0.5, True, False))

    def test_pairs_take_this_runs_off_else_run2(self):
        by = {p["id"]: p for p in self.pairs}
        self.assertEqual(by["rq-1"]["baseline_source"], "run3_off")
        self.assertEqual(by["rq-1"]["path"], "fact")  # an S1-path pair would say s1 and its gate
        self.assertIn("｜軸 1 ID=5｜", by["rq-1"]["on_reply"])
        self.assertEqual(by["ds2-001"]["baseline_source"], "run2")
        self.assertNotIn("d-1", by)  # a dropped row fact: abstain in both versions, nothing to judge
        self.assertEqual(self.summary["baseline_drift_vs_run2"], {"same as run 2": 2})
        self.assertEqual(self.summary["watch"]["focus"]["ds2-001"]["on_row_printed"], True)
        self.assertEqual(self.summary["latency"]["on"]["p95_all"], 10.0)


if __name__ == "__main__":
    unittest.main()
