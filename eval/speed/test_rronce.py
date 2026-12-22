"""DEXRAG_RRONCE (demo/server.py rerank_once) with made-up models on the real index: s1_passages returns the same
passages from one rerank of the distinct chunks; nothing else reranks differently."""
from __future__ import annotations

import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v1fast"))
import compare_host  # noqa: E402  (and sys.path)
import gpu  # noqa: E402
import infer_scope  # noqa: E402
import mvp3_gpu  # noqa: E402
from demo import server  # noqa: E402

QS = ("驅動器運轉環境的海拔高度上限是多少？", "馬達過負載警報發生時要怎麼排除？", "What is the default baud rate?", "煞車電阻怎麼選？")
ON, OFF = patch.dict(os.environ, {"DEXRAG_RRONCE": "1"}), patch.dict(os.environ, {"DEXRAG_RRONCE": "0"})


class RerankOnce(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models, cls.pairs = compare_host.fake_models(), []
        plain = cls.models["sc"]
        cls.engine = server.DemoEngine(**(cls.models | {"sc": lambda p: cls.pairs.append(p) or plain(p)}))

    def setUp(self):
        self.pairs.clear()

    def both(self, q):
        return infer_scope.infer(self.engine, q), infer_scope.s1_passages(self.engine, q)

    def test_same_passages_and_every_pair_once(self):
        for q in QS:
            self.pairs.clear()
            with OFF:
                old = self.both(q)
            before = [p for call in self.pairs for p in call]
            self.pairs.clear()
            with ON:
                new = self.both(q)
            after = [p for call in self.pairs for p in call]
            self.assertEqual(new, old)
            self.assertEqual(set(after), set(before))
            self.assertLess(len(after), len(before))
            self.assertEqual(len(after), len(set(after)))
            self.assertEqual(len(self.pairs[0]), mvp3_gpu.N)  # infer's own search is as before
            rest = [len(server.TOKENS_RX.findall(d)) for call in self.pairs[1:] for _, d in call]
            self.assertEqual(rest, sorted(rest))
            self.assertEqual({len(c) for c in self.pairs[1:-1]}, {gpu.RR_GPU_BATCH})

    def test_another_questions_scores_are_not_reused(self):
        with OFF:
            old = infer_scope.s1_passages(self.engine, QS[1])
        with ON:
            infer_scope.infer(self.engine, QS[0])
            self.assertEqual(infer_scope.s1_passages(self.engine, QS[1]), old)

    def test_questions_at_once(self):
        with OFF:
            old = [self.both(q) for q in QS]
        with ON, ThreadPoolExecutor(4) as ex:
            self.assertEqual(list(ex.map(self.both, QS * 2)), old * 2)

    def test_a_failed_rerank_leaves_nothing_behind(self):
        with OFF:
            old = self.both(QS[0])
        with ON:
            infer_scope.infer(self.engine, QS[0])
            with patch.object(self.engine, "sc", side_effect=ValueError("non-finite")), self.assertRaises(ValueError):
                infer_scope.s1_passages(self.engine, QS[0])
            self.assertEqual(self.both(QS[0]), old)

    def test_a_named_product_is_searched_as_before(self):
        def named():
            self.pairs.clear()
            return self.engine.retrieve_chunks("EV 的 01-02 參數是什麼？"), self.engine.retrieve_chunks_for_products(QS[0], ["ev"]), list(self.pairs)
        with OFF:
            old = named()
        self.assertTrue(old[0][0])
        with ON:
            self.assertEqual(named(), old)


if __name__ == "__main__":
    unittest.main()
