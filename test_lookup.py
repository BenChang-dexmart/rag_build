"""Lookup-1 item 22 (stdlib unittest, no GPU): parser, normaliser, gate truth table, matching, item 7 (a)-(g) with corrupted
records and the stale-load refusal, sealed paths, spot-check fixtures. Prints ids only, never question text.
Runs under `python3 -m unittest test_lookup` and pytest. Needs `python3 lookup.py --build` (index/lookup.jsonl)."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import lookup as L
import retrieve as r

_IX = None


def ix() -> L.Index:
    global _IX
    if _IX is None:
        _IX = L.load()
    return _IX


def chunks() -> list[dict]:
    return r.load_chunks()


def chunk(cid: str) -> dict:
    return next(c for c in chunks() if c["chunk_id"] == cid)


CID = "canopen:v8-20260115-p5:"


def keys_of(q: str) -> list[tuple]:
    return [(k["type"], k["value"], k["sub"]) for k in L.detect(q)]


class Parser(unittest.TestCase):
    def test_continued_table_cites_own_chunk(self):
        a, b = L.chunk_records(chunk(CID + "s009:c001")), L.chunk_records(chunk(CID + "s009:c002"))
        self.assertEqual((len(a), len(b)), (20, 11))
        self.assertEqual(a[0]["table_header"], b[0]["table_header"])  # the continued table repeats its header
        self.assertTrue(all(x["source"]["chunk_id"] == CID + "s009:c001" for x in a))
        self.assertTrue(all(x["source"]["chunk_id"] == CID + "s009:c002" for x in b))

    def test_escaped_pipe_kept(self):
        c = {"chunk_id": "canopen:vX:s999:c000", "doc_id": "canopen", "title": "T", "version": "vX", "source_sha256": "0" * 64,
             "pages": [1, 1], "page_granularity": "page", "section_title": "14.1", "section_path": ["14 OMSX OD", "14.1  General"],
             "text": "| Index | Description | Sub-Index |\n|---|---|---|\n| 1001h | a \\| b | 00h |"}
        (x,) = L.chunk_records(c)
        self.assertEqual(x["cells"][1], ["Description", "a \\| b"])
        self.assertIn("a \\| b", x["row_text"])
        self.assertEqual([f for f in L.validate([x], [c]) if f["check"] != "e"], [])  # (a) compares the escaped form
        real = [y for cid in ("s053:c000", "s059:c000", "s067:c000") for y in L.chunk_records(chunk(CID + cid))
                if any("\\|" in cell for _, cell in y["cells"])]
        self.assertTrue(real, "the real \\| escapes (M0X / BVP / OMSX 1001h) are cell content")

    def test_merged_cell_value_cells_whole(self):
        x = next(y for y in L.chunk_records(chunk(CID + "s036:c000")) if len(y["keys"]) == 4)
        self.assertEqual([k["lo"] for k in x["keys"]], [0x1400, 0x1401, 0x1402, 0x1403])
        self.assertEqual(x["cells"][1][1], "RPDO1 通訊参數 RPDO2 通訊参數 RPDO3 通訊参數 RPDO4 通訊参數")

    def test_ranges_and_sub_ranges(self):
        self.assertEqual(L.parse_sub("01 ~ 10h"), (1, 0x10))
        self.assertEqual(L.parse_sub("01h ~ 20h"), (1, 0x20))
        self.assertEqual(L.parse_sub("00h"), (0, 0))
        (k,) = L.parse_key_cell("obj", "3001h to 3009h")
        self.assertEqual((k["lo"], k["hi"]), (0x3001, 0x3009))
        (k,) = L.parse_key_cell("can_id", "071h~076h")
        self.assertEqual((k["lo"], k["hi"]), (0x71, 0x76))
        (k,) = L.parse_key_cell("can_id", "081h~0FFh (080h+Node ID)")  # the parenthetical is never a key
        self.assertEqual((k["lo"], k["hi"]), (0x81, 0xFF))

    def test_ellipsis_not_expanded(self):
        x = L.chunk_records(chunk(CID + "s012:c000"))[0]
        self.assertEqual([k["lo"] for k in x["keys"]], [0x1400, 0x1401, 0x15FF, 0x1800, 0x1801, 0x19FF])

    def test_lookup11_merged_header_split(self):
        """Lookup-1.1 (ruling 9): the 3 T10 tables 17.5.2.1, 17.6.6.2, 17.7.8.1 get `Object` | `Description`; the verbatim
        header line and every cell value stay as extracted; nothing else is relabelled."""
        merged = "Object Description"
        hit = {}
        for c in chunks():
            for x in L.chunk_records(c):
                if L.split_row(x["table_header"])[:2] == [merged, merged]:
                    hit[c["chunk_id"]] = hit.get(c["chunk_id"], 0) + 1
                    self.assertEqual([h for h, _ in x["cells"]], ["Object", "Description", "Data Type", "功能說明", "重要注意事項"])
                    self.assertEqual([v for _, v in x["cells"]], L.split_row(x["row_text"]))
                    self.assertEqual(x["typed"]["name"], x["cells"][1][1] or None)
                    self.assertEqual(x["table_id"], "T10")
                else:
                    self.assertEqual([h for h, _ in x["cells"]], L.split_row(x["table_header"]))
        self.assertEqual(hit, {CID + "s130:c000": 9, CID + "s146:c000": 1, CID + "s157:c000": 12})
        sec = {tuple(L.section_numbers(chunk(cid)["section_path"]))[-1] for cid in hit}
        self.assertEqual(sec, {"17.5.2.1", "17.6.6.2", "17.7.8.1"})
        self.assertTrue(all(x["typed"]["name"] for x in ix().records if x["source"]["chunk_id"] in hit))
        head = [merged, merged, "Data Type", "功能說明", "重要注意事項"]
        self.assertEqual(L.header_labels("T7", head), head)  # other tables: verbatim
        self.assertEqual(L.header_labels("T10", head[:4] + ["Note"]), head[:4] + ["Note"])  # other layouts: verbatim

    def test_abort_inner_space(self):
        (k,) = L.parse_key_cell("abort", "0503 0000h")
        self.assertEqual(k["lo"], 0x05030000)

    def test_overlap_dedupe(self):
        c = chunk(CID + "s035:c001")
        twin = dict(c, chunk_id=CID + "s035:c009")  # same source, section and rows (as an overlap would repeat them)
        recs, rep = L.extract([c, twin])
        self.assertEqual(len(rep["dedupe"]), len(L.chunk_records(c)))
        self.assertTrue(all(x["source"]["chunk_id"] == c["chunk_id"] for x in recs))
        self.assertEqual(L.extract(chunks())[1]["dedupe"], [])  # none today (spec item 6)

    def test_context_rows_and_area_rows(self):
        recs = ix().records
        self.assertEqual(sum(x["table_id"] == "T10" and not x["keys"] for x in recs), 5)
        self.assertEqual(sum(x["area_row"] for x in recs), 17)


class Normaliser(unittest.TestCase):
    def test_item5_forms(self):
        for q in ("3046h", "0x3046", "3046H", "３０４６ｈ"):
            self.assertEqual(keys_of(q), [("obj", 0x3046, None)], q)
        for q in ("07-23", "P07-23", "P07.23", "參數 0723", "parameter 0723", "參數0723"):
            self.assertEqual(keys_of(q), [("param", 723, None)], q)
        for q in ("3046h:01h", "3046:01", "0x3046 sub 1", "3046h sub-index 01h", "3046h 子索引 1"):
            self.assertEqual(keys_of(q), [("obj", 0x3046, 1)], q)
        self.assertEqual(keys_of("3046h sub 10"), [("obj", 0x3046, 10)])  # decimal only after sub / sub-index / 子索引
        self.assertEqual(keys_of("3046:10"), [("obj", 0x3046, 0x10)])
        for q in ("abort 0503 0000h", "abort 0x05030000", "abort 05030000h"):
            self.assertEqual(keys_of(q), [("abort", 0x05030000, None)], q)
        for q in ("MIT 0x2", "MIT 0x02"):
            self.assertEqual(keys_of(q), [("mit_err", 2, None)], q)
        self.assertEqual(keys_of("MIT error 0xB"), [("mit_err", 11, None)])

    def test_never_keys(self):
        for q in ("3046", "bit 11-15", "bits 11-14", "method 11-14", "60 40 00 00", "60770010h"):
            self.assertEqual(keys_of(q), [], q)


class GateTruthTable(unittest.TestCase):
    def test_cues(self):
        self.assertEqual(keys_of("SDO abort 0x06020000"), [("abort", 0x06020000, None)])
        self.assertEqual(keys_of("0x06020000"), [])
        self.assertEqual(keys_of("EMCY 8130h"), [("emcy", 0x8130, None)])
        self.assertEqual(keys_of("8130h"), [])  # outside 1000h-6FFFh and no cue
        self.assertEqual(keys_of("COB-ID 181h"), [("can_id", 0x181, None)])
        self.assertEqual(keys_of("can id 0x601"), [("can_id", 0x601, None)])
        self.assertEqual(keys_of("181h"), [])
        self.assertEqual(keys_of("MIT 0x2"), [("mit_err", 2, None)])
        self.assertEqual(keys_of("0x2"), [])

    def test_claim_order(self):
        self.assertEqual(keys_of("EMCY 1000h"), [("emcy", 0x1000, None)])  # never 1000h Device type
        self.assertEqual(keys_of("1000h"), [("obj", 0x1000, None)])

    def test_two_digit(self):
        self.assertEqual(keys_of("0x80"), [])
        self.assertEqual(keys_of("MIT 0x80"), [])
        self.assertEqual(keys_of("0x02 錯誤碼"), [("mit_err", 2, None)])

    def test_cue_word_boundaries(self):
        self.assertEqual(keys_of("torque limit 0x2"), [])  # "limit" is not the cue "mit"


def q(t, v, sub=None):
    return {"type": t, "value": v, "sub": sub}


class Matching(unittest.TestCase):
    def test_area_rows_never_match(self):
        self.assertFalse(any(ix().by_id[m["record_id"]]["area_row"] for m in L.matches(ix(), q("obj", 0x1000))))
        self.assertEqual(L.matches(ix(), q("obj", 0x1100)), [])  # only inside 1000h to 1FFFh / 1000h to 1029h area rows

    def test_range_only_without_exact(self):
        ms = L.matches(ix(), q("obj", 0x3005))
        self.assertTrue(ms and all(m["match"] == "exact" for m in ms))
        ms = L.matches(ix(), q("obj", 0x3010))  # only the 8.2 range row 300Bh to 3013h
        self.assertEqual([(ix().by_id[m["record_id"]]["table_id"], m["match"]) for m in ms], [("T6", "range")])

    def test_labels_and_no_derived_number(self):
        ms = L.matches(ix(), q("obj", 0x3043, 0x17))
        kinds = {(ix().by_id[m["record_id"]]["table_id"], m["match"]) for m in ms}
        self.assertIn(("T10", "broad"), kinds)  # index-level row, sub-index requested
        self.assertTrue(any(k == "range" for _, k in kinds))  # the 參數 RAM: 07-XX, 01h ~ 20h rows
        for m in ms:
            x = ix().by_id[m["record_id"]]
            self.assertNotIn("07-23", x["row_text"])
            self.assertNotIn("07-23", m["matched_key"])
        self.assertTrue(all(m["match"] == "broad" for m in L.matches(ix(), q("obj", 0x1401))))
        exact = L.matches(ix(), q("obj", 0x1600, 1))
        self.assertTrue(any(m["match"] == "exact" for m in exact))
        self.assertTrue(all(m["match"] == "exact" or ix().by_id[m["record_id"]]["table_id"] == "T8" for m in exact))  # T8 ellipsis: broad

    def test_round_robin_and_caps(self):
        ms = L.matches(ix(), q("obj", 0x1600, 1))
        groups = [L.group_of(ix().by_id[m["record_id"]]) for m in ms]
        n = len(set(groups))
        self.assertGreater(len(ms), L.CAP_KEY)
        self.assertEqual(len(set(groups[:n])), n)  # one per group before any group repeats
        self.assertEqual(groups[0][0], "T7")  # no CiA 402 / overview row for 1600h:01h; OMSX is next in the order
        self.assertEqual(groups[0][1], "OMSX")
        ln = L.lane(ix(), "1600h:01h")
        self.assertEqual(len(ln["rows"]), L.CAP_KEY)
        self.assertTrue(all("TRUNCATED" in x["claim_restrictions"] for x in ln["rows"]) and ln["truncated"])
        self.assertEqual(sum(m["kept"] for m in ln["matches"]), L.CAP_KEY)
        self.assertEqual(len(ln["matches"]), len(ms))
        ln = L.lane(ix(), "1600h:01h 1601h:01h 1a00h:01h 1a01h:01h")
        self.assertEqual(len(ln["rows"]), L.CAP_PACKAGE)
        self.assertEqual(ln["per_key"][3]["n_kept"], 0)

    def test_order_cia402_overview_first(self):
        ms = L.matches(ix(), q("obj", 0x1001))
        self.assertEqual(ix().by_id[ms[0]["record_id"]]["table_id"], "T6")  # the overview before the families

    def test_value_conflict_6071(self):
        ln = L.lane(ix(), "6071h")
        self.assertTrue(ln["rows"])
        self.assertTrue(all("VALUE_CONFLICT" in x["claim_restrictions"] and "APPLICABILITY_UNRESOLVED" in x["claim_restrictions"]
                            for x in ln["rows"]))

    def test_no_record(self):
        ln = L.lane(ix(), "EMCY 1014h")
        self.assertEqual((ln["rows"], ln["no_record"]), ([], True))


class Item7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch = chunks()
        cls.recs, _ = L.extract(cls.ch)

    def fails(self, mutate, which=0):
        rs = copy.deepcopy(self.recs)
        mutate(rs[which])
        return {f["check"] for f in L.validate(rs, self.ch)}

    def test_clean(self):
        self.assertEqual(L.validate(self.recs, self.ch), [])
        self.assertEqual(L.counts(self.recs), L.LOOKUP_EXPECT)

    def test_a(self):
        self.assertIn("a", self.fails(lambda x: x.__setitem__("row_text", x["row_text"] + " ")))
        self.assertIn("a", self.fails(lambda x: x["cells"][1].__setitem__(1, "not in the row")))

    def test_b(self):
        self.assertIn("b", self.fails(lambda x: x["typed"].__setitem__("name", "changed")))

    def test_c(self):
        self.assertIn("c", self.fails(lambda x: x["keys"][0].__setitem__("lo", x["keys"][0]["lo"] + 1)))

    def test_d(self):
        self.assertIn("d", self.fails(lambda x: x["source"].__setitem__("pages", [999, 999])))
        self.assertIn("d", self.fails(lambda x: x["applicability"].__setitem__("label", "OMSX")))

    def test_e(self):
        self.assertIn("e", {f["check"] for f in L.validate(self.recs[1:], self.ch)})

    def test_f(self):
        self.assertIn("f", self.fails(lambda x: x["source"].__setitem__("chunk_id", "holdout_v7:x")))
        self.assertIn("f", self.fails(lambda x: x["applicability"].__setitem__("products", ["pji78"])))

    def test_g_stale_load(self):
        """The stale-load refusal when a page, version or source sha changes while the text is the same."""
        with tempfile.TemporaryDirectory() as d:
            idx, meta = Path(d) / "l.jsonl", Path(d) / "m.json"
            idx.write_text(L.jsonl_text(self.recs), encoding="utf-8")
            import hashlib
            meta.write_text(json.dumps({"lookup_source_sha256": L.source_digest(self.ch),
                                        "lookup_jsonl_sha256": hashlib.sha256(idx.read_bytes()).hexdigest()}), encoding="utf-8")
            self.assertEqual(len(L.load(idx, meta, self.ch).records), 1396)
            for field, val in (("pages", [1, 1]), ("version", "v9"), ("source_sha256", "f" * 64), ("section_path", ["x"]),
                               ("page_granularity", "block")):
                ch = copy.deepcopy(self.ch)
                ch[40][field] = val
                with self.assertRaisesRegex(SystemExit, "stale lookup index: rebuild"):
                    L.load(idx, meta, ch)
            idx.write_text(L.jsonl_text(self.recs[1:]), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "stale lookup index"):
                L.load(idx, meta, self.ch)

    def test_stored_index_matches_rebuild(self):
        self.assertEqual(L.INDEX.read_text("utf-8"), L.jsonl_text(self.recs))


class Eligible(unittest.TestCase):
    def test_forms_independent(self):
        self.assertTrue(L.written_forms("obj", 0x3046).search("3046:01"))
        self.assertTrue(L.written_forms("abort", 0x05030000).search("0503 0000h"))
        self.assertTrue(L.written_forms("param", 723).search("參數 0723"))
        self.assertFalse(L.written_forms("obj", 0x3046).search("3046"))

    def test_file_reproduces(self):
        self.assertEqual(json.loads(L.ELIGIBLE.read_text("utf-8")), json.loads(json.dumps(L.eligible())))


class SpotSample(unittest.TestCase):
    def test_strata_and_merged(self):
        seed = ix().meta["lookup_jsonl_sha256"]
        picks = L.spot_sample(ix(), seed)
        self.assertEqual(len(picks), 10)
        self.assertEqual(len({p["record_id"] for p in picks}), 10)
        self.assertGreaterEqual(sum(L.merged(ix().by_id[p["record_id"]]) for p in picks), 2)
        self.assertEqual(picks, L.spot_sample(ix(), seed))
        other = L.spot_sample(ix(), "0" * 64)
        self.assertGreaterEqual(sum(L.merged(ix().by_id[p["record_id"]]) for p in other), 2)

    # Spot-check failures become fixtures (item 9): record_id -> the corrected expectation. None so far.
    FIXTURES: dict = {}

    def test_fixtures(self):
        for rid, want in self.FIXTURES.items():
            self.assertEqual({k: ix().by_id[rid][k] for k in want}, want)


HOOK = r"""
import sys, json
seen = []
def hook(ev, args):
    if ev in ("open", "os.listdir", "os.scandir") and args and isinstance(args[0], (str, bytes)):
        seen.append(args[0] if isinstance(args[0], str) else args[0].decode("utf-8", "replace"))
sys.addaudithook(hook)
sys.path.insert(0, sys.argv[1])
import lookup, package2, retrieve
lookup.build(write=False)
ix = lookup.load()
assert not lookup.validate(ix.records, retrieve.load_chunks())
lookup.spot_sheet(ix, ix.meta["lookup_jsonl_sha256"])
package2.replay_dev(lookup=False, out=None)
package2.replay_dev(lookup=True, out=None)
print(json.dumps(seen))
"""


class Sealed(unittest.TestCase):
    def test_no_sealed_path(self):
        """Item 20: an audit hook on open during --build, --validate, --spot-sample, package2 --replay-dev [--lookup]."""
        res = subprocess.run([sys.executable, "-c", HOOK, str(L.ROOT)], cwd=L.ROOT, capture_output=True, text=True, timeout=900)
        self.assertEqual(res.returncode, 0, res.stderr[-2000:])
        seen = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertTrue(any(p.endswith("chunks.jsonl") for p in seen))
        bad = sorted({p for p in seen if any(s in p for s in L.SEALED)})
        self.assertEqual(bad, [], "sealed paths opened")


if __name__ == "__main__":
    unittest.main()
