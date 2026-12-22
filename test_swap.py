"""corpus_v3/swap.py: what a swap of manuals must not miss (docs/MANUAL-SWAP.md)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ["DEXRAG_MVP"] = "3"
sys.path.insert(0, str(Path(__file__).resolve().parent / "corpus_v3"))
import swap


def book(*pages):
    return [(n, x) for n, p in enumerate(pages, 1) for x in p]


def states(old, new):
    blocks = swap.align(old, new)
    return swap.page_states(blocks, old, new, max(p for p, _ in old), max(p for p, _ in new))


A = ["1.1 Wiring of the drive", "Connect B+ to the supply", "Connect B- to ground"]
B = ["2.1 Parameters", "04-01 ACC Time 0400h 4000h", "04-02 DEC Time 0401h 4001h"]
C = ["3.1 Alarms", "8 EEP data error", "9 STO safe stop"]


class Pages(unittest.TestCase):
    def test_a_moved_page_is_moved_not_changed(self):
        old, new = states(book(A, B, C), book(A, ["Preface to the parameters"], B, C))
        self.assertEqual((old["2"]["to"], old["3"]["to"]), ([3], [4]))
        self.assertEqual([new[p]["state"] for p in "1234"], ["same", "changed", "moved", "moved"])
        self.assertEqual(new["3"]["from"], [2])

    def test_pages_in_another_order(self):
        old, new = states(book(A, B, C), book(B, A, C))
        self.assertEqual((old["1"]["to"], old["2"]["to"], old["3"]["to"]), ([2], [1], [3]))
        self.assertNotIn("changed", {e["state"] for e in new.values()})

    def test_one_changed_value_is_found_on_its_page_only(self):
        old, new = states(book(A, B, C), book(A, [*B[:2], "04-02 DEC Time 0401h 4002h"], C))
        self.assertEqual([old[p]["state"] for p in "123"], ["same", "changed", "same"])

    def test_two_values_changing_places_are_not_the_same_text(self):
        old, _ = states(book(["3 Y0 output", "4 Y1 output"]), book(["3 Y1 output", "4 Y0 output"]))
        self.assertEqual(old["1"]["state"], "reflow")

    def test_lines_added_to_a_page_touch_it(self):
        old, _ = states(book(A, B, C), book(A, [*B, "04-03 new row"], C))
        self.assertEqual(old["2"]["state"], "changed")

    def test_lines_taken_out_touch_the_old_page(self):
        old, new = states(book(A, B, C), book(A, B[:2], C))
        self.assertEqual([old["2"]["state"], *(new[p]["state"] for p in "123")], ["changed", "same", "changed", "same"])


def item(check, fix, page=2, printed="x"):
    return {"series": "S", "importance": "高", "item": "i", "fix": fix, "places": [{"file": "a.pdf", "page": page, "printed": printed, "check": check}]}


class Errata(unittest.TestCase):
    def one(self, r, new):
        old = book(A, B, C)
        blocks = swap.align(old, new)
        op, _ = swap.page_states(blocks, old, new, 3, max(p for p, _ in new))
        return swap.errata({"k": r}, {"a.pdf": "a"}, {"a": {"old_pages": op, "_lines": (old, new, blocks)}})[0]["state"]

    def test_the_three_answers(self):
        r = item("04-02 DEC Time 0401h", "0402h")
        with_ = lambda x: book(A, [*B[:2], f"04-02 DEC Time {x} 4001h"], C)
        self.assertEqual(self.one(r, with_("0402h")), swap.FIXED)
        self.assertEqual(self.one(r, with_("0403h")), swap.OTHER)
        self.assertEqual(self.one(r, with_("0401h")), swap.SAME)

    def test_a_fix_on_a_moved_page_is_found(self):
        self.assertEqual(self.one(item("04-02 DEC Time 0401h", "0402h"), book(A, ["Preface"], [*B[:2], "04-02 DEC Time 0402h 4001h"], C)), swap.FIXED)

    def test_another_change_in_the_line_does_not_fix_it(self):
        self.assertEqual(self.one(item("04-02 DEC Time 0401h", "0402h"), book(A, [*B[:2], "04-02 DEC Time 0401h 4009h"], C)), swap.SAME)

    def test_a_number_inside_another_is_not_the_fix(self):
        self.assertEqual(swap.errata_state("limit 63,000", "limit 163,00", "63,000", "6,300（63 V）"), swap.OTHER)
        self.assertEqual(swap.errata_state("limit 63,000", "limit 6300", "63,000", "6,300（63 V）"), swap.FIXED)

    def test_what_a_program_cannot_tell_is_for_a_person(self):
        new = book(A, [*B[:2], "04-02 DEC Time 0402h 4001h"], C)
        for fix in (None, "改為 0402h，並補上單位", "0402h／0403h"):
            self.assertEqual(self.one(item("04-02 DEC Time 0401h", fix), new), swap.READ, fix)
        self.assertEqual(self.one(item(None, "9"), new), swap.READ)
        self.assertEqual(self.one(item(None, "9", page=3), new), swap.SAME)

    def test_the_workbook_engineering_sends_back(self):
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "勘誤表"
        for r in ([], [], [], ["編號", "系列", "項目", "正確內容"], [1, "S", "i", "0403h"], [2, "S", "unknown", "1"]):
            ws.append(r or [None])
        with tempfile.TemporaryDirectory() as d:
            wb.save(f"{d}/r.xlsx")
            items, said = {"k": item("x", "0402h")}, io.StringIO()
            with contextlib.redirect_stdout(said):
                swap.returned(Path(f"{d}/r.xlsx"), items)
        self.assertEqual(items["k"]["fix"], "0403h")
        self.assertIn("[2]", said.getvalue())

    def test_a_manual_that_did_not_come_back_is_unchanged(self):
        self.assertEqual(swap.errata({"k": item("x", "y")}, {"a.pdf": "a"}, {})[0]["state"], swap.SAME)


PAGE = {"same": {"state": "same", "to": [1]}, "changed": {"state": "changed", "to": [2]}, "moved": {"state": "moved", "to": [4]}, "look": {"state": "same", "to": [4], "look": True}}
STATES = {"a": {"1": PAGE["same"], "2": PAGE["changed"], "3": PAGE["moved"], "4": PAGE["look"]}}


def ids(rows, products=frozenset(), old=None, new=None):
    old = old or {"a": {1: "one", 2: "two", 3: "three", 4: "four"}}
    return [x["id"] for x in swap.answer_keys([("s", r) for r in rows], STATES, set(products), old, new or old) if x["kind"] != "blind"]


class AnswerKeys(unittest.TestCase):
    def test_every_field_that_cites_a_touched_page_counts(self):
        at = lambda p: {"doc_id": "a", "page": p, "quote": "q"}
        for p in (2, 3, 4):
            for field in ({"gold": [at(p)]}, {"evidence": [at(p)]}, {"trap": at(p)}, {"near": at(p)}, {"distractor_ref": at(p)}, {"deep": [{"x": {"y": [at(p)]}}]}):
                self.assertEqual(ids([{"id": "q", "expected_gate": "PASS", **field}]), ["q"], (p, field))
        self.assertEqual(ids([{"id": "q", "expected_gate": "PASS", "gold": [at(1)]}]), [])
        self.assertEqual(ids([{"id": "q", "expected_gate": "PASS", "gold": [{**at(2), "doc_id": "b"}]}]), [])

    def test_page_ranges(self):
        self.assertEqual(ids([{"id": "q", "expected_gate": "PASS", "gold": [{"doc_id": "a", "pages": [1, 3]}]}]), ["q"])

    def test_a_quotation_that_left_an_untouched_page(self):
        row = {"id": "q", "expected_gate": "PASS", "gold": [{"doc_id": "a", "page": 1, "quote": "one"}]}
        self.assertEqual(ids([row], new={"a": {1: "uno", 2: "two", 3: "three", 4: "four"}}), ["q"])

    def test_questions_the_manual_did_not_answer(self):
        rows = [{"id": "x", "expected_gate": "ABSTAIN", "products": ["DEV"]}, {"id": "y", "expected_gate": "ABSTAIN", "products": ["EV"]}, {"id": "z", "expected_gate": "CLARIFY"}]
        self.assertEqual(ids(rows, {"dev"}), ["x", "z"])

    def test_a_quotation_without_a_page_is_looked_up(self):
        rows = [{"id": "q", "claims": [{"text": "t", "quote": "two"}]}, {"id": "r", "claims": [{"quote": "one"}]}, {"id": "s", "claims": [{"quote": "nowhere"}]}]
        self.assertEqual(ids(rows), ["q"])

    def test_a_key_that_names_no_source_is_reported_as_unseen(self):
        got = swap.answer_keys([("s", {"id": "q", "expected_gate": "PASS", "answer_key": "x"})], STATES, set(), {"a": {}}, {"a": {}})
        self.assertEqual([x["kind"] for x in got], ["blind"])

    def test_sealed_sets_are_never_opened(self):
        opened = {n for n, _ in swap.question_sets()}
        self.assertTrue(opened)
        self.assertFalse([n for n in opened if "holdout" in n or "sealed" in n])


def table(n, title, *rows, doc="a", first=10):
    return {"doc_id": doc, "table": n, "pages": [1, 1], "title": title, "header": "| h |", "rows": [[first + i, r] for i, r in enumerate(rows)]}


class Notes(unittest.TestCase):
    def test_a_note_falls_with_the_manual_it_rests_on(self):
        reg = {d: {"product_id": d.split("-")[0], "source_pdf": f"{d}.X.pdf"} for d in ("bvp-ss-zh", "bvp-ss-en", "bvp-com-en", "dev-com-en")}
        for note, d, other, want in (("[中英版不一致：zh p4 = 1；en p4 = 2]", "bvp-ss-en", "bvp-ss-zh", True), ("[中英版不一致：zh p4 = 1；en p4 = 2]", "bvp-com-en", "bvp-ss-zh", False),
                                     ("[原印 8，依同份 p3 表 9 = XH2- 修正]", "bvp-ss-en", "bvp-ss-zh", False), ("[原印 8，依中文版 p3 修正]", "bvp-ss-en", "bvp-ss-zh", True),
                                     ("[原印 4061h，依 DEV 英文通訊手冊 p46 修正]", "bvp-com-en", "dev-com-en", True), ("[原印 1，依新版規格書 修正]", "bvp-com-en", "bvp-ss-zh", True)):
            self.assertEqual(swap.leans(note, d, other, reg), want, note)


class HighRisk(unittest.TestCase):
    def test_a_class_follows_its_table_and_never_a_changed_one(self):
        old = [table(1, "T", "| x |", "| y |"), table(2, "U", "| z |")]
        entries = [{"doc_id": "a", "table": 1, "dip": [{"line": 11, "text": "| y |"}], "pdo": False}, {"doc_id": "a", "table": 2, "dip": "all", "pdo": False}]
        new = [table(1, "New", "| n |"), table(2, "T", "| x |", "| y |", first=20), table(3, "U", "| other |")]
        kept, lost, todo = swap.carry(entries, old, new, [])
        self.assertEqual([(x["table"], x["dip"]) for x in kept], [(2, [{"line": 21, "text": "| y |"}])])
        self.assertEqual([x["table"] for x in lost], [2])
        self.assertEqual([x["table"] for x in todo], [1, 3])

    def test_answers_settle_the_new_tables(self):
        new = [table(1, "New", "| n |", "| m |"), table(2, "Plain", "| p |")]
        kept, _, todo = swap.carry([], [], new, [{"doc_id": "a", "table": 1, "dip": [11], "why": "w"}, {"doc_id": "a", "table": 2, "none": True}])
        self.assertEqual(todo, [])
        self.assertEqual([(x["table"], x["dip"]) for x in kept], [(1, [{"line": 11, "text": "| m |"}])])


class Numbers(unittest.TestCase):
    PAGE, RUN = "Current 95 Arms\nSupply 12 ~ 70VDC\nPin 9", "Tel 2225-9656"

    def gap(self, src):
        return swap.number_gaps(self.PAGE, self.RUN, src, set())

    def test_a_right_page_is_quiet(self):
        self.assertEqual(self.gap("| Current | 95 Arms |\n| Supply | 12 ~ 70VDC |[原印 7，依同份 p3 修正]\n| Pin | 9 |\nTel 2225-9656"), "")

    def test_a_wrong_value_is_found_even_when_the_page_prints_it_elsewhere(self):
        self.assertEqual(self.gap("Current 96 Arms\nSupply 12 ~ 70VDC\nPin 9"), "頁面有、語料少 95×1；語料有、頁面沒有 96")
        self.assertEqual(self.gap("Current 70 Arms\nSupply 12 ~ 70VDC\nPin 9"), "頁面有、語料少 95×1")

    def test_a_picture_without_text_does_not_count_as_extra(self):
        src = "95 Arms 12 ~ 70VDC 9\n<!-- fig doc_id=a page=1 id=p1-f1 kind=other -->\n[圖] x\n44 V\n<!-- /fig -->\n"
        self.assertEqual(swap.number_gaps(self.PAGE, self.RUN, src, {"p1-f1"}), "")
        self.assertEqual(self.gap(src), "語料有、頁面沒有 44")


class Steps(unittest.TestCase):
    def test_draft_renumbers_a_moved_page_and_lists_the_changed_one(self):
        text = "<!-- page 1 -->\nA\n<!-- page 2 -->\n<!-- fig doc_id=a page=2 id=p2-f1 kind=other -->\n[圖] c\n<!-- /fig -->\n"
        out, todo = swap.draft(text, {"1": {"state": "changed", "from": [1]}, "2": {"state": "changed", "from": []}, "3": {"state": "moved", "from": [2]}})
        self.assertIn("<!-- page 3 -->\n<!-- fig doc_id=a page=3 id=p3-f1 kind=other -->", out)
        self.assertEqual(sorted(todo), ["1", "2"])

    def test_chunks_are_compared_by_text_too(self):
        c = lambda i, t: {"chunk_id": i, "doc_id": "a", "text": t, "pages": [1, 1]}
        got = swap.chunk_changes([c("v1:s0", "x"), c("v1:s1", "y")], [c("v2:s0", "x"), c("v2:s1", "z")])
        self.assertEqual((got["encode"], len(got["added"]), len(got["removed"])), (["v2:s1"], 2, 2))

    def test_a_step_refuses_without_the_one_before(self):
        with tempfile.TemporaryDirectory() as d:
            for step in ("diff", "impact", "register", "gates", "draft", "rebuild", "pin", "verify"):
                a = mock.Mock(work=Path(d), docs=[], skip=[])
                with self.subTest(step), self.assertRaisesRegex(SystemExit, "停止"):
                    getattr(swap, f"step_{step}")(a)

    def test_gates_refuse_a_pdf_the_generator_skipped(self):
        r = mock.Mock(stdout="SKIP a: PDF sha differs\n", stderr="", returncode=0)
        with mock.patch.object(swap.subprocess, "run", return_value=r), self.assertRaisesRegex(SystemExit, "停止"):
            swap.step_gates(mock.Mock(docs=["a"], work=Path("/nowhere")))

    def test_pin_writes_the_new_index_where_the_old_one_was_named(self):
        with tempfile.TemporaryDirectory() as d:
            root, h = Path(d), "0" * 64
            for f in swap.INDEXES:
                (root / f).parent.mkdir(exist_ok=True)
                (root / f).write_text(f)
            (root / "run_tests.py").write_text(f'INDEX_SHA = {{"index_mvp3/chunks.jsonl": "{h}",\n "index/lookup_v3.jsonl": "{h}"}}\nOTHER = "{h}"\n')
            swap.save(root / "w/rebuild.json", {"sha256": {f: swap.sha(root / f) for f in swap.INDEXES}, "hr": {"ok": True}})
            with mock.patch.object(swap, "RAG", root):
                swap.step_pin(mock.Mock(work=root / "w"))
            text = (root / "run_tests.py").read_text()
            self.assertEqual((text.count(h), text.count(swap.sha(root / "index/lookup_v3.jsonl"))), (1, 1))

    def test_the_verdict(self):
        c = lambda e, *bad: {"exit": e, "bad": list(bad), "said": "", "seconds": 0}
        was = {"verify": c(1, "old"), "spec": c(0)}
        for now, hr_ok, want in (({"verify": c(1, "old"), "spec": c(0)}, True, 0), ({"verify": c(1, "old", "new"), "spec": c(0)}, True, 1), ({"verify": c(1, "old"), "spec": c(1)}, True, 1),
                                 ({"verify": c(1, "old"), "tests": c(None)}, True, 3), ({"verify": c(1, "old")}, False, 1), ({"tests": c(1, "x")}, True, 1)):
            self.assertEqual(swap.verdict(was, now, hr_ok)[1], want, now)

    def test_the_test_runner_that_did_not_run_is_not_a_pass(self):
        with mock.patch.object(swap, "run", return_value={"exit": 2, "seconds": 1, "out": "", "err": ""}):
            self.assertIsNone(swap.tests(Path("/nowhere"))["exit"])


if __name__ == "__main__":
    unittest.main()
