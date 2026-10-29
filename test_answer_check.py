"""Generation-1 item 27 (stdlib unittest, no GPU): C1-C7 with passing and failing fixtures, C2 support spans (rev 3), C4 lookup
restrictions on real lookup.jsonl records (synthetic questions; no dev or sealed text), C5 authorisation, R5 output.
Prints nothing but test names."""
import ast
import copy
import json
import unittest
from pathlib import Path

import answer_check as AC
import g1a
import package2 as P2
import replies
from test_package import Fake, chunk

TABLE = ("說明如下。\n| Object | Description | Data Type | 預設值 | 參考值 |\n|---|---|---|---|---|\n"
         "| 6040h | Controlword | Unsigned16(rw) | 0 | 15 |\n| 6060h | Modes of operation | Integer8(rw) | 1 | 8 |")
PROSE = "額定扭矩為 3.2 Nm。最大轉速為 3000 rpm（24V 供電時）。\n請先設定參數 09-26 後重新上電。"


def pkg(question="額定扭矩是多少？", products=("pji57",), texts=None, lookup=False, prods=None):
    texts = texts or [PROSE, TABLE, "其他", "其他二", "其他三", "其他四"]
    prods = prods or ["pji57", None, None, None, None, None]
    hs = []
    for i, (t, pr) in enumerate(zip(texts, prods)):
        c = chunk(i, pr, t)
        c["section_path"] = ["額定扭矩規格 Rated torque", f"S{i}"] if i == 0 else ["Object table", f"S{i}"]
        c["title"] = "額定扭矩 Controlword 規格書"
        hs.append((10.0 - i, c))
    return P2.build(question, Fake(hs, products=products), lookup=lookup)


def cid(p, i):
    return p["answer_view"]["evidence"][i]["chunk_id"]


def claim(**k):
    c = {"id": "c1", "kind": "value", "product": None, "attribute": "", "value": None, "unit": None, "condition": None,
         "evidence": [], "support": [], "lookup_field": None, "qualified": False, "text": "x"}
    c.update(k)
    return c


def out(*claims, lang="zh", status="answer"):
    return {"status": status, "lang": lang, "claims": list(claims)}


class Base(unittest.TestCase):
    def ok(self, o, p, **k):
        r = AC.check(o, p, **k)
        self.assertTrue(r["ok"], r["failures"])

    def fails(self, o, p, code, **k):
        r = AC.check(o, p, **k)
        self.assertFalse(r["ok"])
        self.assertTrue(any(c.startswith(code) for c in r["codes"]), r["codes"])


class C1(Base):
    def setUp(self):
        self.p = pkg()
        self.good = claim(product="pji57", attribute="額定扭矩", value="3.2", unit="Nm", evidence=[cid(self.p, 0)],
                          support=[{"id": cid(self.p, 0), "quote": "額定扭矩為 3.2 Nm。"}])

    def test_pass(self):
        self.ok(out(self.good), self.p)

    def test_no_citation(self):
        self.fails(out(claim(**{**self.good, "evidence": []})), self.p, "C1_NO_EVIDENCE")

    def test_not_in_citations(self):
        self.fails(out(claim(**{**self.good, "evidence": [cid(self.p, 0), "doc:v9:s999:c000"]})), self.p, "C1_NOT_IN_CITATIONS")

    def test_support_not_in_evidence(self):
        self.fails(out(claim(**{**self.good, "evidence": [cid(self.p, 1)]})), self.p, "C1_SUPPORT_NOT_IN_EVIDENCE")


class C2(Base):
    def setUp(self):
        self.p = pkg()
        self.c0, self.c1 = cid(self.p, 0), cid(self.p, 1)

    def v(self, **k):
        base = dict(product="pji57", attribute="額定扭矩", value="3.2", unit="Nm", evidence=[self.c0],
                    support=[{"id": self.c0, "quote": "額定扭矩為 3.2 Nm。"}])
        return claim(**{**base, **k})

    def test_quote_only_in_title_or_section_path(self):
        for q in ("額定扭矩規格 Rated torque", "額定扭矩 Controlword 規格書"):
            self.fails(out(self.v(support=[{"id": self.c0, "quote": q}])), self.p, "C2_QUOTE_NOT_IN_BODY")

    def test_value_unit_split_across_quotes(self):
        self.fails(out(self.v(support=[{"id": self.c0, "quote": "額定扭矩為 3.2"}, {"id": self.c0, "quote": "Nm"}])), self.p, "C2")
        two = [{"id": self.c0, "quote": "額定扭矩為 3.2 Nm。"}, {"id": self.c0, "quote": "最大轉速為 3000 rpm（24V 供電時）。"}]
        self.fails(out(self.v(support=two)), self.p, "C2_VALUE_ONE_QUOTE")

    def test_value_not_in_quote(self):
        self.fails(out(self.v(value="3.5")), self.p, "C2_VALUE_SPAN")

    def test_attribute_only_in_heading(self):
        # "規格" occurs only in the section path / title, never in the quote
        self.fails(out(self.v(attribute="額定扭矩規格")), self.p, "C2_ATTRIBUTE_NOT_IN_QUOTE")

    def test_table_header_own_column_passes(self):
        q = "| 6040h | Controlword | Unsigned16(rw) | 0 | 15 |"
        self.ok(out(self.v(product=None, attribute="6040h 參考值", value="15", unit=None, evidence=[self.c1],
                           support=[{"id": self.c1, "quote": q}])), self.p)

    def test_table_header_other_column_fails(self):
        q = "| 6040h | Controlword | Unsigned16(rw) | 0 | 15 |"
        self.fails(out(self.v(product=None, attribute="6040h 預設值", value="15", unit=None, evidence=[self.c1],
                              support=[{"id": self.c1, "quote": q}])), self.p, "C2_ATTRIBUTE_NOT_IN_ROW")

    def test_attribute_in_other_cell_fails(self):
        # "Controlword" sits in the Description cell, neither the value's column header nor the row label (first cell)
        q = "| 6040h | Controlword | Unsigned16(rw) | 0 | 15 |"
        self.fails(out(self.v(product=None, attribute="Controlword 參考值", value="15", unit=None, evidence=[self.c1],
                              support=[{"id": self.c1, "quote": q}])), self.p, "C2_ATTRIBUTE_NOT_IN_ROW")

    def test_condition_term_absent_fails(self):
        self.fails(out(self.v(attribute="最大轉速", value="3000", unit="rpm", condition="48V 供電時",
                              support=[{"id": self.c0, "quote": "最大轉速為 3000 rpm（24V 供電時）。"}])), self.p, "C2_CONDITION")
        self.fails(out(self.v(attribute="最大轉速", value="3000", unit="rpm", condition="無負載",
                              support=[{"id": self.c0, "quote": "最大轉速為 3000 rpm（24V 供電時）。"}])), self.p, "C2_CONDITION")

    def test_condition_in_span_passes(self):
        self.ok(out(self.v(attribute="最大轉速", value="3000", unit="rpm", condition="24V 供電時",
                           support=[{"id": self.c0, "quote": "最大轉速為 3000 rpm（24V 供電時）。"}])), self.p)

    def test_hex_and_param_forms(self):
        q = "| 0x6040 | Controlword | Unsigned16(rw) | 0 | 15 |"  # B2: 0x6040 == 6040h
        self.ok(out(self.v(product=None, attribute="6040h 預設值", value="0", unit=None, evidence=[self.c1],
                           support=[{"id": self.c1, "quote": q}])), self.p)
        st = claim(kind="statement", product="pji57", attribute="步驟", text="先設定參數 p09.26 再重新上電。", evidence=[self.c0],
                   support=[{"id": self.c0, "quote": "請先設定參數 09-26 後重新上電。"}])
        self.ok(out(st), self.p)

    def test_statement_token_missing(self):
        st = claim(kind="statement", product="pji57", attribute="步驟", text="設定參數 09-27 後重新上電。", evidence=[self.c0],
                   support=[{"id": self.c0, "quote": "請先設定參數 09-26 後重新上電。"}])
        self.fails(out(st), self.p, "C2_STATEMENT_TOKEN")

    def test_quote_form(self):
        self.fails(out(self.v(support=[{"id": self.c0, "quote": "額定扭矩為 3.2 Nm。\n最大"}])), self.p, "C2_QUOTE_FORM")

    def test_sub_index_form(self):
        p = pkg(texts=["子索引 01h 為 Highest sub-index。", TABLE, "a", "b", "c", "d"], prods=[None] * 6, products=())
        st = claim(kind="statement", attribute="sub-index", text="子索引 01h 是 Highest sub-index。", evidence=[cid(p, 0)],
                   support=[{"id": cid(p, 0), "quote": "子索引 01h 為 Highest sub-index。"}])
        self.ok(out(st), p)
        self.fails(out(claim(**{**st, "text": "子索引 02h 是 Highest sub-index。"})), p, "C2_STATEMENT_TOKEN")


class C3(Base):
    def test_protocol_claim_naming_product_fails(self):
        p = pkg()
        c1 = cid(p, 1)
        q = "| 6040h | Controlword | Unsigned16(rw) | 0 | 15 |"
        self.fails(out(claim(product="pji57", attribute="6040h 參考值", value="15", evidence=[c1],
                             support=[{"id": c1, "quote": q}])), p, "C3_PRODUCT_ON_PROTOCOL_ONLY")

    def test_product_not_in_route(self):
        p = pkg()
        c0 = cid(p, 0)
        self.fails(out(claim(product="pji78", attribute="額定扭矩", value="3.2", unit="Nm", evidence=[c0],
                             support=[{"id": c0, "quote": "額定扭矩為 3.2 Nm。"}])), p, "C3")

    def test_null_product_citing_product_chunk(self):
        c = dict(product=None, attribute="額定扭矩", value="3.2", unit="Nm")
        p = pkg()
        self.ok(out(claim(**c, evidence=[cid(p, 0)], support=[{"id": cid(p, 0), "quote": "額定扭矩為 3.2 Nm。"}])), p)
        p2 = pkg(products=())  # route names no product: a null-product claim may not cite a product chunk
        self.fails(out(claim(**c, evidence=[cid(p2, 0)], support=[{"id": cid(p2, 0), "quote": "額定扭矩為 3.2 Nm。"}])), p2,
                   "C3_NULL_PRODUCT_CITES_PRODUCT")


class C67(Base):
    def setUp(self):
        self.p = pkg()

    def test_parse_lang_dup(self):
        self.fails("not json", self.p, "C7_PARSE")
        self.fails(out(lang="en", status="insufficient"), self.p, "C7_LANG")
        c0 = cid(self.p, 0)
        good = claim(product="pji57", attribute="額定扭矩", value="3.2", unit="Nm", evidence=[c0],
                     support=[{"id": c0, "quote": "額定扭矩為 3.2 Nm。"}])
        self.fails(out(good, dict(good)), self.p, "C7_DUP_ID")

    def test_policy(self):
        self.fails(out(), self.p, "C6_ANSWER_NO_CLAIM")
        self.ok(out(status="insufficient"), self.p)
        c0 = cid(self.p, 0)
        good = claim(product="pji57", attribute="額定扭矩", value="3.2", unit="Nm", evidence=[c0],
                     support=[{"id": c0, "quote": "額定扭矩為 3.2 Nm。"}])
        self.fails(out(good, status="insufficient"), self.p, "C6_INSUFFICIENT_WITH_CLAIMS")
        np = copy.deepcopy(self.p)
        np["answer_view"]["decision"]["final"] = "CLARIFY"
        self.fails(out(status="insufficient"), np, "C6_NOT_PASS")

    def test_lang_rule(self):
        import generate
        self.assertEqual(generate.lang_of("PJI57 rated torque?"), "en")
        self.assertEqual(generate.lang_of("PJI57 扭"), "en")
        self.assertEqual(generate.lang_of("PJI57 扭矩"), "zh")


def lk_pkg(question):
    return pkg(question=question, products=(), prods=[None] * 6, lookup=True)


def g1a_rec(p, ids, verdict="answers"):
    return g1a.record(json.dumps({"verdict": verdict, "attribute": "a", "condition": None, "record_ids": ids}), p)


def lk_claim(row, header, index, value, **k):
    c = claim(product=None, attribute=k.pop("attribute", header), value=value, unit=None, evidence=[row["record_id"]],
              support=[{"id": row["record_id"], "quote": row["row_text"]}], lookup_field={"header": header, "index": index},
              qualified=True)
    c.update(k)
    return c


class C45(Base):
    def setUp(self):
        self.p = lk_pkg("6071h 的單位是什麼？")  # VALUE_CONFLICT / CONTEXT_VARIANTS rows (Lookup-1 6071h fixture)
        self.rows = self.p["answer_view"]["lookup"]
        self.r0 = self.rows[0]
        self.assertIn("VALUE_CONFLICT", self.r0["claim_restrictions"])
        self.rec = g1a_rec(self.p, [x["record_id"] for x in self.rows])
        self.good = lk_claim(self.r0, "重要注意事項", 4, "千分之額定電流", attribute="重要注意事項")

    def test_pass_with_valid_g1a(self):
        self.assertTrue(g1a.valid(self.rec, self.p))
        self.ok(out(self.good), self.p, setting="G1a", g1a_record=self.rec)

    def test_c5_blocked(self):
        self.fails(out(self.good), self.p, "C5_LOOKUP_NOT_ALLOWED", setting="rows-context")
        self.fails(out(self.good), self.p, "C5_NO_VALID_G1A", setting="G1a", g1a_record=None)
        self.fails(out(self.good), self.p, "C5_NO_VALID_G1A", setting="G1a", g1a_record=g1a_rec(self.p, [self.r0["record_id"]], "partial"))
        other = g1a_rec(self.p, [self.rows[1]["record_id"]])
        self.fails(out(self.good), self.p, "C5_RECORD_NOT_AUTHORISED", setting="G1a", g1a_record=other)
        outside = g1a_rec(self.p, ["canopen:x#t1r1"])
        self.assertFalse(g1a.valid(outside, self.p))
        self.fails(out(self.good), self.p, "C5_NO_VALID_G1A", setting="G1a", g1a_record=outside)

    def test_g1a_digest_binding(self):
        bad = dict(self.rec, submitted_digest="0" * 64)
        self.assertFalse(g1a.valid(bad, self.p))
        self.assertEqual(self.rec["submitted_digest"], self.p["trace"]["full_ans_input_sha256"])

    def test_lookup_quote_not_row_text(self):
        c = dict(self.good, support=[{"id": self.r0["record_id"], "quote": "千分之額定電流"}])
        self.fails(out(c), self.p, "C2_LOOKUP_QUOTE_NOT_ROW_TEXT", setting="G1a", g1a_record=self.rec)

    def test_unqualified_and_product(self):
        self.fails(out(dict(self.good, qualified=False)), self.p, "C4_UNQUALIFIED", setting="G1a", g1a_record=self.rec)
        self.fails(out(dict(self.good, product="pji57")), self.p, "C4_APPLICABILITY_UNRESOLVED", setting="G1a", g1a_record=self.rec)

    def test_variants_one_record_and_same_context(self):
        two = dict(self.good, evidence=[self.r0["record_id"], self.rows[1]["record_id"]])
        self.fails(out(two), self.p, "C4_VARIANTS_ONE_RECORD", setting="G1a", g1a_record=self.rec)
        a = self.good
        b = dict(self.good, id="c2", value="0.1 % Rated Torque")  # same record context, different value
        self.fails(out(a, b), self.p, "C4", setting="G1a", g1a_record=self.rec)

    def test_condition_other_family_or_section(self):
        self.fails(out(dict(self.good, condition="OMSX 驅動器")), self.p, "C4_CONDITION_OTHER_FAMILY", setting="G1a", g1a_record=self.rec)
        self.fails(out(dict(self.good, condition="14.2 節")), self.p, "C4_CONDITION_OTHER_SECTION", setting="G1a", g1a_record=self.rec)

    def test_field_by_header_and_index_duplicate_header(self):
        p = lk_pkg("6063h 的說明？")
        row = p["answer_view"]["lookup"][0]
        rec = g1a_rec(p, [row["record_id"]])
        # verbatim table_header repeats 'Object Description' (index 0 and 1); Lookup-1.1 labels the record cells
        # Object / Description. Either label at the right index passes; the value must be in the cell at that index.
        good = lk_claim(row, "Object Description", 0, "6063h", attribute="Object Description", kind="value")
        self.ok(out(good), p, setting="G1a", g1a_record=rec)
        self.ok(out(dict(good, lookup_field={"header": "Object", "index": 0})), p, setting="G1a", g1a_record=rec)
        self.fails(out(dict(good, lookup_field={"header": "Description", "index": 0})), p, "C4_FIELD_NOT_IN_RECORD",
                   setting="G1a", g1a_record=rec)
        self.fails(out(dict(good, lookup_field={"header": "Object Description", "index": 1})), p, "C4_VALUE_NOT_IN_CELL",
                   setting="G1a", g1a_record=rec)
        self.fails(out(dict(good, lookup_field={"header": "Object Description", "index": 2})), p, "C4_FIELD_NOT_IN_RECORD",
                   setting="G1a", g1a_record=rec)

    def test_default_keyword_and_reference(self):
        p = lk_pkg("參數 01-11 的預設值是多少？")
        row = p["answer_view"]["lookup"][0]
        rec = g1a_rec(p, [row["record_id"]])
        good = lk_claim(row, "預設值", 1, "6", attribute="01-11 控制模式 預設值")
        self.ok(out(good), p, setting="G1a", g1a_record=rec)
        bad = lk_claim(row, "描述", 2, "6", attribute="控制模式 default")
        self.fails(out(bad), p, "C4_DEFAULT_NOT_DEFAULT_COLUMN", setting="G1a", g1a_record=rec)
        p3 = lk_pkg("1000h 的參考值？")
        r3 = next(x for x in p3["answer_view"]["lookup"] if "s035" in x["record_id"])
        rec3 = g1a_rec(p3, [r3["record_id"]])
        ref_as_default = lk_claim(r3, "參考值", 5, "00000000h", attribute="Device type 預設值")
        self.fails(out(ref_as_default), p3, "C4_REFERENCE_AS_DEFAULT", setting="G1a", g1a_record=rec3)

    def test_every_restriction_code_requires_qualification(self):
        for q in ("6071h 的單位是什麼？", "1000h 的參考值？", "6063h 的說明？"):
            p = lk_pkg(q)
            for row in p["answer_view"]["lookup"]:
                self.assertIn("APPLICABILITY_UNRESOLVED", row["claim_restrictions"])

    def test_qualification_from_record(self):
        import generate
        quals = generate.qualifications([self.good], self.p)
        rec = P2.index().by_id[self.r0["record_id"]]
        self.assertEqual(quals["c1"], AC.qualification(rec, self.r0["match"]))
        txt = replies.template_reply([self.good], self.p["answer_view"], "zh", quals)
        self.assertIn(quals["c1"], txt)


class R5(Base):
    def test_no_claim_text_only_checked_fields(self):
        p = pkg()
        c0 = cid(p, 0)
        v = claim(product="pji57", attribute="額定扭矩", value="3.2", unit="Nm", evidence=[c0],
                  support=[{"id": c0, "quote": "額定扭矩為 3.2 Nm。"}], text="SECRET MODEL PROSE 9.9")
        s = claim(id="c2", kind="statement", product="pji57", attribute="步驟", text="ANOTHER PROSE", evidence=[c0],
                  support=[{"id": c0, "quote": "請先設定參數 09-26 後重新上電。"}])
        self.ok(out(v, s), p)
        t = replies.template_reply([v, s], p["answer_view"], "zh")
        self.assertNotIn("PROSE", t)
        self.assertIn("PJI57的額定扭矩：3.2 Nm〔", t)
        self.assertIn("文件原文：「請先設定參數 09-26 後重新上電。」〔", t)
        self.assertIn("p. 0", t)


class GenericList(unittest.TestCase):
    def test_pinned_to_bm25_5_list(self):
        src = (Path(__file__).parent / "eval" / "g_measure.py").read_text("utf-8")
        node = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FW"
                    and isinstance(n.value, ast.Call))
        words = set(node.value.func.value.value.split())
        self.assertEqual(words, set(AC.GENERIC_ZH))



def _real_chunk_text(chunk_id):
    import json
    with open(AC.ROOT / "index" / "chunks.jsonl", encoding="utf-8") as f:
        for line in f:
            c = json.loads(line)
            if c["chunk_id"] == chunk_id:
                return c["text"]
    raise unittest.SkipTest(f"{chunk_id} not in index/chunks.jsonl")


class WholeSegment(Base):
    """Decision 16 (2026-10-29, reviewer finding 1): a quote equals one whole line / sentence / row, or a whole clause of a
    sentence longer than 300 characters; never a substring cutting inside a clause."""

    def st(self, p, q, **k):
        c0 = cid(p, 0)
        return claim(**{**dict(kind="statement", product="pji57", attribute="說明", evidence=[c0],
                               support=[{"id": c0, "quote": q}]), **k})

    def test_bv0_001_negation_fragment_fails(self):
        body = _real_chunk_text("pji57:A0-20260507-p3:s001:c000")
        p = pkg(texts=[body, TABLE, "其他", "其他二", "其他三", "其他四"])
        self.fails(out(self.st(p, "得揭露、複製或用於")), p, "C2_QUOTE_NOT_IN_BODY")
        self.fails(out(self.st(p, "不得揭露、複製或用於其他")), p, "C2_QUOTE_NOT_IN_BODY")  # a clause of a short sentence
        self.ok(out(self.st(p, "未經本公司（創盟電子工業股份有限公司）之書面同意，不得揭露、複製或用於其他")), p)

    def test_bv0_001_range_cell_value(self):
        body = _real_chunk_text("pji57:A0-20260507-p3:s001:c000")
        p = pkg(texts=[body, TABLE, "其他", "其他二", "其他三", "其他四"])
        c0, row = cid(p, 0), "| 0~30              | ±0.20mm           |"
        v = dict(product="pji57", attribute="DEFAULT TOLERANCE", evidence=[c0], support=[{"id": c0, "quote": row}])
        self.fails(out(claim(**v, value="0", unit="mm")), p, "C2_VALUE_NOT_WHOLE_CELL")   # reviewer case
        self.fails(out(claim(**v, value="30", unit=None)), p, "C2_VALUE_NOT_WHOLE_CELL")
        self.ok(out(claim(**v, value="0~30", unit=None)), p)
        self.ok(out(claim(**v, value="±0.20", unit="mm")), p)

    def test_row_and_sentence_whole(self):
        p, c1 = pkg(), None
        c1 = cid(p, 1)
        row = "| 6040h | Controlword | Unsigned16(rw) | 0 | 15 |"
        base = dict(product=None, attribute="6040h 參考值", value="15", unit=None, evidence=[c1])
        self.ok(out(claim(**base, support=[{"id": c1, "quote": row}])), p)
        self.ok(out(claim(**base, support=[{"id": c1, "quote": row.strip("|").strip()}])), p)  # outer pipes optional
        self.fails(out(claim(**base, support=[{"id": c1, "quote": "| 6040h | Controlword | Unsigned16(rw) | 0 |"}])), p,
                   "C2_QUOTE_NOT_IN_BODY")
        self.fails(out(self.st(p, "最大轉速為 3000 rpm")), p, "C2_QUOTE_NOT_IN_BODY")  # cut inside a sentence
        self.ok(out(self.st(p, "請先設定參數 09-26 後重新上電")), p)  # whole line, final 。 optional
        self.fails(out(claim(**{**base, "unit": "ms"}, support=[{"id": c1, "quote": row}])), p, "C2_VALUE")

    def test_unit_from_label_cell(self):
        # reviewer r2 (decision 16): unit may sit in the row's label cell; never in an unrelated cell
        body = _real_chunk_text("pji106:A0-20260507-p4:s000:c000")
        p = pkg(texts=[body, TABLE, "其他", "其他二", "其他三", "其他四"], products=("pji106",), prods=["pji106", None, None, None, None, None])
        c0 = cid(p, 0)
        def v(row, **k):
            return claim(**{**dict(product="pji106", evidence=[c0], support=[{"id": c0, "quote": row}]), **k})
        self.ok(out(v("| 額定轉矩 (Rated Torque) [N.m]         | 10                   |", attribute="額定轉矩", value="10", unit="N.m")), p)
        self.ok(out(v("| 無載轉速 (Noload Output Speed) [RPM]  | 200±10%              |", attribute="無載轉速", value="200±10%",
                      unit="RPM")), p)
        other = "說明。\n| 項目 | 數值 | 備註 |\n|---|---|---|\n| 最高速度 | 3000 | 單位 rpm |"
        p2 = pkg(texts=[other, TABLE, "其他", "其他二", "其他三", "其他四"])
        c2 = cid(p2, 0)
        self.fails(out(claim(product="pji57", attribute="最高速度", value="3000", unit="rpm", evidence=[c2],
                             support=[{"id": c2, "quote": "| 最高速度 | 3000 | 單位 rpm |"}])), p2, "C2_VALUE_NOT_WHOLE_CELL")

    def test_long_sentence_clause(self):
        long = "本驅動器在出廠時已完成基本參數設定，" + "，".join(f"第{i}項設定值請依照現場負載條件調整" for i in range(1, 25)) + "，最後請重新上電。"
        self.assertGreater(len(long), 300)
        p = pkg(texts=[long, TABLE, "其他", "其他二", "其他三", "其他四"])
        self.ok(out(self.st(p, "第7項設定值請依照現場負載條件調整")), p)        # whole clause of a > 300 sentence
        self.ok(out(self.st(p, "最後請重新上電。")), p)                         # clause ending at the sentence end
        self.fails(out(self.st(p, "設定值請依照現場負載條件調整")), p, "C2_QUOTE_NOT_IN_BODY")  # cuts inside a clause
        self.fails(out(self.st(p, "第7項設定值請依照現場負載條件調整，第8項設定值請依照現場負載條件調整")), p,
                   "C2_QUOTE_NOT_IN_BODY")  # two clauses are not one segment


if __name__ == "__main__":
    unittest.main()
