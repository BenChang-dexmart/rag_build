"""Answer-1 (spec_answer1 2026-11-23), CPU, no model: A1 series-prefix aliases, A2 Latin/CJK spacing, A3 the scope
of a question that names no product, A4 the fact reply's internal trace. The LLM is a fake; mvp4.answer runs for real."""
from __future__ import annotations

import collections
import json
import os
import re
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
from demo.server import DemoEngine  # noqa: E402

scope_lead = scope.lead

ROOT = Path(__file__).resolve().parent
CHUNKS = {c["chunk_id"]: c for c in map(json.loads, (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines())}
RULE = retrieve.Analyzer(retrieve.DEFAULT)  # as DemoEngine.rule


def chunk(doc: str, text: str) -> dict:
    return next(c for c in CHUNKS.values() if c["doc_id"] == doc and text in c["text"])


SYNC = chunk("canopen-zh", "Sync 同步報文")
OMS2 = chunk("oms2-ss", "Rated supply voltage")
OMS2_B = next(c for c in CHUNKS.values() if c["doc_id"] == "oms2-ss" and c is not OMS2 and c["pages"] != [1, 1])
EV = [c for c in CHUNKS.values() if c["doc_id"].startswith("ev-ss")][:2]
CIA = [c for c in CHUNKS.values() if c["doc_id"] == "cia402"][:2]
SYNC_CLAIM = {"text": "Sync 同步報文的 COB-ID 為 080h。", "quote": "| 080h | CiA301 | Sync 同步報文 | Yes |"}
OMS2_CLAIM = {"text": "額定供電電壓為 24 ~ 48 VDC。", "quote": "| Rated supply voltage | VDC | 24 ~ 48 | 24 ~ 48 |"}


def engine(passages: list[dict], llm: str | None, calls: list | None = None):
    e = DemoEngine.__new__(DemoEngine)
    e.lock, e.rule, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), RULE, {}, None, "m", "m"
    e.retrieve_chunks = lambda q: (RULE.route(q), [], passages) if RULE.route(q) else ([], [], [])
    e.retrieve_chunks_for_products = lambda q, products: (products, [p["chunk_id"] for p in passages], passages)

    def call_llm(q, messages):
        (calls if calls is not None else []).append(messages)
        return llm
    e.call_llm = call_llm
    return e


def llm_answer(claim: dict, passage_no: int) -> str:
    return json.dumps({"status": "answer", "answer_type": "concise", "claims": [claim | {"passage": passage_no}]},
                      ensure_ascii=False)


class A1Aliases(unittest.TestCase):
    def test_series_prefixes_route_to_their_product(self):
        for q, want in [("OMS2C 的額定電流是多少？", ["oms2"]), ("OMS2E 支援 EtherCAT 嗎？", ["oms2"]),
                        ("RMS1E 的工作溫度？", ["rms1"]), ("M1E 用什麼編碼器？", ["m1"]), ("OMJ1E 的峰值電流？", ["omj1e"]),
                        ("What is the peak current of OMS1C?", ["oms1"]), ("LC1R 的電源？", ["lc1"])]:
            self.assertEqual(RULE.route(q), want, q)

    def test_full_models_missing_before_route(self):
        for q, want in [("EVER-N045CQE 的介面？", ["ev"]), ("AFSDR-U1K0RT 功率？", ["afs"]),
                        ("AFSDR-U400RQ 的輸入電壓？", ["afs"]), ("M1E-N016RE 的回授？", ["m1"])]:
            self.assertEqual(RULE.route(q), want, q)

    def test_pin_names_and_plain_words_do_not_route(self):
        for q in ("M1A 接腳怎麼接？", "M1B+ 是哪一腳？", "Have you ever seen this alarm?"):
            self.assertEqual(RULE.route(q), [], q)

    def test_every_added_alias_is_printed_where_the_registry_says(self):
        prods = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
        added = [(a, src) for p in prods.values() for a, src in (p.get("answer1_sources") or {}).items()]
        self.assertGreaterEqual(len(added), 14)
        for alias, src in added:
            path, line = src.rsplit(":", 1)
            text = (ROOT / path).read_text("utf-8").splitlines()[int(line) - 1]
            self.assertRegex(text, r"(?i)(?<![0-9a-z])" + re.escape(alias), src)


class A2Spacing(unittest.TestCase):
    def test_latin_cjk_space_is_optional_both_ways(self):
        for q, want in [("MIT模式的位置範圍是多少？", ["omx"]), ("MIT 模式的位置範圍是多少？", ["omx"]),
                        ("CiA402模式下 controlword 怎麼設？", ["cia402"]), ("CANopen模式怎麼設定？", ["canopen"])]:
            self.assertEqual(RULE.route(q), want, q)
        rx = re.compile(retrieve._phrase("MIT模式"))
        self.assertTrue(rx.search(retrieve.normalize("用 MIT 模式時")))

    def test_spaces_elsewhere_still_count(self):
        rx = re.compile(retrieve._phrase("OMX Series"))
        self.assertTrue(rx.search("omx series"))
        self.assertFalse(rx.search("omxseries"))
        self.assertFalse(re.compile(retrieve._phrase("MIT 模式")).search("submit模式"))  # Latin edge stays a boundary

    def test_dev150_clarify_questions_stay_unrouted(self):
        rows = [json.loads(x) for x in (ROOT / "eval" / "mvp3_dev.jsonl").read_text("utf-8").splitlines() if x.strip()]
        clarify = [r for r in rows if r["expected_gate"] == "CLARIFY"]
        self.assertEqual(len(clarify), 14)
        self.assertEqual([r["id"] for r in clarify if RULE.route(r["question"])], [])


def canopen_chapter(series: str) -> dict:
    return next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and series in (c.get("section_path") or [""])[0])


DEV_OD, M0X_OD, OMSX_OD = canopen_chapter("DEV OD"), canopen_chapter("M0X"), canopen_chapter("OMSX")
OMX = chunk("omx-mit", "MIT")


class A3Scope(unittest.TestCase):
    """Simplify-1 S3 (spec_simplify1 2026-11-24): a question that names nothing is decided by the top passage."""

    def test_a_product_top_passage_asks_back_without_calling_the_model(self):
        for passages in ([OMS2, SYNC, OMS2_B, EV[0], CIA[0]], [OMS2, SYNC, CIA[0], CIA[1], chunk("canopen-zh", "SDO")],
                         [DEV_OD, SYNC, CIA[0]]):  # another series' chapter of the shared manual is a product too
            calls = []
            got = engine(passages, llm_answer(SYNC_CLAIM, 2), calls)._ask_fact("這顆驅動器的額定供電電壓是多少？")
            self.assertEqual((got["status"], got["reply"], got["trace"]["gate"], calls),
                             ("clarify", mvp4.CLARIFY["zh"], "top_product", []))
            self.assertEqual(got["trace"]["top"]["chunk_id"], passages[0]["chunk_id"])

    def test_a_general_top_passage_answers_from_the_protocol_passages_only(self):
        passages = [SYNC, OMS2, chunk("canopen-zh", "SDO"), DEV_OD, EV[0], CIA[0], OMX]
        calls = []
        got = engine(passages, llm_answer(SYNC_CLAIM, 1), calls)._ask_fact("同步報文的 ID 是多少？")
        self.assertEqual(got["status"], "answer", got)
        first = got["reply"].split("\n", 1)[0]
        self.assertIn("推論", first)
        self.assertIn("依 CANopen 手冊", first)  # the manual the claim cites
        self.assertEqual((got["trace"]["gate"], got["trace"]["route"]), ("generic", ["canopen", "cia402"]))
        self.assertEqual(got["trace"]["chunk_ids"], [SYNC["chunk_id"], chunk("canopen-zh", "SDO")["chunk_id"], CIA[0]["chunk_id"]])
        self.assertEqual(got["trace"]["top"], {"chunk_id": SYNC["chunk_id"], "scope": []})
        self.assertEqual(got["state"], {"pending": "同步報文的 ID 是多少？", "candidates": ["canopen"], "inferred": True})
        self.assertEqual(len(calls), 1)
        sent = calls[0][1]["content"]
        for other in (OMS2, DEV_OD, EV[0], OMX):  # the model never sees a product passage or the other group
            self.assertNotIn(other["text"][:60], sent)

    def test_the_lead_names_the_cited_manuals(self):
        self.assertIn("依 CANopen／CiA 402 手冊", scope_lead(["cia402", "canopen"], "zh"))
        self.assertIn("依 MIT 模式（OMX） 手冊", scope_lead(["omx"], "zh"))
        self.assertIn("the CANopen / CiA 402 manual", scope_lead(["canopen", "cia402"], "en"))
        got = engine([SYNC, CIA[0]], llm_answer(SYNC_CLAIM, 1))._ask_fact("What is the ID of the sync message?")
        self.assertEqual(got["status"], "answer", got)
        self.assertTrue(got["reply"].startswith("(Inferred)"))
        self.assertIn("the CANopen manual", got["reply"].split("\n", 1)[0])

    def test_the_two_protocol_groups_do_not_mix(self):
        got = engine([OMX, SYNC, CIA[0]], json.dumps({"status": "insufficient", "claims": []}))._ask_fact("這個多少？")
        self.assertEqual((got["trace"]["gate"], got["trace"]["route"], got["trace"]["chunk_ids"]), ("generic", ["omx"], [OMX["chunk_id"]]))
        got = engine([CIA[0], OMX, SYNC], json.dumps({"status": "insufficient", "claims": []}))._ask_fact("這個多少？")
        self.assertEqual(got["trace"]["chunk_ids"], [CIA[0]["chunk_id"], SYNC["chunk_id"]])

    def test_a_series_chapter_is_used_only_when_the_question_writes_the_series(self):
        passages = [SYNC, M0X_OD, OMSX_OD, DEV_OD]
        ids = lambda q: engine(passages, json.dumps({"status": "insufficient", "claims": []}))._ask_fact(q)["trace"]["chunk_ids"]
        self.assertEqual(ids("心跳物件是哪個索引？"), [SYNC["chunk_id"]])
        self.assertEqual(ids("M0X 的心跳物件是哪個索引？"), [SYNC["chunk_id"], M0X_OD["chunk_id"]])
        self.assertEqual(ids("OMSX 的心跳物件是哪個索引？"), [SYNC["chunk_id"], OMSX_OD["chunk_id"]])
        got = engine([M0X_OD, SYNC], None)._ask_fact("心跳物件是哪個索引？")
        self.assertEqual(got["trace"]["gate"], "top_product")
        got = engine([M0X_OD, SYNC], json.dumps({"status": "insufficient", "claims": []}))._ask_fact("M0X 的心跳物件是哪個索引？")
        self.assertEqual((got["trace"]["gate"], got["trace"]["top"]["scope"]), ("generic", ["series:M0X"]))

    def test_lookup_rows_are_not_the_top_passage(self):
        row = mvp4.passage("L00000", CHUNKS)  # an afs manual row
        got = engine([row, SYNC, OMS2], json.dumps({"status": "insufficient", "claims": []}))._ask_fact("這個多少？")
        self.assertEqual((got["trace"]["gate"], got["trace"]["chunk_ids"]), ("generic", [SYNC["chunk_id"]]))
        got = engine([row], None)._ask_fact("這個多少？")
        self.assertEqual((got["status"], got["trace"]["gate"]), ("clarify", "no_hits"))

    def test_no_sentence_kept_asks_back(self):
        got = engine([SYNC, OMS2], json.dumps({"status": "insufficient", "claims": []}))._ask_fact("額定電流是多少？")
        # the general scope found nothing: the ask-back as before, never an abstain
        self.assertEqual((got["status"], got["reply"]), ("clarify", mvp4.CLARIFY["zh"]))
        self.assertEqual((got["trace"]["gate"], got["trace"]["status"]), ("generic", "abstain"))
        self.assertNotIn("state", got)

    def test_no_hits_asks_back(self):
        calls = []
        got = engine([], llm_answer(SYNC_CLAIM, 1), calls)._ask_fact("請問這個怎麼設定？")
        self.assertEqual((got["reply"], got["trace"]["gate"], got["trace"]["chunk_ids"], calls), (mvp4.CLARIFY["zh"], "no_hits", [], []))

    def test_product_inference_switch_is_gone(self):
        with patch.dict(os.environ, {"DEXRAG_INFER_PRODUCT": "1"}):
            got = engine([OMS2, OMS2_B, SYNC], llm_answer(OMS2_CLAIM, 1))._ask_fact("這顆驅動器的額定供電電壓是多少？")
        self.assertEqual((got["status"], got["trace"]["gate"]), ("clarify", "top_product"))

    def test_a_named_product_does_not_infer(self):
        for q in ("OMS2C 的額定供電電壓是多少？", "MIT模式的位置範圍是多少？"):
            e = engine([OMS2], llm_answer(OMS2_CLAIM, 1))
            e.retrieve_chunks_for_products = lambda *a: self.fail("inference ran for a named product")
            got = e._ask_fact(q)
            self.assertNotIn("推論", got["reply"])
            self.assertIsNone(got["trace"]["gate"])
            self.assertIsNone(got["trace"]["top"])

    def test_a_caller_given_empty_route_still_asks_back(self):
        e = engine([OMS2], llm_answer(OMS2_CLAIM, 1))
        e.retrieve_chunks_for_products = lambda *a: self.fail("inference ran with retrieved given")
        got = e._ask_fact("額定電流是多少？", retrieved=([], [], []))
        self.assertEqual(got["reply"], mvp4.CLARIFY["zh"])


class A4Trace(unittest.TestCase):
    def test_trace_is_extra_and_the_reply_text_is_unchanged(self):
        q = "OMS2C 的額定供電電壓是多少？"
        llm = llm_answer(OMS2_CLAIM, 1)
        bad = json.dumps({"status": "answer", "claims": [OMS2_CLAIM | {"passage": 1}, {"text": "峰值 99 A。", "quote": "99 A", "passage": 1}]},
                         ensure_ascii=False)
        for out in (llm, bad):
            got = engine([OMS2], out)._ask_fact(q)
            direct = mvp4.answer({"id": "live", "question": q}, {"text": out}, [OMS2])
            self.assertEqual((got["status"], got["reply"]), (direct["status"], direct["reply"]))
            self.assertEqual(set(got["trace"]), {"route", "gate", "searched", "top", "chunk_ids", "status", "dropped"})
            self.assertEqual(got["trace"]["route"], ["oms2"])
            self.assertEqual(got["trace"]["chunk_ids"], [OMS2["chunk_id"]])
        self.assertEqual([(d["reason"], d["passage"]) for d in got["trace"]["dropped"]], [("quote not in passage", 1)])
        self.assertNotIn("state", got)

    def test_no_route_trace(self):
        e = engine([], None)
        e.retrieve_chunks_for_products = lambda q, p: (p, [], [])
        got = e._ask_fact("請問這個怎麼設定？")
        self.assertEqual((got["reply"], got["trace"]["gate"], got["trace"]["chunk_ids"]), (mvp4.CLARIFY["zh"], "no_hits", []))


class Batch1SharedManual(unittest.TestCase):
    """Batch-1 b1 (Fable 2026-11-24): a question naming a drive also searches the shared CANopen manual."""

    def test_search_route_adds_canopen_for_a_product_only(self):
        from demo import server
        self.assertEqual(server.search_route(["dev"]), ["dev", "canopen"])
        self.assertEqual(server.search_route(["canopen", "dev"]), ["canopen", "dev"])
        for protocol_only in (["canopen"], ["cia402"], ["omx"], ["canopen", "cia402"]):
            self.assertEqual(server.search_route(protocol_only), protocol_only)

    def test_retrieve_chunks_searches_wider_but_returns_the_named_route(self):
        from demo import server
        e = DemoEngine.__new__(DemoEngine)
        e.rule, e.forced, e.by_id = RULE, [None], CHUNKS
        e.dense, e.colb, e.colb_vecs, e.stored_colb = type("D", (), {"store": {}})(), type("C", (), {"scores": {}})(), None, {}
        e.enc, e.dk = (lambda q: ([0.0], None)), []
        seen = []
        dev = next(c for c in CHUNKS.values() if c["doc_id"] == "dev-um-zh")
        cano = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh")

        bvp_od = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and "BVP" in (c.get("section_path") or [""])[0])

        def search(q, k):
            seen.append(list(e.forced[0]))
            return [(2.0, bvp_od), (1.0, cano), (1.0, dev), (0.5, cano)]
        e.ix = type("I", (), {"search": staticmethod(search)})()
        route, ids, passages = server.DemoEngine.retrieve_chunks(e, "DEV 的 heartbeat 物件是哪個索引？")
        self.assertEqual((route, seen), (["dev"], [["dev", "canopen"]]))
        self.assertEqual(ids[0].split("+")[0], dev["chunk_id"])  # equal score: the drive's own manual first
        self.assertNotIn(bvp_od["chunk_id"], {c for x in ids for c in x.split("+")})  # another product's OD chapter
        self.assertEqual(e.forced[0], None)

    def test_other_products_chapters_of_the_shared_manual_are_left_out(self):
        tops = {c["section_path"][0]: c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and c.get("section_path")}
        sdo = next(c for t, c in tops.items() if "SDO" in t)
        self.assertTrue(scope.in_scope(DEV_OD, scope.named("DEV 的心跳？", ["dev"])))
        self.assertFalse(scope.in_scope(DEV_OD, scope.named("EV 的心跳？", ["ev"])))
        self.assertTrue(scope.in_scope(OMSX_OD, scope.named("OMS1 的心跳？", ["oms1"])))
        self.assertFalse(scope.in_scope(OMSX_OD, scope.named("OMS2 的心跳？", ["oms2"])))  # OMSX -> oms2 is not printed: UNKNOWN
        self.assertFalse(scope.in_scope(M0X_OD, scope.named("M1 的心跳？", ["m1"])))
        self.assertTrue(scope.in_scope(sdo, scope.named("EV 的 SDO？", ["ev"])))
        # Simplify-1: a protocol named beside the product no longer opens the whole manual
        self.assertFalse(scope.in_scope(DEV_OD, scope.named("EV 的 CANopen 心跳？", ["canopen", "ev"])))

    def test_a_product_with_canopen_named_still_leaves_out_other_chapters_and_lookup_rows(self):
        from demo import server
        e = DemoEngine.__new__(DemoEngine)
        e.rule, e.forced, e.by_id = RULE, [None], CHUNKS
        e.dense, e.colb, e.colb_vecs, e.stored_colb = type("D", (), {"store": {}})(), type("C", (), {"scores": {}})(), None, {}
        e.enc, e.dk = (lambda q: ([0.0], None)), []
        bvp_od = canopen_chapter("BVP")
        e.ix = type("I", (), {"search": staticmethod(lambda q, k: [(2.0, bvp_od), (1.5, SYNC), (1.0, DEV_OD)])})()
        rows = {r: mvp4.passage(r, CHUNKS) for r in mvp4.lookup_recs() if r.startswith("L")}
        bvp_row = next(r for r, x in rows.items() if x["doc_id"] == "canopen-zh" and "series:BVP" in scope.passage_scope(x))
        dev_row = next(r for r, x in rows.items() if x["doc_id"] == "canopen-zh" and "series:DEV" in scope.passage_scope(x))
        def exact(q, route, ids, by_id, keep=None):  # the rows the lookup finds; S2 passes keep
            return [x for x in (bvp_row, dev_row) if keep is None or keep(x)]
        with patch.object(mvp4, "exact", exact):
            route, ids, _ = server.DemoEngine.retrieve_chunks(e, "DEV 的 CANopen heartbeat 物件是哪個索引？")
        self.assertEqual(route, ["canopen", "dev"])
        parts = {c for x in ids for c in x.split("+")}
        self.assertNotIn(bvp_od["chunk_id"], parts)
        self.assertNotIn(bvp_row, ids)
        self.assertIn(dev_row, ids)
        self.assertTrue({SYNC["chunk_id"], DEV_OD["chunk_id"]} <= parts)

    def test_lookup_rows_left_out_take_no_place(self):
        q = "CANopen 文件裡 BVP 的 3001h:01h 對應參數 01-01，Modbus address 是多少？"
        route, names = RULE.route(q), scope.named(q, RULE.route(q))
        self.assertEqual(route, ["bvp", "canopen"])
        keep = lambda x: scope.in_scope(mvp4.passage(x, CHUNKS), names)  # noqa: E731
        self.assertEqual(mvp4.exact(q, route, [], CHUNKS, None), mvp4.exact(q, route, [], CHUNKS))  # default: as before
        everything = mvp4.exact(q, route, [], CHUNKS)
        with patch.object(mvp4, "LOOKUP_MAX", 1000):
            candidates = mvp4.exact(q, route, [], CHUNKS)
        inside = [x for x in candidates if keep(x)]
        self.assertTrue(len(inside) >= mvp4.LOOKUP_MAX and len(inside) < len(candidates))  # the case is real
        got = mvp4.exact(q, route, [], CHUNKS, keep)
        self.assertEqual(len(got), mvp4.LOOKUP_MAX)
        self.assertTrue(all(keep(x) for x in got))
        self.assertNotEqual(got, [x for x in everything if keep(x)])  # cut-then-filter would have lost places

    def test_protocol_only_routes_are_not_filtered(self):
        from demo import server
        e = DemoEngine.__new__(DemoEngine)
        e.rule, e.forced, e.by_id = RULE, [None], CHUNKS
        e.dense, e.colb, e.colb_vecs, e.stored_colb = type("D", (), {"store": {}})(), type("C", (), {"scores": {}})(), None, {}
        e.enc, e.dk = (lambda q: ([0.0], None)), []
        seen = []
        bvp_od = canopen_chapter("BVP")

        def search(q, k):
            seen.append(k)
            return [(2.0, bvp_od), (1.5, SYNC)]
        e.ix = type("I", (), {"search": staticmethod(search)})()
        route, ids, _ = server.DemoEngine.retrieve_chunks(e, "CANopen 的 heartbeat 物件是哪個索引？")
        self.assertEqual((route, seen), (["canopen"], [10]))
        self.assertIn(bvp_od["chunk_id"], {c for x in ids for c in x.split("+")})

    def test_the_protocol_families_are_defined_once(self):
        import reason
        from demo import server
        self.assertIs(reason._NON_PRODUCT_FAMILIES, scope.PROTOCOL_FAMILIES)
        self.assertFalse(hasattr(server, "PROTOCOL_FAMILIES"))
        self.assertFalse(hasattr(server, "shared_passage_ok"))


    def test_equal_scores_put_the_own_manual_first_and_keep_the_rest(self):
        from demo import server
        a, b, c = {"product_id": "canopen", "n": 1}, {"product_id": "dev", "n": 2}, {"product_id": "canopen", "n": 3}
        got = server.own_manual_first([(2.0, a), (2.0, b), (1.0, c), (0.5, b)], ["dev"])
        self.assertEqual([h[1]["n"] for h in got], [2, 1, 3, 2])


class ScopeProperty(unittest.TestCase):
    """Simplify-1 section 5.5, every chunk and every Lookup row: for each registry product F, in_scope(x, {F}) holds only
    for F's own manual, a general chapter of a protocol manual, or a series chapter that maps to F; with nothing named,
    only for the general chapters."""

    def test_every_passage(self):
        prods = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
        chapters = prods["canopen"]["product_chapters"]
        families = sorted(set(retrieve.doc_products().values()) - scope.PROTOCOL_FAMILIES)
        self.assertGreaterEqual(len(families), 8)
        self.assertTrue(set(families) <= set(prods))
        passages = list(CHUNKS.values()) + [mvp4.passage(r, CHUNKS) for r in mvp4.lookup_recs()]
        counts = collections.Counter()
        for x in passages:
            fam = retrieve.doc_products()[x["doc_id"]]
            series = [n for n in chapters if re.search(rf"(?<![0-9A-Za-z]){re.escape(n)}(?![0-9A-Za-z])", (x.get("section_path") or [""])[0])]
            general = fam in scope.PROTOCOL_FAMILIES and not series and not (fam == "canopen" and x["chunk_id"].startswith("L")
                                                                              and scope.passage_scope(x))
            self.assertEqual(scope.in_scope(x, frozenset()), general, x["chunk_id"])
            for f in families:
                allowed = fam == f or general or (fam == "canopen" and (
                    any(f in chapters[n] for n in series) or (x["chunk_id"].startswith("L") and f in scope.passage_scope(x))))
                self.assertEqual(scope.in_scope(x, frozenset({f})), allowed, (x["chunk_id"], f))
                counts[(f, fam == f, general)] += scope.in_scope(x, frozenset({f}))
        self.assertTrue(all(counts[(f, True, False)] > 0 for f in families))
        self.assertEqual(sum(scope.in_scope(x, frozenset({"m1"})) and "series:M0X" in scope.passage_scope(x) for x in passages), 0)

    def test_a_lookup_row_takes_the_scope_of_its_page(self):
        for r in mvp4.lookup_recs():
            x = mvp4.passage(r, CHUNKS)
            on_page = [c for c in CHUNKS.values() if c["doc_id"] == x["doc_id"] and c["pages"][0] <= x["pages"][0] <= c["pages"][-1]]
            self.assertTrue(on_page, r)
            self.assertEqual(scope.passage_scope(x), frozenset().union(*map(scope.passage_scope, on_page)), r)


class Batch1ProtocolCodes(unittest.TestCase):
    """Batch-1 d1: codes printed in the protocol manuals like a model name do not route to that product."""

    def test_protocol_codes_do_not_route(self):
        for q in ("DEV 的 EMCY 最後兩個 byte 的 M1 與 M2 alarm code 是什麼？", "controlword 的 EV (bit 1) 代表什麼？",
                  "EV(bit 1) 要設成多少才能 switch on？", "物件 M1 馬達轉向怎麼設？", "What do the M1 and M2 alarm codes mean?"):
            self.assertNotIn("m1", RULE.route(q), q)
            self.assertNotIn("ev", RULE.route(q), q)
        self.assertEqual(RULE.route("DEV 的 EMCY 最後兩個 byte 的 M1 與 M2 alarm code 是什麼？"), ["dev"])

    def test_the_products_still_route(self):
        for q, want in (("M1 的額定電流？", ["m1"]), ("M1E 用什麼編碼器？", ["m1"]), ("M1 的 alarm code 有哪些？", ["m1"]),
                        ("EV 的 bit rate 是多少？", ["ev"]), ("EVER-N045CQE 的介面？", ["ev"]), ("EV 位元速率是多少？", ["ev"]),
                        ("controlword 在 EV 上要怎麼設定？", ["ev"]), ("6040h EV 支援嗎？", ["ev"]),
                        ("EV 驅動器支援 CANopen 嗎？", ["canopen", "ev"])):
            self.assertEqual(RULE.route(q), want, q)

    def test_each_excluded_code_is_printed_in_a_protocol_manual(self):
        texts = [retrieve.normalize(c["text"]) for c in CHUNKS.values() if c["doc_id"] in ("canopen-zh", "canopen-en", "cia402")]
        prods = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
        self.assertEqual(sorted(retrieve.route_excludes()), ["ev", "m1"])
        for product in ("ev", "m1"):
            for part in prods[product]["route_exclude"]:  # each pattern on its own
                self.assertTrue(any(re.search(part, t) for t in texts), (product, part))


if __name__ == "__main__":
    unittest.main()
