"""F2 prototype (env RAG_F2_NAMED_SUBINDEX, default off): only the named sub-index decides 'differs'."""
import unittest
from unittest.mock import patch

import series_check

A = {("zh", "02h"): "09-28", ("zh", "03h"): "0.1us"}
B = {("zh", "02h"): "09-28", ("zh", "03h"): "0.1ms"}


class F2(unittest.TestCase):
    def test_named_subs(self):
        self.assertEqual(series_check.named_subs("1400h Sub-index 02h 是什麼？"), {"02h"})
        self.assertEqual(series_check.named_subs("子索引 3 的值"), {"03h"})
        self.assertEqual(series_check.named_subs("1400h 是什麼？"), set())

    def test_differs_on_named_only(self):
        with patch.object(series_check, "_groups", return_value={"s1": [], "s2": []}), \
             patch.object(series_check, "aligned", side_effect=[A, B, A, B]):
            self.assertFalse(series_check._differs_on("1400h", {"02h"}))
            self.assertTrue(series_check._differs_on("1400h", {"03h"}))


if __name__ == "__main__":
    unittest.main()
