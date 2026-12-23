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

    def test_what_the_text_layer_does_not_hold_is_never_called_unchanged(self):
        self.assertEqual(self.one(item(None, "9", page=3), book(A, B, C)), swap.READ)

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


def wiring(path, *pins, box=(300, 300), page_two="pump", rule=None):
    """A two-page PDF as the wiring pages are: each page one bitmap whose digits have no text layer. rule: a drawn line."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw
    from PIL import Image, ImageDraw
    doc = pdfium.PdfDocument.new()
    for texts in (pins, [page_two]):
        im = Image.new("RGB", (1000, 1000), "white")
        for i, t in enumerate(texts):
            ImageDraw.Draw(im).text((100, 100 + 60 * i), t, fill="black", font_size=22)
        page, o = doc.new_page(600, 800), pdfium.PdfImage.new(doc)
        o.set_bitmap(pdfium.PdfBitmap.from_pil(im))
        o.set_matrix(pdfium.PdfMatrix().scale(*box).translate(100, 300))
        page.insert_obj(o)
        if rule and texts is pins:
            line = raw.FPDFPageObj_CreateNewRect(*rule)
            raw.FPDFPath_SetDrawMode(line, raw.FPDF_FILLMODE_WINDING, False)
            raw.FPDFPage_InsertObject(page.raw, line)
        page.gen_content()
    doc.save(str(path))
    doc.close()


class Pictures(unittest.TestCase):
    """No word changes in any of these: only the picture tells."""

    def look(self, old, new, figures=("1", "2"), box=(300, 300), rule=None):
        import verify
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            root = Path(d)
            wiring(root / "a.pdf", *old, box=box)
            wiring(root / "b.pdf", *new, box=box, rule=rule)
            swap.save(root / "g/layout.json", {"crop": [40, 780]})
            swap.save(root / "g/figures.json", {"pages": {p: {"figures": [{"id": f"p{p}-f1"}]} for p in figures}})
            pages = {p: {"state": "same", "from": [int(p)]} for p in "12"}
            with mock.patch.object(verify, "bbox_words", return_value=()), mock.patch.object(swap, "fit", return_value=[1, 0, 1, 0]):
                swap.look(root / "a.pdf", root / "b.pdf", root / "g", pages)
        return pages

    def test_one_pin_digit_in_a_bitmap_is_listed(self):
        got = self.look(["CN4 pin 7", "CN4 pin 8"], ["CN4 pin 7", "CN4 pin 9"])
        self.assertLess(got["1"]["picture"], swap.LOOK)  # far below what a threshold can see
        self.assertEqual((got["1"]["look"], got["2"]["look"]), (True, False))

    def test_a_small_picture_counts_too_and_without_a_figure_in_the_gates(self):
        got = self.look(["pin 8"], ["pin 9"], figures=(), box=(60, 60))
        self.assertTrue(got["1"]["look"])

    def test_a_mark_drawn_over_an_unchanged_bitmap_is_listed(self):
        got = self.look(["pin 8"], ["pin 8"], rule=(150, 400, 4, 2))
        self.assertEqual((got["1"]["look"], got["2"]["look"]), (True, False))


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
        kept, lost, todo, _ = swap.carry(entries, old, new, [])
        self.assertEqual([(x["table"], x["dip"]) for x in kept], [(2, [{"line": 21, "text": "| y |"}])])
        self.assertEqual([x["table"] for x in lost], [2])
        self.assertEqual([x["table"] for x in todo], [1, 3])

    def answer(self, t, **said):
        return {**{k: t[k] for k in ("doc_id", "title", "header")}, "rows": [x for _, x in t["rows"]], "why": "w", **said}

    def test_answers_settle_the_new_tables(self):
        new = [table(1, "New", "| n |", "| m |"), table(2, "Plain", "| p |")]
        kept, _, todo, wrong = swap.carry([], [], new, [self.answer(new[0], dip=["| m |"]), self.answer(new[1], none=True)])
        self.assertEqual((todo, wrong), ([], []))
        self.assertEqual([(x["table"], x["dip"]) for x in kept], [(1, [{"line": 11, "text": "| m |"}])])

    def test_an_answer_follows_its_row_when_the_lines_shift(self):
        sw = ("| SW1 | terminal |", "| SW2 | node id |", "| PWR LED | green |")
        first, then = table(4, "Parts", *sw, first=146), table(4, "Parts", *sw, first=145)
        kept, _, todo, wrong = swap.carry([], [], [then], [self.answer(first, dip=list(sw[:2]))])
        self.assertEqual((todo, wrong), ([], []))
        self.assertEqual(kept[0]["dip"], [{"line": 145, "text": sw[0]}, {"line": 146, "text": sw[1]}])

    def test_an_answer_follows_its_table_when_the_numbers_shift(self):
        led, dip = ("LED", "| LED | on |"), ("SW1", "| SW1-1 | ON |")
        answers = [self.answer(table(12, *led), none=True), self.answer(table(13, *dip), dip="all")]
        kept, _, todo, wrong = swap.carry([], [], [table(11, *led), table(12, *dip)], answers)
        self.assertEqual(([(x["table"], x["title"], x["dip"]) for x in kept], todo, wrong), ([(12, "SW1", "all")], [], []))

    def test_an_answer_that_fits_no_table_is_handed_back(self):
        t = table(1, "T", "| x |")
        for bad in (self.answer(table(1, "T", "| y |"), dip="all"), self.answer(t, dip=["| y |"]), self.answer(t, dip="all", why=""), self.answer(t),
                    {"doc_id": "a", "table": 1, "none": True, "why": "the old form, by number"}, {"doc_id": "a", "table": 1, "title": "T", "gone": True, "why": "w"}):
            kept, _, todo, wrong = swap.carry([], [], [t], [bad])
            self.assertEqual((kept, len(todo), [w["answer"] for w in wrong]), ([], 1, [bad]), bad)

    def test_equal_tables_need_an_answer_each(self):
        ts = [table(1, "T", "| x |"), table(2, "T", "| x |", first=30)]
        one, two = self.answer(ts[0], none=True), self.answer(ts[0], dip="all")
        self.assertEqual([len(x) for x in swap.carry([], [], ts, [two])], [0, 0, 2, 1])
        self.assertEqual([x["table"] for x in swap.carry([], [], ts, [one, two])[0]], [2])

    def test_a_registration_that_lost_its_table_waits_for_a_person(self):
        old, entry = table(4, "Switch", "| SW1 |"), {"doc_id": "a", "table": 4, "title": "Switch", "dip": "all", "pdo": False}
        self.assertEqual(swap.carry([entry], [old], [], [])[1], [entry])
        self.assertEqual(swap.carry([entry], [old], [], [{**entry, "gone": True, "why": "the page is gone"}])[1:], ([], [], []))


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
            swap.save(root / "w/rebuild.json", {"sha256": {f: swap.sha(root / f) for f in swap.INDEXES}, "inputs": {}, "hr": {"ok": True}})
            with mock.patch.object(swap, "RAG", root), mock.patch.object(swap, "HERE", root / "corpus_v3"):
                swap.step_pin(mock.Mock(work=root / "w"))
            text = (root / "run_tests.py").read_text()
            self.assertEqual((text.count(h), text.count(swap.sha(root / "index/lookup_v3.jsonl"))), (1, 1))

    def test_nothing_is_written_in_the_main_checkout(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(swap, "RAG", Path(d)), mock.patch.object(swap, "MAIN", Path(d)):
            for step in ("snapshot", "register", "gates", "rebuild", "pin", "verify"):
                with self.subTest(step), mock.patch.object(sys, "argv", ["swap.py", step, "--work", d]), self.assertRaisesRegex(SystemExit, "正式目錄"):
                    swap.main()

    def test_a_snapshot_of_an_edited_corpus_is_refused(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(swap.subprocess, "run", return_value=mock.Mock(stdout=" M corpus_v3/src/a.md\n", returncode=0)):
            with self.assertRaisesRegex(SystemExit, "還沒提交"):
                swap.step_snapshot(mock.Mock(work=Path(d), skip=[]))

    def test_pdf_names_that_hide_a_file_stop_the_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for f, text in (("a/m.pdf", "1"), ("b/m.pdf", "1")):
                swap.save(root / f, text)
            self.assertEqual(list(swap.new_pdfs(root)), ["m.pdf"])
            swap.save(root / "b/m.pdf", "2")
            with self.assertRaisesRegex(SystemExit, "同名"):
                swap.new_pdfs(root)
            swap.save(root / "b/m.pdf", "1")
            swap.save(root / "c/S0595.PDF", "3")
            with self.assertRaisesRegex(SystemExit, "S0595.PDF"):
                swap.new_pdfs(root)

    def test_register_keeps_the_path_it_was_given_and_only_inside_the_checkout(self):
        with tempfile.TemporaryDirectory() as d:
            root, w = Path(d).resolve() / "rag", Path(d).resolve() / "w"
            for f in (root / "new/x.pdf", w / "out.pdf"):
                swap.save(f, "pdf")
            swap.save(root / "corpus_v3/docs.json", {"docs": {"a": {"source_pdf": "../old/a.pdf"}}})
            swap.save(root / "corpus_v3/corpus.json", {"documents": [{"doc_id": "a", "version": "1"}]})
            with mock.patch.object(swap, "RAG", root), mock.patch.object(swap, "HERE", root / "corpus_v3"):
                for f, ok in ((w / "out.pdf", False), (root / "new/x.pdf", True)):
                    swap.save(w / "diff.json", {"docs": {"a": {"status": "有新版", "new_pdf": str(f), "new_sha256": swap.sha(f), "pages": [1, 1], "running": {"added": []}}}})
                    with contextlib.nullcontext() if ok else self.assertRaisesRegex(SystemExit, "不在這個 checkout"):
                        swap.step_register(mock.Mock(work=w))
                    self.assertEqual(swap.docs()["a"]["source_pdf"], "../new/x.pdf" if ok else "../old/a.pdf")

    def test_pairs_are_not_followed_to_where_a_link_points(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.pdf"
            swap.save(f, "pdf")
            with mock.patch.object(Path, "resolve", side_effect=AssertionError("followed")):
                self.assertEqual(swap.pairs_of([f"a={f}"], {"a"}), {"a": f})
            for bad in ("b=" + str(f), f"a={d}/none.pdf"):
                with self.assertRaisesRegex(SystemExit, "--pair"):
                    swap.pairs_of([bad], {"a"})

    def test_the_verdict(self):
        c = lambda e, *bad: {"exit": e, "bad": list(bad), "said": "", "seconds": 0}
        was = {"verify": c(1, "old"), "spec": c(0)}
        for now, hr_ok, want in (({"verify": c(1, "old"), "spec": c(0)}, True, 0), ({"verify": c(1, "old", "new"), "spec": c(0)}, True, 1), ({"verify": c(1, "old"), "spec": c(1)}, True, 1),
                                 ({"verify": c(1, "old"), "tests": c(None)}, True, 3), ({"verify": c(1, "old")}, False, 1), ({"tests": c(1, "x")}, True, 1)):
            self.assertEqual(swap.verdict(was, now, hr_ok)[1], want, now)

    def test_the_test_runner_that_did_not_run_is_not_a_pass(self):
        with mock.patch.object(swap, "run", return_value={"exit": 2, "seconds": 1, "out": "", "err": ""}):
            self.assertIsNone(swap.tests(Path("/nowhere"))["exit"])


FIG = "<!-- fig doc_id=a page=1 id=p1-f1 kind=wiring -->\n[圖] pin {}\n<!-- /fig -->\n"
OLD = f"<!-- page 1 -->\nWiring\n{FIG.format(8)}<!-- page 2 -->\nCurrent 95 Arms\n"


class LeftUndone(unittest.TestCase):
    """verify on a small checkout whose every other check is clean."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "rag"
        self.w, self.here = Path(tmp.name) / "w", self.root / "corpus_v3"
        for p in (mock.patch.object(swap, "RAG", self.root), mock.patch.object(swap, "HERE", self.here), mock.patch.object(swap, "tests", side_effect=lambda *a: dict(self.CLEAN)),
                  mock.patch.object(swap, "checks", side_effect=lambda *a, **k: {"numbers": dict(self.CLEAN)}), contextlib.redirect_stdout(io.StringIO())):
            p.__enter__()
            self.addCleanup(p.__exit__, None, None, None)
        swap.save(self.w / "old/docs.json", {"docs": {"a": {"pdf_sha256": "old"}, "b": {"pdf_sha256": "b"}}})
        swap.save(self.w / "old/src/a.md", OLD)
        swap.save(self.w / "old/checks.json", {"numbers": self.CLEAN})
        swap.save(self.here / "docs.json", {"docs": {"a": {"pdf_sha256": "f" * 64}, "b": {"pdf_sha256": "b"}}})
        for f in swap.INDEXES:
            swap.save(self.root / f, "x")
        self.diff({"1": {"state": "same", "from": [1], "look": True}, "2": {"state": "changed", "from": [2]}})

    CLEAN = {"exit": 0, "seconds": 0, "said": "", "bad": []}

    def diff(self, pages, errata=()):
        swap.save(self.w / "diff.json", {"docs": {"a": {"status": "有新版", "new_sha256": "f" * 64, "new_pages": pages, "running": {"added": []}}}, "errata": list(errata)})

    def verify(self, src):
        """The exit code of verify, and what it lists."""
        swap.save(self.here / "src/a.md", src)
        swap.save(self.w / "rebuild.json", {"sha256": {f: swap.sha(self.root / f) for f in swap.INDEXES}, "inputs": swap.inputs(self.w), "hr": {"ok": True}})
        with self.assertRaises(SystemExit) as end:
            swap.step_verify(mock.Mock(work=self.w, skip=[], lock=None))
        return end.exception.code, swap.load(self.w / "verify.json")["pages"]["bad"]

    def test_a_page_nobody_touched_fails(self):
        code, bad = self.verify(OLD + "\n")
        self.assertEqual((code, [x.split(":")[0] for x in bad]), (1, ["a@ffffffff p1", "a@ffffffff p2"]))

    def test_a_page_that_was_done_passes_and_blank_lines_are_not_work(self):
        done = OLD.replace("95", "85").replace("pin 8", "pin 9")
        self.assertEqual(self.verify(done), (0, []))
        self.assertEqual(self.verify(OLD.replace("95", "85").replace("Wiring", "\nWiring"))[0], 1)

    def test_text_work_does_not_answer_for_the_picture(self):
        self.diff({"1": {"state": "changed", "from": [1], "look": True}})
        self.assertEqual(self.verify(OLD.replace("Wiring", "New wiring"))[0], 1)
        self.assertEqual(self.verify(OLD.replace("pin 8", "pin 9"))[0], 0)

    def test_a_page_a_person_looked_at_passes_only_with_a_reason_and_for_that_pdf(self):
        _, bad = self.verify(OLD)
        for why, want in (("", 1), ("looked at the picture, no change", 0)):
            swap.save(self.w / "pages_seen.json", [{"line": x, "why": why} for x in bad])
            self.assertEqual(self.verify(OLD)[0], want)
        swap.save(self.w / "pages_seen.json", [{"line": x.replace("ffffffff", "00000000"), "why": "an earlier PDF"} for x in bad])
        self.assertEqual(self.verify(OLD)[0], 1)

    def test_an_errata_item_left_to_a_person_is_listed(self):
        self.diff({}, [{"key": "k", "item": "pin 8", "state": swap.READ, "places": [{"doc_id": "a", "page": 1}]}, {"key": "l", "item": "x", "state": swap.FIXED, "places": []}])
        code, bad = self.verify(OLD)
        self.assertEqual((code, len(bad)), (1, 1))
        self.assertIn("pin 8", bad[0])

    def test_a_new_pdf_the_comparison_does_not_hold_fails(self):
        self.diff({})
        swap.save(self.here / "docs.json", {"docs": {"a": {"pdf_sha256": "f" * 64}, "b": {"pdf_sha256": "new"}}})
        self.assertEqual(self.verify(OLD)[0], 1)

    def test_an_input_that_changed_after_the_rebuild_stops_verify_and_pin(self):
        self.verify(OLD)
        for f in (self.here / "corpus.json", self.root / "eval/reason1/spec_parts/bvp.jsonl", self.w / "hr_answers.json"):
            swap.save(f, "{}")
            for step in (swap.step_verify, swap.step_pin):
                with self.subTest(f.name), self.assertRaisesRegex(SystemExit, f.name):
                    step(mock.Mock(work=self.w, skip=[], lock=None))
            f.unlink()


if __name__ == "__main__":
    unittest.main()
