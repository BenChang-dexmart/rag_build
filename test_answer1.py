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


ROOT = Path(__file__).resolve().parent
CHUNKS = {c["chunk_id"]: c for c in map(json.loads, (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines())}
RULE = retrieve.Analyzer(retrieve.DEFAULT)  # as DemoEngine.rule
SERVED = retrieve.load_chunks()  # DemoEngine.chunks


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
    e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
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

    def test_m0x_is_m1(self):  # operator 2026-12-21
        for q in ("M0X 電流多少", "m0x的額定電流", "What is the rated current of M0X?"):
            self.assertEqual(RULE.route(q), RULE.route(q.replace("M0X", "M1").replace("m0x", "M1")), q)
            self.assertEqual(RULE.route(q), ["m1"], q)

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


ON = {"DEXRAG_INFER_PRODUCT": "1"}


@patch.dict(os.environ, {"DEXRAG_S1": "0"})  # the pre-S1 path (S1 is on by default since S4; test_s1_gate.py covers it)
class A3Scope(unittest.TestCase):
    def test_product_inference_is_off_by_default_and_asks_back(self):
        passages = [OMS2, SYNC, OMS2_B, EV[0], CIA[0]]
        calls = []
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEXRAG_INFER_PRODUCT", None)
            got = engine(passages, llm_answer(OMS2_CLAIM, 1), calls)._ask_fact("這顆驅動器的額定供電電壓是多少？")
        self.assertEqual((got["status"], got["reply"], got["trace"]["gate"], calls),
                         ("clarify", mvp4.CLARIFY["zh"], "product_off", []))

    @patch.dict(os.environ, ON)
    def test_one_product_answers_with_the_inferred_line_first(self):
        passages = [OMS2, SYNC, OMS2_B, EV[0], CIA[0]]  # oms2 twice in the top five, every other family once
        calls = []
        got = engine(passages, llm_answer(OMS2_CLAIM, 1), calls)._ask_fact("這顆驅動器的額定供電電壓是多少？")
        self.assertEqual(got["status"], "answer", got)
        first = got["reply"].split("\n", 1)[0]
        self.assertIn("推論", first)
        self.assertIn("OMS2 系列", first)
        self.assertEqual(set(got["trace"]["chunk_ids"]), {OMS2["chunk_id"], OMS2_B["chunk_id"]})
        self.assertEqual(got["trace"]["gate"], "product")
        self.assertEqual(got["state"], {"pending": "這顆驅動器的額定供電電壓是多少？", "candidates": ["oms2"], "inferred": True})
        self.assertEqual(len(calls), 1)

    def test_one_protocol_manual_answers_from_it(self):
        passages = [SYNC, chunk("canopen-zh", "SDO"), OMS2, EV[0], chunk("rms1-ss-en", "RMS1")]
        got = engine(passages, llm_answer(SYNC_CLAIM, 1))._ask_fact("同步報文的 ID 是多少？")
        self.assertEqual(got["status"], "answer", got)
        first = got["reply"].split("\n", 1)[0]
        self.assertIn("推論", first)
        self.assertIn("CANopen 手冊", first)
        self.assertEqual(got["trace"]["gate"], "protocol")
        self.assertEqual(got["trace"]["route"], ["canopen"])

    def test_canopen_and_cia402_are_one_protocol_scope(self):
        # Batch-1 a3: the two manuals side by side are one scope, both manuals' passages go to the model
        for passages in ([SYNC, CIA[0], OMS2, EV[0], CIA[1]], [SYNC, CIA[0], OMS2, EV[0], chunk("rms1-ss-en", "RMS1")],
                         [SYNC, chunk("canopen-zh", "SDO"), CIA[0], CIA[1], OMS2]):
            got = engine(passages, llm_answer(SYNC_CLAIM, 1))._ask_fact("同步報文的 ID 是多少？")
            self.assertEqual(got["status"], "answer", got)
            first = got["reply"].split("\n", 1)[0]
            self.assertIn("推論", first)
            self.assertIn("CANopen／CiA 402 手冊", first)
            self.assertEqual((got["trace"]["gate"], got["trace"]["route"]), ("protocol", ["canopen", "cia402"]))
            self.assertEqual(set(got["trace"]["chunk_ids"]),
                             {p["chunk_id"] for p in passages if p["doc_id"] in ("canopen-zh", "cia402")})
            self.assertEqual(got["state"]["candidates"], ["canopen", "cia402"])
        got = engine([SYNC, CIA[0], OMS2, EV[0], CIA[1]], llm_answer(SYNC_CLAIM, 1))._ask_fact("What is the sync ID?")
        self.assertIn("CANopen / CiA 402 manual", got["reply"].split("\n", 1)[0])

    def test_merged_scope_needs_no_mit_manual_and_no_product_majority(self):
        omx = chunk("omx-mit", "MIT")
        for passages, gate in (([SYNC, CIA[0], omx, OMS2, EV[0]], "weak_evidence"),
                               ([SYNC, CIA[0], OMS2, OMS2_B, EV[0]], "product_off")):
            calls = []
            got = engine(passages, llm_answer(SYNC_CLAIM, 1), calls)._ask_fact("這個多少？")
            self.assertEqual((got["status"], got["trace"]["gate"], calls), ("clarify", gate, []))

    def test_english_inferred_line_says_inferred(self):
        passages = [SYNC, chunk("canopen-zh", "SDO"), OMS2, EV[0], CIA[0]]
        got = engine(passages, llm_answer(SYNC_CLAIM, 1))._ask_fact("What is the ID of the sync message?")
        self.assertEqual(got["status"], "answer", got)
        self.assertTrue(got["reply"].startswith("(Inferred)"))

    def test_two_products_ask_back_without_calling_the_model(self):
        passages = [OMS2, EV[0], OMS2_B, EV[1], SYNC]
        calls = []
        got = engine(passages, llm_answer(OMS2_CLAIM, 1), calls)._ask_fact("額定電流是多少？")
        self.assertEqual((got["status"], got["reply"]), ("clarify", mvp4.CLARIFY["zh"]))
        self.assertEqual((got["trace"]["gate"], calls), ("multi_product", []))

    @patch.dict(os.environ, ON)
    def test_an_inferred_scope_without_an_answer_asks_back(self):
        passages = [SYNC, OMS2, chunk("canopen-zh", "SDO"), OMS2_B, EV[0]]
        got = engine(passages, json.dumps({"status": "insufficient", "claims": []}))._ask_fact("額定電流是多少？")
        # inferred oms2, the model found nothing: the ask-back as before, never an abstain
        self.assertEqual((got["status"], got["reply"]), ("clarify", mvp4.CLARIFY["zh"]))
        self.assertEqual((got["trace"]["gate"], got["trace"]["status"]), ("product", "abstain"))

    def test_scattered_evidence_asks_back(self):
        passages = [OMS2, EV[0], SYNC, chunk("omx-mit", "MIT"), chunk("rms1-ss-en", "RMS1")]
        got = engine(passages, llm_answer(OMS2_CLAIM, 1))._ask_fact("這個多少？")
        self.assertEqual((got["status"], got["trace"]["gate"]), ("clarify", "weak_evidence"))

    def test_a_named_product_does_not_infer(self):
        for q in ("OMS2C 的額定供電電壓是多少？", "MIT模式的位置範圍是多少？"):
            e = engine([OMS2], llm_answer(OMS2_CLAIM, 1))
            e.retrieve_chunks_for_products = lambda *a: self.fail("inference ran for a named product")
            got = e._ask_fact(q)
            self.assertNotIn("推論", got["reply"])
            self.assertIsNone(got["trace"]["gate"])

    def test_a_caller_given_empty_route_still_asks_back(self):
        e = engine([OMS2], llm_answer(OMS2_CLAIM, 1))
        e.retrieve_chunks_for_products = lambda *a: self.fail("inference ran with retrieved given")
        got = e._ask_fact("額定電流是多少？", retrieved=([], [], []))
        self.assertEqual(got["reply"], mvp4.CLARIFY["zh"])


@patch.dict(os.environ, {"DEXRAG_S1": "0"})  # the pre-S1 path (S1 is on by default since S4; test_s1_gate.py covers it)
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
            self.assertEqual(set(got["trace"]), {"route", "gate", "searched", "chunk_ids", "status", "dropped", "llm_raw"})
            self.assertEqual(got["trace"]["llm_raw"], out)  # W0 (fable-gate3-pivot.md 三): the model's raw output
            self.assertEqual(got["trace"]["route"], ["oms2"])
            self.assertEqual(got["trace"]["chunk_ids"], [OMS2["chunk_id"]])
        self.assertEqual([(d["reason"], d["passage"], d["quote"]) for d in got["trace"]["dropped"]],
                         [("quote not in passage", 1, "99 A")])  # W0: the dropped claim's quote
        self.assertNotIn("state", got)

    def test_a_recomputed_claim_carries_its_formula_out(self):
        """Batch 2: a claim the number check released by recomputing its formula says so in the reply's claims (the
        GPU rows record it); a plain claim carries no such field; the reply text is mvp4's."""
        q = "OMS2C 的額定供電電壓上限乘以 2 是多少？"
        calc = {"text": "48 V × 2 = 96 V。", "quote": OMS2_CLAIM["quote"]}
        got = engine([OMS2], llm_answer(calc, 1))._ask_fact(q)
        self.assertEqual(got["claims"][0]["computed"], [{"formula": "48 V × 2 = 96 V", "value": 96}])
        self.assertEqual(got["reply"], mvp4.answer({"id": "live", "question": q}, {"text": llm_answer(calc, 1)}, [OMS2])["reply"])
        got = engine([OMS2], llm_answer(OMS2_CLAIM, 1))._ask_fact("OMS2C 的額定供電電壓是多少？")
        self.assertNotIn("computed", got["claims"][0])

    def test_no_route_trace(self):
        e = engine([], None)
        e.retrieve_chunks_for_products = lambda q, p: (p, [], [])
        got = e._ask_fact("請問這個怎麼設定？")
        self.assertEqual((got["reply"], got["trace"]["gate"], got["trace"]["chunk_ids"]), (mvp4.CLARIFY["zh"], "weak_evidence", []))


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
        e.lock = threading.RLock()  # retrieve_chunks takes it itself (one search at a time)
        e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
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
        # operator 2026-12-21: OMSX = OMS1 and OMS2, M0X = M1
        self.assertTrue(scope.in_scope(OMSX_OD, scope.named("OMS2 的心跳？", ["oms2"])))
        self.assertTrue(scope.in_scope(M0X_OD, scope.named("M1 的心跳？", ["m1"])))
        for od, others in ((OMSX_OD, ("m1", "dev", "bvp", "omj1e", "rms1")), (M0X_OD, ("oms1", "oms2", "dev", "bvp", "ev"))):
            for f in others:
                self.assertFalse(scope.in_scope(od, scope.named("心跳？", [f])), f)
        self.assertTrue(scope.in_scope(sdo, scope.named("EV 的 SDO？", ["ev"])))
        # Simplify-1: a protocol named beside the product no longer opens the whole manual
        self.assertFalse(scope.in_scope(DEV_OD, scope.named("EV 的 CANopen 心跳？", ["canopen", "ev"])))

    def test_a_product_with_canopen_named_still_leaves_out_other_chapters_and_lookup_rows(self):
        from demo import server
        e = DemoEngine.__new__(DemoEngine)
        e.lock = threading.RLock()  # retrieve_chunks takes it itself (one search at a time)
        e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
        e.rule, e.forced, e.by_id = RULE, [None], CHUNKS
        e.dense, e.colb, e.colb_vecs, e.stored_colb = type("D", (), {"store": {}})(), type("C", (), {"scores": {}})(), None, {}
        e.enc, e.dk = (lambda q: ([0.0], None)), []
        bvp_od = canopen_chapter("BVP")
        e.ix = type("I", (), {"search": staticmethod(lambda q, k: [(2.0, bvp_od), (1.5, SYNC), (1.0, DEV_OD)])})()
        rows = {r: mvp4.passage(r, CHUNKS) for r in mvp4.lookup_recs() if r.startswith("L")}
        bvp_row = next(r for r, x in rows.items() if x["doc_id"] == "canopen-zh" and "series:BVP" in scope.passage_scope(x))
        dev_row = next(r for r, x in rows.items() if x["doc_id"] == "canopen-zh" and "series:DEV" in scope.passage_scope(x))
        def exact(q, route, ids, by_id, keep=None, series_first=False):  # the rows the lookup finds; S2 passes keep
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
        e.lock = threading.RLock()  # retrieve_chunks takes it itself (one search at a time)
        e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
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


def lookup_row(doc: str, key: str, cell: str) -> str:
    """The Lookup row id of `doc` keyed by `key` whose cells hold `cell`."""
    return next(r for r, x in mvp4.lookup_recs().items() if x["doc_id"] == doc and key in x["key"] and cell in x["row"])



class FactTable1Labels(unittest.TestCase):
    """Fact-Table-1 FT-1 (docs/briefs/2026-11-24/spec_facttable1.md): series labels and 欄名=值 for the model only."""

    def test_ft1_lookup_row_shows_its_series_and_cells_but_check_matches_the_row_only(self):
        rid = lookup_row("canopen-zh", "1601h", "30520108h")
        p = mvp4.passage(rid, CHUNKS)
        text = mvp4.messages("DEV 的 1601h 預設映射？", [p, SYNC])[1]["content"]
        self.assertIn("[適用：DEV 系列｜第 9 章 DEV OD]\n| Index | Description |", text)
        self.assertIn("Index=1601h；Description=RPDO2 Mapping；Sub-Index=01h；", text)
        self.assertIn("｜適用：CANopen 手冊通用章（DEV、BVP、M0X、OMSX）\n", text)  # a general chunk of the shared manual
        self.assertNotIn("適用", p["text"])  # the passage text, which check matches, is the manual's
        row = {"text": "1601h Sub-Index 01h 的參考值為 30520108h。", "passage": 1}
        self.assertIsInstance(mvp4.check(row | {"quote": "| 1601h | RPDO2 Mapping | 01h | Read/Write | unsigned32 | 30520108h |"}, [p]), tuple)
        for line in ("參考值=30520108h", "[適用：DEV 系列｜第 9 章 DEV OD]"):  # prompt rule 8: never the added lines
            self.assertEqual(mvp4.check(row | {"quote": line}, [p]), "quote not in passage")

    def test_ft1_column_pairs_under_a_two_row_header(self):
        # bvp-com-en 1400h: header Bit 15..8, the Lower row's own sub-header (L00010) says Bit 7..0, so L00011 must not
        # print Bit 15=NET-X7 (reviews/2026-11-24-FactTable1-code.md). Data-Fix-1 DA-04 (expectation changed): the
        # sub-header row is no record any more and L00011 pairs its cells with the sub-header's names, Bit 7=NET-X7.
        recs = mvp4.lookup_recs()
        self.assertNotIn("L00010", recs)
        self.assertEqual(recs["L00011"]["row"][2], "NET-X7")
        self.assertNotIn("L00011", mvp4.no_pairs())
        text = mvp4.messages("BVP 1400h 的 NET-X7 在哪個 bit？", [mvp4.passage("L00011", CHUNKS)])[1]["content"]
        self.assertIn("Bit 7=NET-X7", text)
        self.assertNotIn("Bit 15=NET-X7", text)
        # review 2026-11-25 🟡: the table text shows the printed sub-header (Bit 7 … Bit 0) right above the Lower row,
        # so the header lines never contradict the 欄名=值 line; `header` metadata stays as printed
        lines = mvp4.passage("L00011", CHUNKS)["text"].split("\n")
        self.assertIn("Bit 15", lines[0])
        self.assertEqual(lines[1], "| 1400h | Lower | Bit 7 | Bit 6 | Bit 5 | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |")
        self.assertTrue(lines[2].startswith("| 1400h | Lower | NET-X7 |"))
        self.assertIn("Bit 15", recs["L00011"]["header"][2])
        for rid, r in recs.items():  # every row named from a sub-header shows that sub-header above it
            if r.get("subhead"):
                self.assertEqual(mvp4.passage(rid, CHUNKS)["text"].split("\n")[1], "| " + " | ".join(r["subhead"]) + " |")
        claim = {"passage": 1, "quote": "| 1400h | Lower | NET-X7 | NET-X6 |", "text": "見手冊"}
        self.assertIsInstance(mvp4.check(claim, [mvp4.passage("L00011", CHUNKS)]), tuple)
        self.assertNotIn(lookup_row("canopen-zh", "1601h", "30520108h"), mvp4.no_pairs())  # a one-row header keeps it

    def test_datafix1_lookup_rows_merged_numbered_and_noted(self):
        # DA-05/06: a row split over a page break is one record with both pages and each page's printed part
        merged = [r for r in mvp4.lookup_recs().values() if r.get("pages")]
        self.assertTrue(merged)
        for r in merged:
            self.assertEqual(r["pages"], [r["page"], r["page"] + 1])
            self.assertEqual([p["page"] for p in r["parts"]], r["pages"])
        bvp = [r for r in merged if r["doc_id"] == "bvp-com-en" and "09-27" in r["key"]]
        self.assertTrue(any("15= ASYNC 1000ms" in " ".join(r["row"]) for r in bvp))
        # DA-07: repeated column names are numbered, never printed twice in one 欄名=值 line
        for r in mvp4.lookup_recs().values():
            names = [x for x in r.get("names") or r["header"] if x]
            if r.get("names"):
                self.assertEqual(len(set(names)), len(names), r["id"])
        # DA-09: a note line under a table reaches its rows and the passage the model reads
        noted = next(rid for rid, r in mvp4.lookup_recs().items() if r.get("notes"))
        text = mvp4.passage(noted, CHUNKS)["text"]
        self.assertIn(mvp4.lookup_recs()[noted]["notes"][0], text)

    def test_datafix1_judged_label_marked_for_the_model(self):
        # DA-10: [判讀] stays in chunk text (search); the model reads it as a guessed name, and a quote of the
        # marked text still matches the passage
        c = next(c for c in CHUNKS.values() if "[判讀]" in c["text"])
        block = mvp4.block(1, c)
        self.assertNotIn("[判讀]", block)
        self.assertIn(mvp4.JUDGED_SHOWN, block)
        line = next(x for x in c["text"].split("\n") if "[判讀]" in x).replace("[判讀]", mvp4.JUDGED_SHOWN)
        self.assertIsInstance(mvp4.check({"passage": 1, "quote": line.strip(), "text": "見手冊"}, [c]), tuple)

    def test_datafix1_shown_section_and_repeated_header(self):
        # DA-15: '8.1.3 8.1.3 X' in the passage header line is shown once; a printed sub-number stays
        self.assertEqual(mvp4.shown_section("8.1.3 8.1.3 General Communication Objects"), "8.1.3 General Communication Objects")
        self.assertEqual(mvp4.shown_section("2.2 2.2. Product Model Identification > 2.3 2.3. The combination"),
                         "2.2 Product Model Identification > 2.3 The combination")
        self.assertEqual(mvp4.shown_section("4.2 4.2 1. SDO Download"), "4.2 1. SDO Download")
        self.assertEqual(mvp4.shown_section("17.1.1 1.1 CiA 402 狀態機架構"), "17.1.1 1.1 CiA 402 狀態機架構")
        dup = next(c for c in CHUNKS.values() if re.match(r"(\d+(?:\.\d+)+) \1 ", c.get("section_title") or ""))
        header = mvp4.block(1, dup).split("\n")[0]
        self.assertNotIn(dup["section_title"], header)
        self.assertEqual(dup["section_title"], CHUNKS[dup["chunk_id"]]["section_title"])  # chunk data unchanged
        # DA-16: a header row repeated inside one table is not shown twice; a new table after a page break keeps its own
        t = "| A | B |\n|---|---|\n| 1 | 2 |\n| A | B |\n| 3 | 4 |\n\n| A | B |\n|---|---|\n| 5 | 6 |"
        self.assertEqual(mvp4.shown_text(t), "| A | B |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n\n| A | B |\n|---|---|\n| 5 | 6 |")

    def test_datafix1_printed_alias_routes(self):
        # DA-14: DEVC (dev-um p3) routes to DEV; DEV alone matches at word boundaries, so DEVC did not before
        concepts = retrieve.load_concepts(retrieve.SWITCHES + ("model",))
        hits = [t for t, rx in concepts if rx.search(retrieve.normalize("DEVC 的 06-16 預設值是多少"))]
        self.assertIn("#product:dev", hits)
        reg = json.loads((ROOT / "corpus_v3" / "product_registry.json").read_text("utf-8"))["products"]
        for k in ("dev", "bvp"):
            self.assertEqual(set(reg[k]["alias_sources"]), set(reg[k]["aliases"]))

    def test_cia402_chapters_cite_the_spec_sheets(self):
        # operator 2026-12-21, replacing DA-03's 適用系列待確認: the chapters name no series, the spec sheets do; a series
        # whose spec sheet is silent is 未列, never 不支援, and still sees the chapters
        cia = [c for c in CHUNKS.values() if c["doc_id"].startswith("canopen")
               and scope.spec_sheet_chapter(c) == "CiA 402"]
        self.assertTrue(cia)
        for c in cia:
            self.assertEqual(scope.label(c), "CANopen 手冊 CiA 402 章（規格書列有 CiA 402：M1 p1 EtherCAT、OMJ1E p2 EtherCAT、"
                             "OMS1 p2 CANBUS、OMS2 p2 CANBUS／EtherCAT、RMS1 p2 EtherCAT；其他系列規格書未列）")
            self.assertTrue(scope.in_scope(c, frozenset({"dev"})))
        entry = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]["canopen"]["spec_sheet_chapters"]["CiA 402"]
        for x in entry["spec_sheets"]:  # each cited page prints CiA 402 beside each bus it is cited for
            self.assertEqual(retrieve.doc_products()[x["doc_id"]], x["product"])
            rows = [raw for page, _, raw in mvp4.src_lines(x["doc_id"]) if page == x["page"] and re.search("cia ?402", raw, re.I)]
            for bus in x["bus"]:
                self.assertTrue(any(bus.casefold() in raw.casefold() for raw in rows), (x, bus))
        listed = {x["doc_id"] for x in entry["spec_sheets"]}
        self.assertFalse({c["doc_id"] for c in CHUNKS.values() if re.search("cia ?402", c["text"], re.I)
                          and retrieve.doc_products()[c["doc_id"]] not in scope.PROTOCOL_FAMILIES} - listed)

    def test_omx_manual_applies_to_oms1_and_oms2(self):
        # operator 2026-12-21: OMX = OMS1 and OMS2. Their questions search the MIT manual; another product's do not see
        # it unless the question writes OMX itself (RMS1 is calibrated with the OMX tool)
        from demo import server
        omx = [c for c in CHUNKS.values() if c["doc_id"] == "omx-mit"]
        for f in ("oms1", "oms2"):
            self.assertEqual(server.search_route([f]), [f, "canopen", "omx"])
            self.assertTrue(all(scope.in_scope(c, scope.named("05-30 的預設值？", [f])) for c in omx))
        for f in ("dev", "m1", "omj1e", "rms1"):
            self.assertEqual(server.search_route([f]), [f, "canopen"])
            self.assertFalse(any(scope.in_scope(c, scope.named("支援 MIT 模式嗎？", ["omx", f])) for c in omx), f)
            self.assertTrue(all(scope.in_scope(c, scope.named("OMX 校正工具怎麼用？", ["omx", f])) for c in omx), f)
        self.assertEqual(scope.named("OMX 的 1600h？", ["omx"]), frozenset())
        self.assertEqual(scope.label(omx[0]), "OMX 產品手冊（適用 OMS1、OMS2）")
        rows = mvp4.exact("OMS2 的 05-30 預設值是多少？", server.search_route(["oms2"]), [], CHUNKS, series_first=True)
        self.assertIn("omx-mit", {mvp4.passage(x, CHUNKS)["doc_id"] for x in rows})
        self.assertEqual(scope.label(SYNC), "CANopen 手冊通用章（DEV、BVP、M0X、OMSX）")

    def test_the_shared_manual_is_searched_only_for_the_products_it_covers(self):
        # 2026-12-24: the registry lists no series chapter and no spec sheet of EV, LC1 and AFS for the CANopen manual
        from demo import server
        for f in ("ev", "lc1", "afs"):
            self.assertEqual(server.search_route([f]), [f])
        self.assertEqual(server.search_route(["afs", "ev"]), ["afs", "ev"])
        for f in ("dev", "m1", "bvp", "omj1e", "rms1"):
            self.assertEqual(server.search_route([f]), [f, "canopen"])
        for f in ("oms1", "oms2"):
            self.assertEqual(server.search_route([f]), [f, "canopen", "omx"])
        self.assertEqual(server.search_route(["dev", "ev"]), ["dev", "ev", "canopen"])  # one of them is covered
        for q, want in (("EV 的馬達轉向怎麼改？", ["ev"]), ("EV 的 CANopen 心跳怎麼設？", ["canopen", "ev"]),
                        ("EV 的 PDO 怎麼設？", ["canopen", "ev"]), ("EV 的 CiA 402 狀態機？", ["cia402", "ev", "canopen"])):
            self.assertEqual(server.question_search_route(RULE.route(q), q), want, q)
        self.assertEqual(server.search_route([]), [])

    def test_ft1_labels_from_the_registry_only(self):
        self.assertEqual(scope.label(mvp4.passage(lookup_row("canopen-zh", "100Ch", "0000h"), CHUNKS), chapter=True),
                         "DEV 系列｜第 9 章 DEV OD")
        m0x = next(r for r, x in mvp4.lookup_recs().items() if x["doc_id"] == "canopen-en" and "100Ch" in x["key"]
                   and "series:M0X" in scope.passage_scope(mvp4.passage(r, CHUNKS)))
        self.assertEqual(scope.label(mvp4.passage(m0x, CHUNKS), chapter=True), "M0X 系列（M1）｜第 12 章 M0X OD")
        self.assertEqual(scope.label(OMSX_OD), "OMSX 系列（OMS1、OMS2）")
        self.assertEqual(scope.label(OMS2), "OMS2 產品手冊")
        self.assertEqual(scope.label(SYNC), "CANopen 手冊通用章（DEV、BVP、M0X、OMSX）")

    def test_ft1_general_labels_never_say_every_series(self):
        # review 🟡 2, Fable decision 3.4 (2026-11-24): a manual with no series says what it is, never 全部系列
        by_doc = {}
        for c in CHUNKS.values():
            if not scope.passage_scope(c):
                by_doc.setdefault(c["doc_id"], scope.label(c))
        self.assertEqual(by_doc["cia402"], "CiA 402 協定手冊")
        self.assertEqual(by_doc["omx-mit"], "OMX 產品手冊（適用 OMS1、OMS2）")
        self.assertEqual({by_doc["canopen-zh"], by_doc["canopen-en"]}, {"CANopen 手冊通用章（DEV、BVP、M0X、OMSX）"})
        self.assertFalse([d for d, x in by_doc.items() if "全部系列" in x])


class ScopeProperty(unittest.TestCase):
    """Simplify-1 section 5.5, every chunk and every Lookup row: for each registry product F, in_scope(x, {F}) holds only
    for F's own manual, a general chapter of a protocol manual, a series chapter that maps to F, or a protocol manual that
    applies to F (registry applies_to: the MIT manual, OMS1 and OMS2); with nothing named,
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
                allowed = fam == f or general and f in prods[fam].get("applies_to", [f]) or (fam == "canopen" and (
                    any(f in chapters[n] for n in series) or (x["chunk_id"].startswith("L") and f in scope.passage_scope(x))))
                self.assertEqual(scope.in_scope(x, frozenset({f})), allowed, (x["chunk_id"], f))
                counts[(f, fam == f, general)] += scope.in_scope(x, frozenset({f}))
        self.assertTrue(all(counts[(f, True, False)] > 0 for f in families))
        self.assertTrue(any(scope.in_scope(x, frozenset({"m1"})) and "series:M0X" in scope.passage_scope(x) for x in passages))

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

    def test_mit_alone_routes_to_the_mit_manual(self):
        # coordinator 2026-12-21: customers write MIT without Mode / 模式
        for q in ("MIT 協定要把目前位置設成零點，送什麼？", "MIT 要怎麼進入馬達模式？", "MIT 協定的 KP 範圍", "MIT控制的速度範圍",
                  "用mit控制時錯誤碼 0x3 是什麼", "MIT 錯誤碼有哪些？", "Which bytes enable the motor in the MIT protocol?",
                  "mit error code 0x3", "ＭＩＴ 協定的封包格式", "MIT Mode 的 Kp 範圍？", "MIT 模式怎麼失能？"):
            self.assertEqual(RULE.route(q), ["omx"], q)
        self.assertEqual(RULE.route("OMS2 用 MIT 協定時 05-30 是什麼？"), ["oms2", "omx"])
        for q in ("What is the speed limit?", "commit the change", "permit writing", "transmit PDO type", "emit an alarm",
                  "submit a request", "limits of the summit", "MITM", "the mitt", "smit2", "admit 3 values", "mitigate noise"):
            self.assertNotIn("omx", RULE.route(q), q)

    def test_mit_beside_cia402_content_searches_every_protocol_manual(self):
        # review 2026-12-21: Basic Joint Control (CANopen 17.12, CiA 402 11) is MIT control too; in doubt add manuals
        both = ["canopen", "cia402", "omx"]
        for q in ("Basic Joint Control 的 MIT 控制，6060h 設多少？", "MIT 控制時 0x6060 要寫多少？", "MIT 控制的 modes of operation 設多少？",
                  "Which controlword enables MIT control?", "CiA 402 和 MIT 控制可以切換嗎？", "MIT 控制的 3043h 是什麼？"):
            self.assertEqual(RULE.route(q), both, q)
        self.assertEqual(RULE.route("OMS2 用 MIT 控制時 6060h 設多少？"), ["canopen", "cia402", "oms2", "omx"])
        q = "Basic Joint Control 的 MIT 控制，6060h 設多少？"
        hits = [c for _, c in retrieve.BM25(list(CHUNKS.values()), analyzer=RULE).search(q, 10)]
        for doc, section in (("canopen-zh", "17.12.3"), ("canopen-en", "17.12.3"), ("cia402", "11.3")):
            self.assertTrue(any(c["doc_id"] == doc and section in c["section_title"] and "to -1" in c["text"] for c in hits), doc)

    def test_only_a_mode_based_on_mit_control_is_not_the_mit_manual(self):
        rows = {r["id"]: r["question"] for r in map(json.loads, (ROOT / "eval/route/dev_route.jsonl").read_text("utf-8").splitlines())}
        self.assertEqual(RULE.route(rows["dr-028"]), ["canopen", "cia402", "omx"])
        for q in (rows["dr-029"], rows["dr-030"], "the basic joint control based on MIT Control: which mode value?"):
            self.assertEqual(RULE.route(q), ["canopen", "cia402"], q)
        for q in ("Based on the MIT manual, what is the range of Kp?", "Based on MIT control, what is the range of Kp?",
                  "Based on MIT, how do I set zero?", "以 MIT 為基礎，Kp 範圍多少？"):
            self.assertEqual(RULE.route(q), ["omx"], q)

    def test_the_products_still_route(self):
        for q, want in (("M1 的額定電流？", ["m1"]), ("M1E 用什麼編碼器？", ["m1"]), ("M1 的 alarm code 有哪些？", ["m1"]),
                        ("EV 的 bit rate 是多少？", ["ev"]), ("EVER-N045CQE 的介面？", ["ev"]), ("EV 位元速率是多少？", ["ev"]),
                        ("controlword 在 EV 上要怎麼設定？", ["ev"]), ("6040h EV 支援嗎？", ["ev"]),
                        ("EV 驅動器支援 CANopen 嗎？", ["canopen", "ev"])):
            self.assertEqual(RULE.route(q), want, q)

    def test_rms_beside_a_current_or_a_voltage_is_the_effective_value(self):
        for q, want in (("額定電流是 RMS 值嗎", []), ("額定輸出電流 (rms) 是多少", []), ("額定輸出電流（RMS）是多少", []), ("DEV 的電流是 rms 還是峰值", ["dev"]), ("DEV 電流是峰值還是 rms", ["dev"]),
                        ("OMS2 額定電流 rms 多少", ["oms2"]), ("EV output current rms", ["ev"]), ("Is the EV current in RMS or peak?", ["ev"]), ("EV 是 22.5 A rms 嗎", ["ev"]),
                        ("What is the rated output current (rms) of the OMJ1E-N006RE?", ["omj1e"]), ("RMS1 額定輸出電流 (rms) 是多少", ["rms1"]),
                        ("RMS 校正怎麼做", ["rms1"]), ("rms 校正", ["rms1"]), ("RMS 的額定電流", ["rms1"]), ("rms 額定電流", ["rms1"]), ("RMS 的 rms 值", ["rms1"]), ("額定電流 RMS1", ["rms1"]),
                        ("RMS1E-N012RE 電流", ["rms1"]), ("RMS 跟 OMS1 哪個大", ["oms1", "rms1"])):
            self.assertEqual(RULE.route(q), want, q)

    def test_each_excluded_code_is_printed_in_a_protocol_manual(self):
        texts = [retrieve.normalize(c["text"]) for c in CHUNKS.values() if c["doc_id"] in ("canopen-zh", "canopen-en", "cia402")]
        prods = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
        self.assertEqual(sorted(retrieve.route_excludes()), ["ev", "m1", "omx", "rms1"])
        for product in ("ev", "m1", "omx"):
            for part in prods[product]["route_exclude"]:  # each pattern on its own
                self.assertTrue(any(re.search(part, t) for t in texts), (product, part))


class FactTable1SeriesRows(unittest.TestCase):
    """Fact-Table-1 FT-3b: a named product gets its series chapter rows; a series row or chunk of a key replaces the general one."""

    def test_ft3b_series_row_replaces_the_general_row_of_the_same_key(self):
        q = "DEV 在 09-26 = 0 時，1602h RPDO3 預設映射哪些物件？"
        names = scope.named(q, ["dev"])
        keep = lambda x: scope.in_scope(mvp4.passage(x, CHUNKS), names)  # noqa: E731
        with patch.object(mvp4, "LOOKUP_MAX", 1000):
            rows = [mvp4.passage(x, CHUNKS) for x in mvp4.exact(q, ["dev", "canopen"], [], CHUNKS, keep, series_first=True)]
            before = [mvp4.passage(x, CHUNKS) for x in mvp4.exact(q, ["dev", "canopen"], [], CHUNKS, keep)]
        general = [p for p in before if not scope.passage_scope(p) and "1602h" in mvp4.lookup_recs()[p["chunk_id"]]["key"]]
        self.assertTrue(general)  # without FT-3b the general chapter's 1602h rows come in
        self.assertTrue([p for p in rows if "series:DEV" in scope.passage_scope(p)])
        self.assertFalse([p for p in rows if not scope.passage_scope(p) and "1602h" in mvp4.lookup_recs()[p["chunk_id"]]["key"]])
        self.assertFalse([p for p in rows if "series:BVP" in scope.passage_scope(p)])
        self.assertEqual(mvp4.exact(q, ["dev"], [], CHUNKS, keep), mvp4.exact(q, ["dev"], [], CHUNKS, keep, series_first=False))

    def test_ft3b_general_chunk_of_the_key_leaves_when_a_series_chunk_holds_it(self):
        from demo import server
        q = "DEV 的 1602h 預設映射哪些物件？"
        dev = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and "1602h" in c["text"]
                   and "series:DEV" in scope.passage_scope(c))
        gen = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and "1602h" in c["text"] and not scope.passage_scope(c))
        hits = [(3.0, gen), (2.0, SYNC), (1.0, dev)]
        self.assertEqual(server.series_over_general(q, hits), [(2.0, SYNC), (1.0, dev)])
        self.assertEqual(server.series_over_general(q, [(3.0, gen), (2.0, SYNC)]), [(3.0, gen), (2.0, SYNC)])
        self.assertEqual(server.series_over_general("DEV 的 PDO 怎麼設？", hits), hits)  # no key: nothing changes


class FactTable1SeriesCheck(unittest.TestCase):
    """Fact-Table-1 FT-3a (fable-facttable1-decision.md 3.2): nothing named + a CANopen object the series chapters print
    differently -> ask for the model without a model call; the same in every series -> labelled so."""

    def test_ft3a_compares_series_chapters_only(self):
        import series_check
        self.assertIs(series_check.compare("1601h")["same"], False)
        self.assertIs(series_check.compare("100Ch")["same"], True)
        self.assertIsNone(series_check.compare("04-01")["same"])  # product manuals only: their own parameter names
        self.assertEqual(series_check.verdict("09-26 設定為 1 時有什麼不同？")["differs"], [])

    @patch.dict(os.environ, {"DEXRAG_S1": "0"})  # the pre-S1 path (S1 is on by default since S4; test_s1_gate.py covers it)
    def test_ft3a_rows_joined_across_pages_and_matched_by_sub_index(self):
        # review 2026-11-25 🟡: DEV-en continues the 01h row on the next page and BVP-en prints one table per PDO --
        # neither is a different value; what remains is the Inhibit time unit (03h: 0.1us / 0.1ms), a real difference
        # (PM 2026-11-25), so 1400h asks for the model and names no value
        import series_check
        self.assertIs(series_check.compare("1400h")["same"], False)
        diff = [x for d in series_check.explain("1400h").values() for x in d]
        self.assertTrue(diff and all(x.startswith(("en 03h tokens", "zh 03h tokens")) for x in diff), diff)
        v = series_check.verdict("1400h 的 Sub-Index 02h 預設值是多少？")
        self.assertEqual(v["differs"], ["1400h"])
        reply = series_check.ask_back(v, "zh")
        self.assertNotRegex(reply, r"0\.1|us|ms|FEh")  # the ask-back names the object and the series only
        dev_en = series_check.aligned("1400h", [r for r in series_check._by_key()["1400h"] if r["doc_id"] == "canopen-en"
                                                and "series:DEV" in series_check.row_scope(r)])
        self.assertEqual(sorted(dev_en), [("en", f"0{i}h") for i in range(7)])  # 7 sub-indices, the 01h halves joined
        self.assertEqual(dev_en[("en", "02h")]["value"], "FEh")
        self.assertIs(series_check.compare("1601h")["same"], False)  # a real difference stays one

    def test_ft3a_asks_back_without_the_model_and_never_when_a_series_is_named(self):
        import threading
        import series_check
        from demo import server
        e = server.DemoEngine.__new__(server.DemoEngine)
        e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
        e.lock, e.replay, e.model_name, e.llm_model = threading.Lock(), None, "fake", "fake"
        e.rule = retrieve.Analyzer(retrieve.DEFAULT)
        e.retrieve_chunks = lambda q: (e.rule.route(q), [], [])  # nothing named: no search runs
        e.call_llm = lambda q, m: self.fail("the model must not be called")
        r = e._ask_fact("1601h 的 Sub-Index 01h 預設值是多少？")
        self.assertEqual((r["status"], r["trace"]["gate"]), ("clarify", "series_differs"))
        self.assertIn("1601h", r["reply"])
        self.assertEqual(r["state"]["pending"], "1601h 的 Sub-Index 01h 預設值是多少？")
        self.assertTrue({"DEV", "BVP", "OMSX"} <= set(r["state"]["candidates"]))
        called = []
        e.retrieve_chunks = lambda q: (e.rule.route(q), [], [SYNC])
        e.call_llm = lambda q, m: called.append(q) or server.INSUFFICIENT_JSON
        named = e._ask_fact("DEV 的 1601h 預設值？")  # review 2026-11-25: a named series never gets FT-3a's ask-back
        self.assertNotEqual(named["trace"]["gate"], "series_differs")
        self.assertEqual(called, ["DEV 的 1601h 預設值？"])
        same = series_check.verdict("Guard time（100Ch）的參考值是多少？")
        row = next(r for r, x in mvp4.lookup_recs().items() if "100Ch" in x["key"] and x["doc_id"] == "canopen-zh"
                   and "series:DEV" in scope.passage_scope(mvp4.passage(r, CHUNKS)))
        marked = series_check.mark_same([mvp4.passage(row, CHUNKS), SYNC], same)
        text = mvp4.messages("100Ch 參考值？", marked)[1]["content"]
        self.assertIn("[適用：CANopen 手冊各系列相同（DEV、M0X、BVP、OMSX）]", text)
        self.assertNotIn("applies", SYNC)

    def test_ft3a_followup_series_reply_routes_by_family_and_unmapped_hands_off(self):
        # review 2026-11-25 (FactTable1 🟡, PM): after FT-3a's ask-back, a reply naming OMSX or M0X routes to its families
        # (operator 2026-12-21: OMS1 and OMS2; M1) from the registry; a series with no family (none now, M0X unmapped here)
        # never reaches infer_scope -- an engineering hand-off with no value, in the DEMO /ask and the deploy worker
        # alike; a first question naming it is not affected
        import threading
        from unittest import mock
        import infer_scope
        from demo import server
        from deploy import worker
        e = server.DemoEngine.__new__(server.DemoEngine)
        e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
        e.lock, e.replay, e.model_name, e.llm_model = threading.Lock(), None, "fake", "fake"
        e.rule = retrieve.Analyzer(retrieve.DEFAULT)
        e.retrieve_chunks = lambda q: (e.rule.route(q), [], [])
        e.call_llm = lambda q, m: self.fail("the model must not be called")
        first = e._ask_fact("1601h 的 Sub-Index 01h 預設值是多少？")
        self.assertEqual(first["trace"]["gate"], "series_differs")
        state = {"pending": first["state"]["pending"], "candidates": first["state"]["candidates"], "inferred": False}  # as the pages keep it
        called = []
        e.retrieve_chunks = lambda q: (e.rule.route(q), [], [SYNC])
        e.call_llm = lambda q, m: called.append(q) or server.INSUFFICIENT_JSON
        with mock.patch.object(infer_scope, "infer", side_effect=AssertionError("no inference after FT-3a")):
            for turn, route in (("OMSX", ["oms1", "oms2"]), ("我用 OMSX 系列", ["oms1", "oms2"]), ("M0X", ["m1"])):
                with self.subTest(turn=turn):
                    self.assertIsNone(server.followup_handoff(turn, state, e))
                    q = server.resolve_followup_question(turn, state, e)
                    self.assertTrue(q.startswith(turn) and q.endswith(state["pending"]), q)
                    r = e._ask_fact(q)
                    self.assertEqual(r["trace"]["route"], route)
                    self.assertNotIn(r["trace"]["gate"], ("series_differs", "series_unmapped"))
                    self.assertEqual(called[-1], q)
        for turn in ("DEV", "BVP"):  # these route already: nothing is added
            self.assertIsNone(server.followup_handoff(turn, state, e))
            self.assertEqual(server.resolve_followup_question(turn, state, e), f"{turn} {state['pending']}")
        unmapped = mock.patch.object(scope, "_chapters", lambda real=scope._chapters(): tuple(
            (n, rx, frozenset() if n == "M0X" else fams) for n, rx, fams in real))
        unmapped.start()
        self.addCleanup(unmapped.stop)
        # operator 2026-12-21: M0X = M1, an alias since then; the hand-off is for a series with neither, simulated here
        routed = e.rule.route
        e.rule.route = lambda q: [f for f in routed(q) if f != "m1"]
        r = server.followup_handoff("M0X", state, e)
        self.assertEqual((r["status"], r["trace"]["gate"]), ("abstain", "series_unmapped"))
        self.assertIn("M0X", r["reply"])
        self.assertIn("工程部", r["reply"])
        self.assertNotRegex(r["reply"], r"1601h|01h|\d{4}h|0x")  # no object, no value
        asked = []
        e.ask = lambda q, mode=None: asked.append(q) or {"status": "answer"}
        out = worker.T48Pipeline(e, "fake").run_request({"question": " M0X ", "state": state, "mode": "auto"})
        self.assertEqual((out["reply"]["trace"]["gate"], asked), ("series_unmapped", []))
        out = worker.T48Pipeline(e, "fake").run_request({"question": "OMSX", "state": state, "mode": "auto"})
        self.assertEqual(asked, [server.resolve_followup_question("OMSX", state, e)])
        # not after another ask-back, nor on a first question naming M0X
        self.assertIsNone(server.followup_handoff("M0X", {"pending": state["pending"], "candidates": [], "inferred": False}, e))
        self.assertIsNone(server.followup_handoff("M0X", {"pending": "額定轉矩是多少？", "candidates": ["m1"], "inferred": True}, e))
        self.assertIsNone(server.followup_handoff("M0X 的 TPDO EventTime 預設值是多少？", None, e))
        self.assertEqual(server.resolve_followup_question("OMSX", {"pending": "額定轉矩是多少？"}, e), "OMSX 額定轉矩是多少？")

if __name__ == "__main__":
    unittest.main()
