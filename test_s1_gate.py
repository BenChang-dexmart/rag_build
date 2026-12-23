"""S1 (docs/briefs/2026-12-08/spec_s1_gate.md), CPU, no model: C4 (infer_scope.decide), F1-F3, the per-group path of a
question that names nothing, and the CiA 402 over CAN route. S1 is on unless DEXRAG_S1=0 (shipped on since S4,
2026-12-09); DEXRAG_S1=0 is the pre-S1 behaviour (C1, spec_s1_gate.md)."""
from __future__ import annotations

import json
import os
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("DEXRAG_MVP", "3")

import flow  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
import series_check  # noqa: E402
from demo import server  # noqa: E402
from infer_scope import decide, s1_tokens  # noqa: E402

ROOT = Path(__file__).resolve().parent
CHUNKS = {c["chunk_id"]: c for c in map(json.loads, (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines())}
RULE = retrieve.Analyzer(retrieve.DEFAULT)
SERVED = retrieve.load_chunks()  # DemoEngine.chunks
ON, OFF = {"DEXRAG_S1": "1"}, {"DEXRAG_S1": "0"}
G = frozenset()  # the general group
OMS1, OMS2, DEV = frozenset({"oms1"}), frozenset({"oms2"}), frozenset({"series:DEV", "dev"})


def chunk(doc: str, text: str) -> dict:
    return next(c for c in CHUNKS.values() if c["doc_id"] == doc and text in c["text"])


class C4Decide(unittest.TestCase):
    """The six rows of the table, plus the spec's C4 cases."""

    def test_no_group_model_insufficient_nothing_dropped_abstains(self):
        self.assertEqual(decide({}, insufficient=True, dropped=False), ("abstain", "s1_none"))

    def test_no_group_with_a_dropped_claim_asks_back(self):
        self.assertEqual(decide({}, insufficient=False, dropped=True), ("clarify", "s1_none"))
        self.assertEqual(decide({}, insufficient=True, dropped=True), ("clarify", "s1_none"))

    def test_no_group_and_a_reply_that_did_not_parse_asks_back(self):
        # a reply cut at max_tokens parses to nothing: not the model saying insufficient, so never an abstain
        self.assertEqual(decide({}, insufficient=False, dropped=False), ("clarify", "s1_none"))

    def test_one_group_asks_back(self):
        self.assertEqual(decide({OMS1: s1_tokens("< 1000 m")}, False, False), ("clarify", "s1_one"))

    def test_only_the_general_group_asks_back(self):
        self.assertEqual(decide({G: s1_tokens("CS 的指令碼為 14 (0Eh)。")}, False, False), ("clarify", "s1_one"))

    def test_an_empty_set_is_uncomparable(self):
        text = "運轉指令 ON 時無法解除警報。"
        self.assertEqual(s1_tokens(text), frozenset())
        self.assertEqual(decide({OMS1: s1_tokens(text), OMS2: s1_tokens(text)}, False, False), ("clarify", "s1_uncomparable"))
        self.assertEqual(decide({OMS1: s1_tokens("< 1000 m"), OMS2: frozenset()}, False, False), ("clarify", "s1_uncomparable"))

    def test_all_equal_answers(self):
        v = {OMS1: s1_tokens("OMS1 運轉環境海拔 < 1000 m。"), OMS2: s1_tokens("OMS2 運轉環境海拔 < 1000 m。"),
             frozenset({"rms1"}): s1_tokens("RMS1 運轉海拔 < 1000 m。")}
        self.assertEqual(decide(v, False, False), ("answer", "s1_same"))

    def test_a_different_value_asks_back(self):
        v = {OMS1: s1_tokens("工作溫度 0 ~ 40 ℃。"), frozenset({"bvp"}): s1_tokens("工作溫度 -20 ~ 45 ℃。")}
        self.assertEqual(decide(v, False, False), ("clarify", "s1_differ"))

    def test_same_number_other_unit_differs(self):
        a, b = s1_tokens("Inhibit time 的單位為 0.1 us。"), s1_tokens("Inhibit time 的單位為 0.1 ms。")
        self.assertNotEqual(a, b)
        self.assertEqual(decide({DEV: a, frozenset({"series:BVP", "bvp"}): b}, False, False), ("clarify", "s1_differ"))

    def test_general_against_a_series_differs(self):
        v = {G: s1_tokens("RPDO1 預設映射 2 項。"), DEV: s1_tokens("RPDO1 預設映射 3 項。")}
        self.assertEqual(decide(v, False, False), ("clarify", "s1_differ"))

    def test_product_and_series_names_are_not_values(self):
        self.assertEqual(s1_tokens("OMS1 運轉環境海拔 < 1000 m"), s1_tokens("DEV 系列運轉環境海拔 < 1000 m"))
        self.assertEqual(s1_tokens("OMS2C-N015RE 與 M0X 的值為 3"), s1_tokens("值為 3"))
        # a parameter number or an object index stays a value
        self.assertIn("09-22", s1_tokens("DEV 的 09-22 為 4"))
        self.assertIn("1600h", s1_tokens("OMSX 的 1600h"))


class F1KeepAbstain(unittest.TestCase):
    def test_flow_off_ask_product_turns_an_abstain_into_the_ask_back(self):
        abstain = {"status": "abstain", "reply": mvp4.ABSTAIN["zh"], "claims": []}
        with patch.dict(os.environ, OFF):
            self.assertEqual(flow.fixed("ask_product", "1017h 預設值？", abstain)["status"], "clarify")

    def test_flow_on_ask_product_keeps_an_abstain_and_nothing_else_changes(self):
        abstain = {"status": "abstain", "reply": mvp4.ABSTAIN["zh"], "claims": []}
        clarify = {"status": "clarify", "reply": mvp4.CLARIFY["zh"], "claims": []}
        with patch.dict(os.environ, ON):
            self.assertIs(flow.fixed("ask_product", "1017h 預設值？", abstain), abstain)
            self.assertIs(flow.fixed("ask_product", "1017h 預設值？", clarify), clarify)
            self.assertEqual(flow.fixed("handoff", "1017h 預設值？", abstain)["status"], "abstain")
            self.assertEqual(flow.fixed("business", "1017h 預設值？", abstain)["status"], "answer")


def fake_engine(by_route, llm: str | None, calls: list | None = None):
    """A DemoEngine without models: retrieve_chunks_for_products answers from by_route(products); the LLM is a fixed
    string; calls records (messages, schema, max_tokens)."""
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
    e.lock, e.rule, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), RULE, {}, None, "m", "m"
    e.retrieve_chunks = lambda q: ([], [], [])
    e.retrieve_chunks_for_products = lambda q, products: (products, [], by_route(products))

    def call_llm(q, messages, schema=None, max_tokens=None):
        (calls if calls is not None else []).append((messages, schema, max_tokens))
        return llm
    e.call_llm = call_llm
    return e


SYNC = chunk("canopen-zh", "Sync 同步報文")
OMS1_ENV = chunk("oms1-ss", "| Operating Environment | Altitude | < 1000 m")
OMS2_ENV = chunk("oms2-ss", "| Operating Environment | Altitude | < 1000 m")
DEV_SS = chunk("dev-ss", "|工作溫度|0 ~ 40 ℃|")
BVP_SS = chunk("bvp-ss-zh", "| 工作溫度 | -20 ~ 45 ℃ |")


class F1Server(unittest.TestCase):
    def test_protocol_scope_abstain_stays_abstain_with_s1_only(self):
        top = [SYNC, chunk("canopen-zh", "SDO"), OMS2_ENV, DEV_SS, BVP_SS]  # one protocol manual: gate protocol
        insufficient = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})
        with patch.dict(os.environ, OFF):
            got = fake_engine(lambda p: top, insufficient)._ask_fact("同步報文的 Vendor ID 是多少？")
        self.assertEqual((got["status"], got["trace"]["gate"]), ("clarify", "protocol"))
        with patch.dict(os.environ, ON):
            got = fake_engine(lambda p: top, insufficient)._ask_fact("同步報文的 Vendor ID 是多少？")
        self.assertEqual((got["status"], got["reply"], got["trace"]["gate"]), ("abstain", mvp4.ABSTAIN["zh"], "protocol"))


class F2NamedSubIndex(unittest.TestCase):
    def test_named_subs(self):
        self.assertEqual(series_check.named_subs("1400h～1403h 的 Sub-index 02h 是什麼？"), {"02h"})
        self.assertEqual(series_check.named_subs("子索引 3 的值"), {"03h"})
        self.assertEqual(series_check.named_subs("1400h 是什麼？"), set())
        self.assertEqual(series_check.named_subs("1601h Sub-Index 00h 和 01h"), {"00h", "01h"})
        self.assertEqual(series_check.named_subs("1600h sub-index 01h～04h 映射什麼"), set())  # a range: not narrowed

    def test_only_the_named_sub_index_decides(self):
        a = {("zh", "02h"): {"value": "09-28"}, ("zh", "03h"): {"value": "0.1us"}}
        b = {("zh", "02h"): {"value": "09-28"}, ("zh", "03h"): {"value": "0.1ms"}}
        with patch.object(series_check, "_groups", return_value={"s1": [], "s2": []}), \
                patch.object(series_check, "aligned", side_effect=[a, b] * 3):
            self.assertFalse(series_check._differs_on("1400h", {"02h"}))
            self.assertTrue(series_check._differs_on("1400h", {"03h"}))
            self.assertIsNone(series_check._differs_on("1400h", {"7Fh"}))  # printed nowhere: the whole key decides

    def test_real_manual_1400h(self):
        q = "1400h～1403h 的 Sub-index 02h 傳輸型態由哪個參數決定？"
        with patch.dict(os.environ, OFF):
            self.assertTrue(series_check.verdict(q)["differs"])
        with patch.dict(os.environ, ON):
            self.assertEqual(series_check.verdict(q)["differs"], [])
            self.assertTrue(series_check.verdict("1400h～1403h 的 Sub-index 03h 是什麼？")["differs"])


class F3ProtocolMajority(unittest.TestCase):
    def test_majority_rule(self):
        self.assertIsNone(infer_scope._protocol_majority(["canopen", "canopen", "dev", "dev", "m1"]))
        self.assertEqual(infer_scope._protocol_majority(["canopen", "cia402", "cia402", "dev", "dev"]), ["canopen", "cia402"])
        self.assertEqual(infer_scope._protocol_majority(["omx"] * 3 + ["dev"] * 2), ["omx"])

    def test_protocol_majority_goes_before_product_off(self):
        dev_um = [c for c in CHUNKS.values() if c["doc_id"] == "dev-um-zh"][:2]
        top = [SYNC, chunk("canopen-zh", "SDO"), chunk("canopen-en", "SDO"), *dev_um]
        e = fake_engine(lambda p: top, None)
        with patch.dict(os.environ, OFF):
            self.assertEqual(infer_scope.infer(e, "q")["gate"], "product_off")
        with patch.dict(os.environ, ON):
            got = infer_scope.infer(e, "q")
        self.assertEqual((got["gate"], got["families"]), ("protocol", ["canopen"]))
        self.assertEqual({p["doc_id"] for p in got["passages"]}, {"canopen-zh", "canopen-en"})


def per_family(table: dict):
    """retrieve_chunks_for_products: the all-family search gets a scattered top five (gate weak_evidence); a single
    family or the protocol manuals get their passages from `table`."""
    scattered = [OMS1_ENV, DEV_SS, SYNC, BVP_SS, OMS2_ENV]

    def by_route(products):
        if len(products) > 3:
            return scattered
        if set(products) <= scope.PROTOCOL_FAMILIES:
            return table.get("protocol", [])
        return table.get(products[0], [])
    return by_route


def llm(*claims) -> str:
    return json.dumps({"status": "answer", "answer_type": "concise", "claims": list(claims)}, ensure_ascii=False)


ALT = "| Operating Environment | Altitude | < 1000 m (0.85 to 1.05 atm) |"


class S1ByGroup(unittest.TestCase):
    Q = "驅動器運轉環境的海拔高度上限是多少？"

    def run_q(self, table, out, env=ON, q=None):
        calls = []
        with patch.dict(os.environ, env):
            got = fake_engine(per_family(table), out, calls)._ask_fact(q or self.Q)
        return got, calls

    def test_off_asks_back_before_the_model(self):
        got, calls = self.run_q({"oms1": [OMS1_ENV], "oms2": [OMS2_ENV]}, llm(), env=OFF)
        self.assertEqual((got["status"], got["reply"], got["trace"]["gate"], calls), ("clarify", mvp4.CLARIFY["zh"], "weak_evidence", []))
        self.assertNotIn("s1", got["trace"])

    def test_same_value_in_two_groups_answers_with_the_lead(self):
        table = {"oms1": [OMS1_ENV], "oms2": [OMS2_ENV], "dev": [DEV_SS], "protocol": [SYNC]}
        passages, groups = infer_scope.s1_passages(fake_engine(per_family(table), None), self.Q)
        n1, n2 = passages.index(OMS1_ENV) + 1, passages.index(OMS2_ENV) + 1
        out = llm({"text": "OMS1 運轉環境海拔 < 1000 m。", "passage": n1, "quote": ALT},
                  {"text": "OMS2 運轉環境海拔 < 1000 m。", "passage": n2, "quote": ALT})
        got, calls = self.run_q(table, out)
        self.assertEqual((got["status"], got["trace"]["gate"]), ("answer", "s1_same"), got)
        first = got["reply"].split("\n", 1)[0]
        self.assertTrue(first.startswith("未辨識到型號；以下為手冊有列此項且數值相同的系列：OMS1（p.3）、OMS2（p.3）。"), first)
        self.assertIn("其他系列的手冊本次未確認此項", first)
        self.assertNotIn("推論", got["reply"])
        self.assertEqual(got["state"]["pending"], self.Q)
        self.assertNotIn("inferred", got["state"])
        self.assertIn("DEV", got["state"]["candidates"])
        self.assertNotIn("OMS1", got["state"]["candidates"])
        self.assertEqual(len(got["claims"]), 2)
        messages, schema, max_tokens = calls[0]
        self.assertEqual(schema["properties"]["claims"]["maxItems"], len({scope.passage_scope(p) for p in passages}))
        self.assertEqual(mvp4.SCHEMA["properties"]["claims"]["maxItems"], 4)  # the shared schema is untouched
        self.assertEqual(max_tokens, infer_scope.S1_MAX_TOKENS)
        self.assertIn("at most one claim for each of those groups", messages[-1]["content"])
        self.assertEqual(set(got["trace"]["chunk_ids"]), {p["chunk_id"] for p in passages})

    def test_a_record_from_before_reads_as_the_lead_now(self):
        for lg, old in (("zh", "（推論）您未寫明型號，以下視為通用協定問題，依 CANopen 手冊回答；若您使用特定型號請告知。"),
                        ("en", "(Inferred) No model was named; this is answered from the CANopen manual as a general protocol question. "
                               "Tell me if you use a specific model.")):
            self.assertEqual(infer_scope.as_now(old), infer_scope.lead("canopen", "protocol", lg))

    def test_english_lead(self):
        table = {"oms1": [OMS1_ENV], "oms2": [OMS2_ENV]}
        q = "What is the altitude limit of the operating environment of the drive?"
        passages, _ = infer_scope.s1_passages(fake_engine(per_family(table), None), q)
        out = llm({"text": "The operating altitude is < 1000 m.", "passage": 1, "quote": ALT},
                  {"text": "The operating altitude is < 1000 m.", "passage": 2, "quote": ALT})
        got, _ = self.run_q(table, out, q=q)
        self.assertEqual(got["trace"]["gate"], "s1_same")
        self.assertTrue(got["reply"].startswith("No model was recognised; these are the series whose manuals list this item"
                                                " with the same value: OMS1 (p. 3), OMS2 (p. 3)."), got["reply"])

    def test_different_values_are_all_listed_each_with_its_series_and_page(self):
        # operator 2026-12-21: 「可能相關搜尋到的答案有兩個 可以兩個都描輸出來」
        table = {"dev": [DEV_SS], "bvp": [BVP_SS]}
        out = llm({"text": "工作溫度為 0 ~ 40 ℃。", "passage": 2, "quote": "|工作溫度|0 ~ 40 ℃|"},
                  {"text": "工作溫度為 -20 ~ 45 ℃。", "passage": 1, "quote": "| 工作溫度 | -20 ~ 45 ℃ |"})
        got, _ = self.run_q(table, out, q="驅動器可以在多少溫度範圍內運轉？")
        self.assertEqual((got["status"], got["trace"]["gate"]), ("answer", "s1_differ"))
        lines = got["reply"].split("\n")
        self.assertTrue(lines[0].startswith("未辨識到型號；以下依系列列出，請依您的型號對照"), lines[0])
        self.assertNotIn("不同", lines[0])  # no verdict: the values may be equal (dp-050)
        self.assertRegex(got["reply"], r"\n1\. DEV：工作溫度為 0 ~ 40 ℃。（.*，第 \d+ 頁）\n2\. BVP：工作溫度為 -20 ~ 45 ℃。（.*，第 \d+ 頁）")
        self.assertEqual([c["text"] for c in got["claims"]], ["DEV：工作溫度為 0 ~ 40 ℃。", "BVP：工作溫度為 -20 ~ 45 ℃。"])
        self.assertEqual((set(got["state"]["candidates"]), got["state"]["inferred"]), ({"BVP", "DEV"}, True))
        import desk
        served = {**got, "claims": [c | {"title": mvp4.titles()[c["doc_id"]]} for c in got["claims"]]}  # the fake engine has no titles
        self.assertEqual(len(desk.split(served, "zh")[0]), 2)  # the page shows the two as two items
        for choice in flow.CHOICES:  # no choice of the controller turns the list back into an ask-back
            if choice not in flow.FURTHER:
                reply = flow.fixed(choice, "q", got) if choice != "finish" else got
                self.assertTrue(reply["status"] == "answer" and got["reply"] in reply["reply"], choice)
            else:
                self.assertEqual(flow.lookup_only("q", got, {"next": choice, "reason": ""})[0]["status"], "answer")

    def differ(self, *claims, table=None, q="驅動器可以在多少溫度範圍內運轉？", env=ON):
        return self.run_q(table or {"dev": [DEV_SS], "bvp": [BVP_SS]}, llm(*claims), q=q, env=env)[0]

    DEV_T = {"text": "工作溫度為 0 ~ 40 ℃。", "passage": 2, "quote": "|工作溫度|0 ~ 40 ℃|"}
    BVP_T = {"text": "工作溫度為 -20 ~ 45 ℃。", "passage": 1, "quote": "| 工作溫度 | -20 ~ 45 ℃ |"}

    def test_differing_values_still_ask_back_when_the_series_are_not_clear(self):
        # the text names another series than its page's; one series is left
        got = self.differ(self.DEV_T, self.BVP_T | {"text": "LC1 的工作溫度為 -20 ~ 45 ℃。"})
        self.assertEqual((got["status"], got["claims"]), ("clarify", []))
        # a general chapter is no series
        table = {"protocol": [SYNC], "bvp": [BVP_SS]}
        line = next(x for x in SYNC["text"].split("\n") if len(x) > 12 and not x.startswith(("#", "|")))
        got = self.differ({"text": "同步報文說明。", "passage": 2, "quote": line}, self.BVP_T, table=table)
        self.assertEqual(got["status"], "clarify")
        # one series, two values, no condition; with a condition each, both are listed
        got = self.differ(self.DEV_T, self.BVP_T, self.BVP_T | {"text": "工作溫度為 -20 ℃。"})
        self.assertEqual(got["status"], "clarify")
        got = self.differ(self.DEV_T, self.BVP_T | {"text": "裝風扇時工作溫度為 45 ℃。"}, self.BVP_T | {"text": "未裝風扇時工作溫度為 -20 ℃。"})
        self.assertEqual((got["status"], len(got["claims"])), ("answer", 3))

    def test_a_series_named_in_the_sentence_is_not_named_twice_and_english(self):
        got = self.differ(self.DEV_T | {"text": "The DEV works at 0 ~ 40 ℃."}, self.BVP_T | {"text": "Works at -20 ~ 45 ℃."},
                          q="At what temperature can the drive work?")
        self.assertEqual([c["text"] for c in got["claims"]], ["The DEV works at 0 ~ 40 ℃.", "BVP: Works at -20 ~ 45 ℃."])
        self.assertTrue(got["reply"].startswith("No model was recognised; this is what each series' manual prints"))

    def test_naming_the_series_is_no_condition(self):
        for a, b in (("For the BVP series, the drive works up to 45 ℃.", "For the BVP series, the drive works down to -20 ℃."),
                     ("With the BVP series, 45 ℃.", "With the BVP series, -20 ℃."),
                     ("BVP 系列中，工作溫度為 45 ℃。", "在 BVP 系列中，工作溫度為 -20 ℃。"),
                     ("當使用 BVP 系列時，工作溫度為 45 ℃。", "若使用 BVP 系列，溫度為 -20 ℃。"),
                     ("BVP 系列驅動器重新開機時，請等 45 ℃ 以下。", "BVP 系列(J06) 驅動器重新開機時，請等至少 -20 ℃。"),  # g5d-019
                     ("運轉時溫度為 45 ℃。", "運轉時溫度為 -20 ℃。")):  # the same condition twice tells nothing apart
            got = self.differ(self.DEV_T, self.BVP_T | {"text": a}, self.BVP_T | {"text": b})
            self.assertEqual((got["status"], got["claims"]), ("clarify", []), a)

    def test_a_high_risk_table_keeps_the_ask_back(self):
        with patch.object(infer_scope, "high_risk", lambda *a: True):
            self.assertEqual(self.differ(self.DEV_T, self.BVP_T)["status"], "clarify")

    def test_one_group_asks_back(self):
        out = llm({"text": "OMS1 運轉環境海拔 < 1000 m。", "passage": 1, "quote": ALT})
        got, _ = self.run_q({"oms1": [OMS1_ENV], "oms2": [OMS2_ENV]}, out)
        self.assertEqual((got["status"], got["reply"], got["trace"]["gate"]), ("clarify", mvp4.CLARIFY["zh"], "s1_one"))

    def test_insufficient_abstains_and_a_dropped_claim_asks_back(self):
        table = {"oms1": [OMS1_ENV], "oms2": [OMS2_ENV]}
        got, _ = self.run_q(table, json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"}))
        self.assertEqual((got["status"], got["reply"], got["trace"]["gate"]), ("abstain", mvp4.ABSTAIN["zh"], "s1_none"))
        bad = llm({"text": "海拔 < 2000 m。", "passage": 1, "quote": ALT})
        got, _ = self.run_q(table, bad)
        self.assertEqual((got["status"], got["trace"]["gate"]), ("clarify", "s1_none"))
        self.assertEqual(len(got["trace"]["dropped"]), 1)

    def test_a_reply_cut_short_asks_back(self):
        got, _ = self.run_q({"oms1": [OMS1_ENV], "oms2": [OMS2_ENV]}, '{"status": "answer", "claims": [{"text": "OMS1')
        self.assertEqual((got["status"], got["trace"]["gate"]), ("clarify", "s1_none"))

    def test_a_failed_model_call_asks_back(self):
        table = {"oms1": [OMS1_ENV], "oms2": [OMS2_ENV]}
        with patch.dict(os.environ, ON):
            e = fake_engine(per_family(table), None)

            def boom(*a, **k):
                raise server.urllib.error.HTTPError("u", 400, "too long", {}, None)
            e.call_llm = boom
            got = e._ask_fact(self.Q)
        self.assertEqual((got["status"], got["reply"], got["trace"]["gate"]), ("clarify", mvp4.CLARIFY["zh"], "s1_none"))

    def test_the_group_comes_from_the_cited_passage_not_the_text(self):
        # both claims cite the OMS1 passage: one group, whatever the texts say
        out = llm({"text": "OMS1 運轉環境海拔 < 1000 m。", "passage": 1, "quote": ALT},
                  {"text": "OMS2 運轉環境海拔 < 1000 m。", "passage": 1, "quote": ALT})
        got, _ = self.run_q({"oms1": [OMS1_ENV], "oms2": [OMS2_ENV]}, out)
        self.assertEqual(got["trace"]["gate"], "s1_one")

    def test_named_and_protocol_questions_do_not_take_the_path(self):
        for q in ("OMS2C 的運轉環境海拔是多少？", "CANopen 同步報文的 ID 是多少？"):
            e = fake_engine(per_family({}), llm())
            e.retrieve_chunks = lambda q: (RULE.route(q), [], [OMS2_ENV]) if RULE.route(q) else ([], [], [])
            with patch.dict(os.environ, ON), patch.object(infer_scope, "s1_passages", side_effect=AssertionError("S1 ran")):
                e._ask_fact(q)


class S1Passages(unittest.TestCase):
    def test_k_per_group_split_by_scope_and_one_search_per_family(self):
        series = [c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and "DEV OD" in (c.get("section_path") or [""])[0]][:3]
        general = [SYNC, chunk("canopen-zh", "SDO"), chunk("cia402", "")]
        oms1 = [c for c in CHUNKS.values() if c["doc_id"] == "oms1-ss"][:3]
        searched = []

        def by_route(products):
            searched.append(list(products))
            return {"oms1": oms1}.get(products[0], []) if len(products) == 1 else series + general
        got, groups = infer_scope.s1_passages(fake_engine(by_route, None), "q", k=2)
        products, protocols = infer_scope.s1_families()
        self.assertEqual(searched, [[f] for f in products] + [protocols])
        self.assertEqual(got, oms1[:2] + series[:2] + general[:2])
        self.assertEqual(groups, [OMS1, DEV, G])

    def test_the_character_cap_drops_later_ranks_first(self):
        a = [c for c in CHUNKS.values() if c["doc_id"] == "oms1-ss"][:2]
        b = [c for c in CHUNKS.values() if c["doc_id"] == "oms2-ss"][:2]
        cap = len(mvp4.block(0, a[0])) + len(mvp4.block(0, b[0])) + 1
        got, _ = infer_scope.s1_passages(fake_engine(lambda p: {"oms1": a, "oms2": b}.get(p[0], []) if len(p) == 1 else [], None),
                                         "q", k=2, max_chars=cap)
        self.assertEqual(got, [a[0], b[0]])


class CiA402OverCan(unittest.TestCase):
    def test_route(self):
        q = "Using CiA 402 over CAN (not EtherCAT), what is RPDO1 (1600h) sub-index 03h mapped to by default?"
        route = RULE.route(q)
        self.assertEqual(route, ["cia402"])
        with patch.dict(os.environ, OFF):
            self.assertEqual(server.question_search_route(route, q), ["cia402"])
        with patch.dict(os.environ, ON):
            self.assertEqual(server.question_search_route(route, q), ["cia402", "canopen"])
            for other in ("CiA 402 的 6040h 是什麼？", "Can I use CiA 402 homing method 35?"):
                self.assertEqual(server.question_search_route(RULE.route(other), other), RULE.route(other), other)
            self.assertEqual(server.question_search_route(["dev"], "DEV 用 CAN 嗎"), ["dev", "canopen"])  # as before


class CallLlmPayload(unittest.TestCase):
    """The request body call_llm sends: the fact route's own schema and 2000 tokens unless the S1 path passes its own."""

    def body(self, **kw):
        sent = {}

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode()

        def urlopen(req, timeout=None):
            sent["body"] = json.loads(req.data.decode("utf-8"))
            return Resp()
        e = server.DemoEngine.__new__(server.DemoEngine)
        e.chunks = SERVED  # W2 (on as shipped) reads the served chunks, as DemoEngine.__init__ sets them
        e.replay, e.model_name, e.llm_model, e.llm_url = None, "m", "m", "http://127.0.0.1:1"
        with patch.object(server.urllib.request, "urlopen", urlopen):
            e.call_llm("q", [{"role": "user", "content": "x"}], **kw)
        return sent["body"]

    def test_default_is_the_fact_route_request(self):
        b = self.body()
        self.assertEqual((b["max_tokens"], b["response_format"]["json_schema"]["schema"]), (2000, mvp4.SCHEMA))

    def test_s1_values_are_passed_through(self):
        schema = infer_scope.s1_schema([OMS1_ENV, OMS2_ENV])
        b = self.body(schema=schema, max_tokens=infer_scope.S1_MAX_TOKENS)
        self.assertEqual(b["max_tokens"], 4000)
        self.assertEqual(b["response_format"]["json_schema"]["schema"]["properties"]["claims"]["maxItems"], 2)


class FamilyGroups(unittest.TestCase):
    """PM 2026-12-08: the decision counts groups by product family; a series chapter mapped to one family is that
    family's group."""
    DEV_CH = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and "DEV OD" in (c.get("section_path") or [""])[0])
    DEV_MAN = next(c for c in CHUNKS.values() if c["doc_id"] == "dev-um-zh")
    BVP_MAN = next(c for c in CHUNKS.values() if c["doc_id"] == "bvp-com-zh")

    def reply(self, passages):
        claims = [{"text": "預設值為 3。", "passage": i, "quote": "3", "cite": [p["doc_id"], p["pages"][0], p["pages"][0]]}
                  for i, p in enumerate(passages, 1)]
        ans = {"status": "answer", "reply": "預設值為 3。", "claims": claims, "dropped": []}
        groups = [scope.passage_scope(p) for p in passages]
        return infer_scope.s1_reply("預設值是多少？", json.dumps({"status": "answer"}), ans, passages, groups)

    def test_s1_group(self):
        self.assertEqual(infer_scope.s1_group(frozenset({"series:DEV", "dev"})), frozenset({"dev"}))
        self.assertEqual(infer_scope.s1_group(frozenset({"series:OMSX", "oms1"})), frozenset({"oms1"}))
        self.assertEqual(infer_scope.s1_group(frozenset({"series:M0X"})), frozenset({"series:M0X"}))  # no family
        self.assertEqual(infer_scope.s1_group(frozenset({"series:A", "a", "b"})), frozenset({"series:A", "a", "b"}))
        self.assertEqual(infer_scope.s1_group(frozenset({"bvp"})), frozenset({"bvp"}))
        self.assertEqual(infer_scope.s1_group(G), G)

    def test_dev_series_chapter_and_dev_manual_same_value_is_one_group(self):
        self.assertEqual(scope.passage_scope(self.DEV_CH), frozenset({"series:DEV", "dev"}))
        ans, gate, _ = self.reply([self.DEV_CH, self.DEV_MAN])
        self.assertEqual((ans["status"], gate), ("clarify", "s1_one"))
        self.assertEqual(infer_scope.s1_schema([self.DEV_CH, self.DEV_MAN])["properties"]["claims"]["maxItems"], 1)

    def test_dev_series_chapter_and_bvp_manual_same_value_answers(self):
        ans, gate, _ = self.reply([self.DEV_CH, self.BVP_MAN])
        self.assertEqual((ans["status"], gate), ("answer", "s1_same"))


if __name__ == "__main__":
    unittest.main()


class ShippedDefault(unittest.TestCase):
    """S4 (2026-12-09): the shipped setting is S1 on with DEXRAG_S1 absent (deploy pins it absent, gpu_flow1.sh unsets
    it); DEXRAG_S1=0 gives the pre-S1 answer at every S1 site."""

    @staticmethod
    def sites() -> tuple:
        abstain = {"status": "abstain", "reply": mvp4.ABSTAIN["zh"], "claims": []}
        top = [SYNC, chunk("canopen-zh", "SDO"), OMS2_ENV, DEV_SS, BVP_SS]
        insufficient = json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"})
        dev_um = [c for c in CHUNKS.values() if c["doc_id"] == "dev-um-zh"][:2]
        top3 = [SYNC, chunk("canopen-zh", "SDO"), chunk("canopen-en", "SDO"), *dev_um]
        q402 = "Using CiA 402 over CAN (not EtherCAT), what is RPDO1 (1600h) sub-index 03h mapped to by default?"
        return (flow.fixed("ask_product", "1017h 預設值？", abstain)["status"],
                fake_engine(lambda p: top, insufficient)._ask_fact("同步報文的 Vendor ID 是多少？")["status"],
                bool(series_check.verdict("1400h～1403h 的 Sub-index 02h 傳輸型態由哪個參數決定？")["differs"]),
                infer_scope.infer(fake_engine(lambda p: top3, None), "q")["gate"],
                server.question_search_route(RULE.route(q402), q402))

    def test_absent_is_on_and_zero_is_the_pre_s1_behaviour(self):
        with patch.dict(os.environ):
            os.environ.pop("DEXRAG_S1", None)
            self.assertTrue(mvp4.s1_on())
            absent = self.sites()
        with patch.dict(os.environ, ON):
            on = self.sites()
        with patch.dict(os.environ, OFF):
            self.assertFalse(mvp4.s1_on())
            off = self.sites()
        self.assertEqual(absent, on)
        self.assertEqual(off, ("clarify", "clarify", True, "product_off", ["cia402"]))  # pre-S1, as each OFF case above
        self.assertEqual(on, ("abstain", "abstain", False, "protocol", ["cia402", "canopen"]))

    def test_the_service_pins_the_switch_absent(self):
        from deploy.config import ENGINE_ENV_ABSENT, T48
        self.assertIn("DEXRAG_S1", ENGINE_ENV_ABSENT)
        self.assertIsNone(T48["env"]["DEXRAG_S1"])
