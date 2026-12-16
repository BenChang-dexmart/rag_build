"""W0 trace integration with the demo server."""
import importlib.util
import json
import os
import threading
import unittest
from unittest.mock import patch

from test_rowprint import D_ROW, OFF, ON, Q, SW2, mvp4
import test_rownum
import retrieve


@unittest.skipUnless(importlib.util.find_spec("torch"), "demo server requires torch")
class W0Trace(unittest.TestCase):
    def test_trace_keeps_dropped_quote_and_raw_output_and_reply_is_unchanged(self):
        from demo import server
        raw = json.dumps({"status": "answer", "answer_type": "concise",
                          "claims": [{"text": "軸 1 的 ID 為 9。", "passage": 1, "quote": D_ROW}]}, ensure_ascii=False)
        e = server.DemoEngine.__new__(server.DemoEngine)
        e.lock, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), {}, None, "m", "m"
        e.rule = retrieve.Analyzer(retrieve.DEFAULT)
        e.retrieve_chunks = lambda q: (["dev"], [], [SW2])
        e.call_llm = lambda q, messages, schema=None, max_tokens=None: raw
        with patch.dict(os.environ, OFF):
            got = e._ask_fact(Q)
        self.assertEqual(got["reply"], mvp4.ABSTAIN["zh"])
        self.assertEqual(got["trace"]["dropped"][0]["quote"], D_ROW)
        self.assertEqual(got["trace"]["llm_raw"], raw)
        with patch.dict(os.environ, ON):
            got = e._ask_fact(Q)
        self.assertEqual(got["status"], "answer")
        self.assertEqual(got["trace"]["llm_raw"], raw)
        self.assertNotIn("9", got["claims"][0]["text"])
        self.assertNotIn("9", got["reply"])
        self.assertEqual(got["claims"][0]["row"]["pairs"][0], ["軸 1 ID", "5"])

        e.retrieve_chunks = lambda q: ([], [], [])
        inferred = dict(gate="weak_evidence", scope=None, searched=[])
        with patch.dict(os.environ, ON | {"DEXRAG_S1": "1", "DEXRAG_ONESERIES": "0"}), \
                patch("infer_scope.infer", return_value=inferred), \
                patch("infer_scope.s1_passages", return_value=([SW2], [])):
            grouped = e._ask_fact("軸 1 的 ID？")
        self.assertIn("s1", grouped["trace"])
        self.assertNotIn("9", grouped["reply"])
        self.assertTrue(grouped["trace"]["dropped"][0]["reason"].startswith("numbers not in quote"))


@unittest.skipUnless(importlib.util.find_spec("torch"), "demo server requires torch")
class RowNumServer(unittest.TestCase):
    """C (DEXRAG_ROWNUM, test_rownum.py): the fact route's prompt, schema and trace."""

    def engine(self, raw: str, calls: list):
        import threading
        import retrieve
        from demo import server
        e = server.DemoEngine.__new__(server.DemoEngine)
        e.lock, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), {}, None, "m", "m"
        e.rule = retrieve.Analyzer(retrieve.DEFAULT)
        e.retrieve_chunks = lambda q: (["dev"], [], [SW2])
        e.call_llm = lambda q, messages, schema=None, max_tokens=None: calls.append((messages, schema)) or raw
        return e

    def test_the_fact_route_sends_tags_and_the_row_schema_only_with_the_switch(self):
        ps = [SW2]
        raw = json.dumps({"status": "answer", "answer_type": "concise", "claims": [
            test_rownum.row(ps, 1, "dev-ss", 246, "5", ["軸 1 ID"])]}, ensure_ascii=False)
        calls, quoted = [], json.dumps({"status": "answer", "answer_type": "concise", "claims": [
            {"text": "軸 1 的 ID 為 5。", "passage": 1, "quote": D_ROW}]}, ensure_ascii=False)
        with patch.dict(os.environ, test_rownum.OFF):  # off the schema has no row form: the model writes the quote form
            self.engine(quoted, calls)._ask_fact(Q)
        with patch.dict(os.environ, test_rownum.ON):
            got = self.engine(raw, calls)._ask_fact(Q)
        (off_m, off_s), (on_m, on_s) = calls
        self.assertEqual(off_m, mvp4.messages(Q, ps))
        self.assertIsNone(off_s)  # off: no schema argument, call_llm's own default (mvp4.SCHEMA) as before
        self.assertEqual(on_m, mvp4.messages(Q, ps, rows=True))
        self.assertIn("anyOf", json.dumps(on_s))
        self.assertEqual(got["status"], "answer")
        self.assertIn("｜軸 1 ID=5｜", got["reply"])
        self.assertEqual(got["claims"][0]["row"]["line"], 246)
        self.assertEqual(got["trace"]["llm_raw"], raw)

    def test_a_dropped_row_fact_keeps_its_tag_in_the_trace(self):
        raw = json.dumps({"status": "answer", "answer_type": "concise", "claims": [
            {"passage": 1, "row": "R99", "key": "5", "columns": ["軸 1 ID"]}]}, ensure_ascii=False)
        with patch.dict(os.environ, test_rownum.ON):
            got = self.engine(raw, [])._ask_fact(Q)
        self.assertEqual(got["status"], "abstain")
        self.assertEqual(got["trace"]["dropped"][0] | {}, {"reason": "row tag not in passage", "passage": 1, "cite": None,
                                                         "text": None, "quote": None, "row_tag": "R99", "key": "5",
                                                         "columns": ["軸 1 ID"]})


if __name__ == "__main__":
    unittest.main()
