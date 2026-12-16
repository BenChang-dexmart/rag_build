"""eval/run2/assemble.py on a local fixture (CPU, no model): the stored rows are made by the real demo/server.py
_ask_fact and flow.ask with switch off (as matrix.py run --flow writes them, W0 trace on), the expected ON replies by the
same code with DEXRAG_ROWPRINT=1; the assembler must give back both from the stored rows alone."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT)]
os.environ.setdefault("DEXRAG_MVP", "3")

import assemble as A  # noqa: E402
import flow  # noqa: E402
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import reason  # noqa: E402
import retrieve  # noqa: E402
from demo import server  # noqa: E402

CHUNKS = [json.loads(x) for x in (ROOT / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]
SW2 = next(c for c in CHUNKS if c["doc_id"] == "dev-ss" and "SW2 通訊 ID 設定 (D 版以後)" in c["text"])
DEV = next(c for c in CHUNKS if c["doc_id"] == "dev-com-zh" and "| 3304h | 3314h |" in c["text"])
D_ROW = "|5|6|0|1|"  # dev-ss p4, SW2 table (D 版以後), as test_rowprint.py
Q_SW2 = "DEV D 版 SW2-1 ON、SW2-2 OFF 時軸 1 的 ID？"
Q_W2 = "寄存器 3314h 這個是做什麼用的？"
Q_S1 = "軸 1 的 ID？"


def raw(text: str, quote: str = D_ROW) -> str:
    return json.dumps({"status": "answer", "answer_type": "concise", "claims": [{"text": text, "passage": 1, "quote": quote}]},
                      ensure_ascii=False)


# id -> (set, question, retrieval, model output, controller choice, further-step reply or None)
CASES = {
    "rq-1": ("dev_rowq", Q_SW2, (["dev"], [SW2["chunk_id"]], [SW2]), raw("軸 1 的 ID 為 9。"), "finish", None),
    "d-1": ("dev150", Q_SW2, (["dev"], [SW2["chunk_id"]], [SW2]), raw("軸 1 的 ID 為 5。"), "handoff", None),
    "d-2": ("dev_sibling", Q_SW2, (["dev"], [SW2["chunk_id"]], [SW2]), raw("軸 1 的 ID 為 5。"), "selection",
            {"status": "abstain", "reply": "選型步驟沒有答案", "claims": []}),
    "d-3": ("dev_table", Q_SW2, (["dev"], [SW2["chunk_id"]], [SW2]), raw("軸 1 的 ID 為 9。"), "selection",
            {"status": "answer", "reply": "選型步驟的回答", "claims": [], "final": False}),
    "s1-1": ("dev_neg", Q_S1, ([], [], []), raw("軸 1 的 ID 為 9。"), "finish", None),
    "np-1": ("dev_noprod", Q_W2, ([], [], []), raw("3314h 是報警履歷 5。", "| 3304h | 3314h | 05 | 報警履歷 5 | 顯示報警履歷近期 2~10 筆。 |"),
             "finish", None),
}


def engine(case) -> server.DemoEngine:
    _set, _q, ret, out, _c, _f = case
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.lock, e.titles, e.replay, e.llm_model, e.model_name = threading.Lock(), {}, None, "m", "m"
    e.rule, e.chunks = retrieve.Analyzer(retrieve.DEFAULT), CHUNKS
    e.retrieve_chunks = lambda q: ret
    e.retrieve_chunks_for_products = lambda q, products: (products, [DEV["chunk_id"]], [DEV])
    e.call_llm = lambda q, messages, schema=None, max_tokens=None: out
    return e


def served(cid: str, on: bool) -> dict:
    """The matrix.py flow row (reply, the fact reply the controller saw) as the server makes it."""
    case = CASES[cid]
    s, q, _r, _o, choice, further = case
    e, facts = engine(case), []
    saved = e._ask_fact
    e._ask_fact = lambda *a, **k: facts.append(saved(*a, **k)) or facts[-1]
    env = {"DEXRAG_ONESERIES": "1"} | ({"DEXRAG_ROWPRINT": "1"} if on else {})
    no_infer = {"scope": None, "families": [], "gate": "weak_evidence", "passages": [], "searched": []}
    with patch.dict(os.environ, env), patch.object(reason, "ask_live", lambda *a, **k: json.loads(json.dumps(further))), \
            patch.object(infer_scope, "infer", return_value=no_infer), \
            patch.object(infer_scope, "s1_passages", return_value=([SW2], [])):
        os.environ.pop("DEXRAG_S1", None)
        if not on:
            os.environ.pop("DEXRAG_ROWPRINT", None)
        reply = flow.ask(e, q, ctl={"next": choice, "reason": "fixture"})
    return {"id": cid, "set": s, "step": "flow", "phase": 8, "reply": reply, "fact": facts[0]}


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.off = {cid: served(cid, False) for cid in CASES}
        cls.on = {cid: served(cid, True)["reply"]["reply"] for cid in CASES}
        cls.qs = {cid: c[1] for cid, c in CASES.items()}
        cls.by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
        cls.rundir = cls.tmp / "run2"
        for cid, row in cls.off.items():
            d = cls.rundir / row["set"]
            d.mkdir(parents=True, exist_ok=True)
            with open(d / "matrix.jsonl", "a") as f:  # json round trip: the assembler reads what a run wrote
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        cls.rows = A.read_rows(cls.rundir)
        cls.out, cls.summary = A.assemble(cls.rows, cls.qs, cls.by_id)
        cls.got = {x["id"]: x for x in cls.out}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_the_fixture_covers_the_paths(self):
        self.assertEqual(A.path_of(self.off["s1-1"]["fact"]), "s1")
        self.assertEqual(self.off["np-1"]["fact"]["trace"]["gate"], "one_series")
        self.assertIn("llm_raw", self.off["rq-1"]["fact"]["trace"])
        self.assertEqual(self.off["rq-1"]["fact"]["trace"]["dropped"][0]["quote"], D_ROW)  # W0: the dropped quote kept
        self.assertEqual(self.off["rq-1"]["fact"]["status"], "abstain")  # OFF: the number check dropped the sentence
        self.assertIn("further step gave no answer; fact reply kept", self.off["d-2"]["reply"]["flow"]["reason"])
        self.assertIn("fact", self.off["d-3"]["reply"])  # the further step's reply stood

    def test_off_is_the_stored_reply_and_on_is_the_server_with_the_switch_on(self):
        self.assertEqual(self.summary["status"], {"assembled": len(CASES)})
        for cid in CASES:
            self.assertEqual(self.got[cid]["off"], self.off[cid]["reply"]["reply"], cid)
            self.assertEqual(self.got[cid]["on"], self.on[cid], cid)

    def test_differs_only_where_w1_prints_a_row(self):
        differs = {cid for cid, x in self.got.items() if x["differs"]}
        self.assertEqual(differs, {"rq-1", "d-1", "d-2", "np-1"})
        self.assertIn("｜軸 1 ID=5｜", self.got["rq-1"]["on"])
        self.assertEqual(self.got["s1-1"]["on"], self.got["s1-1"]["off"])  # S1 path: no row printing
        self.assertEqual(self.got["d-3"]["on"], "選型步驟的回答")  # the further step's answer stands in both

    def test_new_set_rate_counts_kept_and_dropped_table_claims(self):
        ns = self.summary["new_sets"]
        self.assertEqual((ns["table-row claims"], ns["printed as a row"], ns["rate"], ns["stop_rule_C"]), (2, 2, 1.0, False))
        self.assertEqual(ns["rate_kept_and_dropped_reference_only"], 1.0)

    def test_the_stop_rule_rate_is_over_kept_claims_and_the_other_is_reference(self):
        claims = [(True, True, ""), (True, False, "no header row"), (False, False, "dropped"), (False, False, "dropped")]
        with patch.object(A, "table_claims", return_value=claims):
            _, summary = A.assemble([r for r in self.rows if r[1]["id"] == "rq-1"], self.qs, self.by_id)
        ns = summary["new_sets"]
        self.assertEqual((ns["kept table-row claims"], ns["kept printed as a row"], ns["rate"], ns["stop_rule_C"]),
                         (2, 1, 0.5, True))
        self.assertEqual((ns["table-row claims"], ns["printed as a row"], ns["rate_kept_and_dropped_reference_only"]),
                         (4, 1, 0.25))

    def test_a_row_the_assembler_cannot_reproduce_gets_no_on_reply(self):
        bad = json.loads(json.dumps(self.off["d-1"]))
        bad["reply"]["reply"] += " "
        out, summary = A.assemble([("dev150", bad)], self.qs, self.by_id)
        self.assertEqual((out[0]["status"], out[0]["on"], summary["off_mismatch_ids"]), ("off_mismatch", None, ["d-1"]))
        gone = json.loads(json.dumps(self.off["d-1"]))
        del gone["fact"]["trace"]["llm_raw"]
        self.assertEqual(A.assemble([("dev150", gone)], self.qs, self.by_id)[0][0]["status"], "off_mismatch")

    def test_a_further_reply_the_run_did_not_keep_is_not_assembled(self):
        row = json.loads(json.dumps(self.off["d-2"]))  # fact clarify, the further step gave none: ON abstain needs it
        self.assertIsNone(A.final_reply(Q_SW2, row, {"status": "abstain", "reply": "x"}, "answer"))
        self.assertEqual(A.final_reply(Q_SW2, row, {"status": "answer", "reply": "y"}, "abstain"), "y")

    def test_run1_check_compares_only_unchanged_inputs(self):
        run1 = self.tmp / "run1"
        (run1 / "dev").mkdir(parents=True)
        rows1 = [json.loads(json.dumps(self.off[c])) for c in ("d-1", "d-2", "d-3", "s1-1")]
        rows1[1]["reply"]["reply"] = "run1 said something else"  # same inputs, other reply: must be flagged
        rows1[2]["fact"]["trace"]["chunk_ids"] = [DEV["chunk_id"]]  # other passages: inputs changed, not compared
        (run1 / "dev" / "matrix.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows1))
        sha = lambda name: hashlib.sha256(name.encode()).hexdigest()  # noqa: E731
        sets = lambda names: {"sets": [{"set": n, "file": n, "rows": 1, "sha256": sha(n)} for n in names]}  # noqa: E731
        (run1 / "dev" / "provenance.json").write_text(json.dumps(sets(["dev150", "dev_sibling", "dev_table", "dev_neg"])))
        for d in self.rundir.iterdir():
            (d / "provenance.json").write_text(json.dumps(sets([d.name])))
        (self.rundir / "dev_neg" / "provenance.json").write_text(json.dumps(sets(["other"]) | {"sets": [
            {"set": "dev_neg", "file": "x", "rows": 1, "sha256": "changed"}]}))
        got = A.against_run1(self.rows, self.rundir, run1, ROOT, self.by_id)
        self.assertEqual(got["population"], 4)  # d-1, d-2, d-3, s1-1 (rq-1 and np-1 are new sets)
        self.assertEqual((got["inputs unchanged"], got["identical"], got["unchanged_but_different"]), (2, 1, ["d-2"]))
        self.assertEqual(got["changed_by"], {"chunk ids": 1, "question file": 1})
        # a 511 row W2 routed is never compared with run1 (no OFF-without-W2 on CPU): inputs changed, W2 route change
        w2 = [(n, json.loads(json.dumps(r))) for n, r in self.rows]
        next(r for _, r in w2 if r["id"] == "d-2")["fact"]["trace"]["gate"] = "one_series"
        got = A.against_run1(w2, self.rundir, run1, ROOT, self.by_id)
        self.assertEqual((got["inputs unchanged"], got["unchanged_but_different"]), (1, []))
        self.assertEqual(got["changed_by"], {"chunk ids": 1, "question file": 1, "W2 route change": 1})

    def test_w2_routed_rows_are_marked_and_counted(self):
        self.assertEqual({cid for cid, x in self.got.items() if x["w2_route_change"]}, {"np-1"})
        self.assertEqual(self.summary["w2_route_change"], {"count": 1, "in_511": 0, "ids": ["np-1"]})


if __name__ == "__main__":
    unittest.main()
