"""B5/B6 on CPU with made-up models (compare_host.fake_models: a fixed score per pair) on the real index: the S1
retrieval encodes a question once and sends the model the same bytes as beb4f2a."""
from __future__ import annotations

import os
import sys
import types
import unittest
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_host  # noqa: E402  (and sys.path)
import infer_scope  # noqa: E402
import mvp3_gpu  # noqa: E402
from demo import server  # noqa: E402

QS = ("驅動器運轉環境的海拔高度上限是多少？", "馬達過負載警報發生時要怎麼排除？", "What is the default baud rate?")


class Retrieval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = compare_host.fake_models()
        cls.engine = server.DemoEngine(**cls.models)
        cls.products = infer_scope.s1_families()[0]

    def setUp(self):
        self.engine._last_lanes = None
        self.models["enc"].calls = 0
        self.models["sc"].sizes.clear()

    def both(self, question):
        """(infer's hits, S1 passages, groups) of one question, always through s1_passages."""
        searched = infer_scope.infer(self.engine, question)["searched"]
        return searched, *infer_scope.s1_passages(self.engine, question)

    def test_the_passages_are_beb4f2as_and_the_question_is_encoded_once(self):
        for q in QS:
            self.engine.retrieve_chunks_for_products = types.MethodType(compare_host.old_for_products, self.engine)
            self.models["enc"].calls = 0
            try:
                old = self.both(q)
            finally:
                del self.engine.retrieve_chunks_for_products
            self.assertEqual(self.models["enc"].calls, len(self.products) + 2)
            self.models["enc"].calls = 0
            new = self.both(q)
            self.assertEqual(self.models["enc"].calls, 1)
            self.assertEqual(new, old)
            self.assertEqual(infer_scope.s1_messages(q, new[1]), infer_scope.s1_messages(q, old[1]))

    def test_another_question_is_encoded_again(self):
        first = self.engine.retrieve_chunks_for_products(QS[0], ["dev"])
        self.engine.retrieve_chunks_for_products(QS[1], ["dev"])
        self.assertEqual(self.engine.retrieve_chunks_for_products(QS[0], ["dev"]), first)
        self.assertEqual(self.models["enc"].calls, 3)

    def test_every_search_reranks_the_same_number_of_pairs_as_before(self):
        self.both(QS[0])
        sizes = [len([c for c in self.engine.chunks if c["product_id"] == f]) for f in self.products]
        self.assertEqual(self.models["sc"].sizes, [mvp3_gpu.N, *[min(mvp3_gpu.N, n) for n in sizes], mvp3_gpu.N])

    def test_the_scripts_pool_cuts_the_product_families_only(self):
        full = self.engine.ix.n
        compare_host.cut_pool(self.engine, 12)
        try:
            self.both(QS[0])
        finally:
            del self.engine.retrieve_chunks_for_products
        self.assertEqual(self.models["sc"].sizes, [full, *[12] * len(self.products), full])
        self.assertEqual(self.engine.ix.n, full)


if __name__ == "__main__":
    unittest.main()
