"""F3 prototype (env RAG_F3_PROTOCOL_MAJORITY, default off): protocol majority in the top 5 beats product_off."""
import os
import unittest
from unittest.mock import patch

import infer_scope


class Eng:
    def retrieve_chunks_for_products(self, q, fams):
        docs = ["c", "c", "c2", "d", "d"]
        return None, None, [{"doc_id": d, "chunk_id": f"{d}:{i}"} for i, d in enumerate(docs)]


MAP = {"c": "canopen", "c2": "canopen", "d": "dev"}


class F3(unittest.TestCase):
    def run_infer(self, flag):
        with patch.dict(os.environ, {"RAG_F3_PROTOCOL_MAJORITY": flag, "DEXRAG_INFER_PRODUCT": ""}), \
             patch.object(infer_scope.retrieve, "doc_products", return_value=MAP), \
             patch.object(infer_scope.reason, "_products_from_passages", return_value=["dev"]), \
             patch.object(infer_scope.reason, "_passages_for_products", side_effect=lambda ps, fs: ps[:3]):
            return infer_scope.infer(Eng(), "q")

    def test_off_product_off(self):
        self.assertEqual(self.run_infer("")["gate"], "product_off")

    def test_on_protocol(self):
        r = self.run_infer("1")
        self.assertEqual((r["gate"], r["families"]), ("protocol", ["canopen"]))

    def test_majority_rule(self):
        self.assertIsNone(infer_scope._protocol_majority(["canopen", "canopen", "dev", "dev", "m1"]))
        self.assertEqual(infer_scope._protocol_majority(["canopen", "cia402", "cia402", "dev", "dev"]), ["canopen", "cia402"])
        self.assertEqual(infer_scope._protocol_majority(["omx"] * 3 + ["dev"] * 2), ["omx"])


if __name__ == "__main__":
    unittest.main()
