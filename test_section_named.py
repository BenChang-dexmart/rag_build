"""A question that writes a section only the shared manual's general chapters hold says which print of an object it means:
the series are not asked for before the search."""
import os
import threading
import unittest

os.environ.setdefault("DEXRAG_MVP", "3")

import retrieve
import series_check
from demo.server import DemoEngine


class Searched(Exception):
    pass


def ask(question: str) -> dict:
    """The fact route up to the first search after the gate."""
    e = DemoEngine.__new__(DemoEngine)
    rule = retrieve.Analyzer(retrieve.DEFAULT)
    e.lock, e.replay, e.model_name, e.llm_model = threading.Lock(), None, "fake", "fake"
    e.retrieve_chunks = lambda q: (rule.route(q), [], [])

    class Chunks:
        def __getattr__(self, name):
            raise Searched
        __iter__ = __len__ = __getitem__ = lambda self, *a: (_ for _ in ()).throw(Searched())
    e.chunks = Chunks()

    def search(*args, **kwargs):
        raise Searched
    e.retrieve_chunks_for_products = e.call_llm = search
    return e._ask_fact(question)


class SectionNamed(unittest.TestCase):
    def asks(self, question):
        self.assertEqual(ask(question)["trace"]["gate"], "series_differs", question)

    def test_a_general_section_that_prints_the_object_is_searched(self):
        for q in ("MultiCMD PDO Mapping 的 1603h 有幾個項目？", "In the CiA 402 EtherCAT  PDO mapping table, what does 1A03h hold?"):
            with self.assertRaises(Searched, msg=q):
                ask(q)

    def test_everything_else_is_asked_back_as_before(self):
        self.asks("1603h 有幾個項目？")
        self.asks("PDO Mapping 的 1603h 有幾個項目？")  # the series chapters have that heading too
        self.asks("RPDO 1603h 有幾個項目？")  # a term, not a section
        self.asks("MultiCMD PDO Mapping 裡的 1008h 是什麼？")  # that section does not print the object
        self.asks("MultiCMD PDO Mappings2 的 1603h 有幾個項目？")  # not the name itself

    def test_names(self):
        names = series_check.general_sections()
        self.assertIn("multicmd pdo mapping", names)
        self.assertFalse({"pdo mapping", "pdo", "general communication objects", "rpdo"} & names.keys())


if __name__ == "__main__":
    unittest.main()
