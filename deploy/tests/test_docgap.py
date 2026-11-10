"""Deploy-1 33(g), 33(g2), 32(d) (RD-view part): docgap.py on synthetic logs only (no real or dev question text).
Temporary state roots under /data/tmp (outside the git tree). Run: deploy/.venv/bin/python -m pytest deploy/tests/test_docgap.py"""
from __future__ import annotations

import datetime as dt
import json
import math
import shutil
import tempfile
import unittest
import uuid
from pathlib import Path

from deploy import anchor, docgap, logstore
from deploy.config import TZ, Config

from deploy.tests.helpers import TMP_BASE  # noqa: E402  (env DEXRAG_TEST_TMP)
SECTIONS = {f"sec{x}": {"title": f"Manual {x}", "section_path": [f"Chapter {x}"], "pages": [1, 2]} for x in "ABCDEFGHIJ"}


# --- synthetic fixture builder (shared with test_curate) ---------------------------------------------------------------
def new_cfg() -> tuple[Config, Path]:
    TMP_BASE.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="dexrag-docgap-", dir=TMP_BASE))
    return Config(state=tmp / "state", handoff=tmp / "handoff", anchor=tmp / "anchor", export=tmp / "export"), tmp


def req(rid: str, day: dt.date, user: str = "u1", doc: str = "canopen", sec: str = "secA", prod: str | None = None,
        level: str = "L3", mode: str = "search", products=(), idents=(), question: str = "synthetic question",
        status: str = "ok", final: str | None = None, display: str | None = None) -> dict:
    ts = dt.datetime.combine(day, dt.time(10, 0), TZ).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    hits = [{"rank": 1, "chunk_id": f"{doc}-{sec}-c1", "doc_id": doc, "version": "1", "pages": [1], "section_key": sec,
             "product_id": prod, "score": 1.0}] if status == "ok" else []
    return {"kind": "request", "request_id": rid, "user": {"username": user, "display_name": display or f"Name {user}"},
            "user_level": level, "role": "staff", "client_ip": "10.0.0.2", "ts_start": ts, "ts_end": ts,
            "question": question, "question_nfkc": question, "n_tokens_rr": 5, "pii_flag": False, "mode": mode,
            "release_id": "rel", "tier_map_sha256": "x", "tier_corpus_sha256": "y", "query_tokens": [],
            "route": {"products": list(products), "filtered": bool(products)}, "identifiers": list(idents),
            "candidates": {"before_filter": 10, "after_filter": 10}, "hits": hits, "gate_nonfrozen": None,
            "package_id": None, "schema_version": None, "decision": {"final": final} if mode == "answer" else None,
            "answer": None, "citations": [h["chunk_id"] for h in hits] if mode == "answer" else None,
            "answer_check": None, "warnings": None, "models": None, "latency_ms": {"total": 10}, "status": status,
            "error_class": None, "record_level": level}


def fb(rid: str, day: dt.date, user: str = "u1", rating: str = "down", category: str | None = None,
       correction: str | None = None, hour: int = 11) -> dict:
    ts = dt.datetime.combine(day, dt.time(hour, 0), TZ).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    return {"kind": "feedback", "request_id": rid, "user": {"username": user, "display_name": f"Name {user}"},
            "rating": rating, "correction_text": correction, "category": category, "cited_wrong": [], "ts": ts}


def write_days(cfg: Config, days: dict[dt.date, list[dict]], do_anchor: bool = True) -> None:
    """One closed day file per date (chain across days), then the anchor copies the handoff digests."""
    for day in sorted(days):
        now = dt.datetime.combine(day, dt.time(12, 0), TZ)
        st = logstore.LogStore(cfg, clock=lambda now=now: now.astimezone(dt.timezone.utc))
        for r in days[day]:
            st.append(r)
        st.close_day()
        st.close()
    if do_anchor:
        anchor.run(cfg.handoff, cfg.anchor / "anchors.jsonl")


def ids(prefix: str = "r"):
    n = 0
    while True:
        n += 1
        yield f"{prefix}{n:05d}"


def wilson_indep(k: int, n: int) -> list[float]:
    """Independent Wilson (two-sided 95 %): bounds of p with |p̂ - p| = 1.96 sqrt(p(1-p)/n), solved as a quadratic."""
    z, ph = 1.959963984540054, k / n
    # (1 + z²/n) p² - (2p̂ + z²/n) p + p̂² = 0
    a, b, c = 1 + z * z / n, -(2 * ph + z * z / n), ph * ph
    disc = math.sqrt(b * b - 4 * a * c)
    return [round(max((-b - disc) / (2 * a), 0.0), 4), round(min((-b + disc) / (2 * a), 1.0), 4)]


class TestRDView(unittest.TestCase):
    def setUp(self):
        self.cfg, self.tmp = new_cfg()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _build_300(self):
        """300 requests in ISO week 2026-W43 (Mon 10-19 .. Sun 10-25), 5 clusters with feedback + 215 filler."""
        g, days = ids(), {}
        mon = dt.date(2026, 10, 19)

        def add(day_i, r, f=None):
            days.setdefault(mon + dt.timedelta(days=day_i), []).extend([r] + ([f] if f else []))
        # A: section canopen/secA, n=40, users u1-u4, 10 down (unclear), 5 up
        for i in range(40):
            rid = next(g)
            f = fb(rid, mon, f"u{i % 4 + 1}", "down", "unclear") if i < 10 else (
                fb(rid, mon, f"u{i % 4 + 1}", "up") if i < 15 else None)
            add(i % 7, req(rid, mon + dt.timedelta(days=i % 7), f"u{i % 4 + 1}", "canopen", "secA"), f)
        # B: section mit/secB, n=20, user u1, 6 down wrong_fact
        for i in range(20):
            rid = next(g)
            add(1, req(rid, mon + dt.timedelta(days=1), "u1", "mit", "secB"), fb(rid, mon, "u1", "down", "wrong_fact") if i < 6 else None)
        # C: products+identifiers (pji57, 0x6041): 8 requests, users u1-u3, down not_in_docs
        for i in range(8):
            rid = next(g)
            add(2, req(rid, mon + dt.timedelta(days=2), f"u{i % 3 + 1}", "pji57", "secC", "pji57", products=["pji57"],
                       idents=["0x6041"]), fb(rid, mon, f"u{i % 3 + 1}", "down", "not_in_docs"))
        # D: section pji78/secD, n=12, users u5,u6, 2 down unclear, 4 up
        for i in range(12):
            rid = next(g)
            f = fb(rid, mon, f"u{5 + i % 2}", "down", "unclear") if i < 2 else (fb(rid, mon, f"u{5 + i % 2}", "up") if i < 6 else None)
            add(3, req(rid, mon + dt.timedelta(days=3), f"u{5 + i % 2}", "pji78", "secD", "pji78"), f)
        # E: products+identifiers ((), 3046h): 5 requests, users u7-u11, down + correction text, category other
        for i in range(5):
            rid = next(g)
            add(4, req(rid, mon + dt.timedelta(days=4), f"u{7 + i}", "canopen", "secE", idents=["3046h"]),
                fb(rid, mon, f"u{7 + i}", "down", "other", "synthetic correction"))
        # filler: 215 requests, 5 sections x 43, user u1, no feedback
        for j, sec in enumerate("FGHIJ"):
            for i in range(43):
                add(5, req(next(g), mon + dt.timedelta(days=5), "u1", "canopen", f"sec{sec}"))
        n = sum(1 for v in days.values() for r in v if r["kind"] == "request")
        self.assertEqual(n, 300)
        # feedback must be in the same or a later file than its request: move each feedback to its request's day
        write_days(self.cfg, days)

    def test_33g_rd_view_byte_identical_and_hand_computed(self):
        self._build_300()
        b1 = docgap.rd_view(self.cfg, "L3", "2026-10-25", SECTIONS)
        b2 = docgap.rd_view(self.cfg, "L3", "2026-10-25", SECTIONS)
        self.assertEqual(b1, b2)
        self.assertEqual((self.cfg.rd / "rd-L3-2026-W43.json").read_bytes(), b1)
        self.assertEqual((self.cfg.rd / "rd-L3-2026-W43.json").stat().st_mode & 0o777, 0o600)
        d = json.loads(b1)
        self.assertEqual(d["note"], "群組只是建議，未經人工核對")
        cl = d["windows"]["week"]["clusters"]
        self.assertEqual(sum(c["n"] for c in cl), 300)
        top = cl[:5]
        # hand-computed expectation: (key tail, n, users, up, down, n_correction, score, categories)
        exp = [(["section", "canopen", "secA"], 40, 4, 5, 10, 0, 10, {"unclear": 10}),
               (["products+identifiers", [], ["3046h"]], 5, 5, 0, 5, 5, 10, {"other": 5}),
               (["products+identifiers", ["pji57"], ["0x6041"]], 8, 3, 0, 8, 0, 8, {"not_in_docs": 8}),
               (["section", "mit", "secB"], 20, 1, 0, 6, 0, 6, {"wrong_fact": 6}),
               (["section", "pji78", "secD"], 12, 2, 4, 2, 0, 2, {"unclear": 2})]
        for rank, (c, e) in enumerate(zip(top, exp), 1):
            key, n, users, up, down, corr, score, cats = e
            self.assertEqual(c["key"][1:], key)
            self.assertEqual((c["rank"], c["n"], c["distinct_users"], c["up"], c["down"], c["n_correction"], c["score"]),
                             (rank, n, users, up, down, corr, score))
            self.assertEqual(c["corrections_by_category"], cats)
            self.assertEqual(c["down_rate"], round(down / n, 4))
            self.assertEqual(c["down_rate_wilson95"], wilson_indep(down, n))
            self.assertEqual(c["abstain_rate"], "n/a（搜尋模式）")
            self.assertEqual(c["clarify_rate"], "n/a（搜尋模式）")
        self.assertEqual(top[0]["title"], "Manual A")
        self.assertEqual(top[0]["section_path"], ["Chapter A"])
        self.assertTrue(all(c["score"] == 0 for c in cl[5:]))
        rep = d["多人重複詢問"]
        self.assertEqual(sorted(json.dumps(r["key"][1:]) for r in rep),
                         sorted(json.dumps(k) for k in (["section", "canopen", "secA"], ["products+identifiers", [], ["3046h"]],
                                                        ["products+identifiers", ["pji57"], ["0x6041"]])))
        self.assertNotIn(b"synthetic question", b1)  # no question text in the RD view clusters
        self.assertNotIn(b"synthetic correction", b1)

    def test_32d_l4_record_not_in_l3_rd_view_or_curator_view(self):
        from deploy import curate
        day = dt.date(2026, 10, 20)
        rs = [req("r-l3", day, "u1", "canopen", "secA"),
              req("r-l4", day, "boss", "l4doc", "secL4", "l4prod", level="L4", products=["l4prod"],
                  question="CANARY-L4-QUESTION about l4prod")]
        write_days(self.cfg, {day: rs})
        b3 = docgap.rd_view(self.cfg, "L3", "2026-10-25", SECTIONS)
        b4 = docgap.rd_view(self.cfg, "L4", "2026-10-25", SECTIONS)
        for s in (b"secL4", b"l4doc", b"l4prod", b"CANARY"):
            self.assertNotIn(s, b3)
        self.assertIn(b"secL4", b4)
        v3 = curate.curator_view(self.cfg, "L3")
        self.assertEqual([x["request_id"] for x in v3], ["r-l3"])
        self.assertNotIn("CANARY", json.dumps(v3, ensure_ascii=False))
        self.assertEqual(sorted(x["request_id"] for x in curate.curator_view(self.cfg, "L4")), ["r-l3", "r-l4"])
        with self.assertRaises(SystemExit):
            curate.add(self.cfg, "r-l4", "L3")


# --- 33(g2) AI export -------------------------------------------------------------------------------------------------
OCT = dt.date(2026, 10, 5)
TODAY = dt.date(2026, 11, 3)


class TestAIExport(unittest.TestCase):
    def setUp(self):
        self.dirs = []

    def tearDown(self):
        for d in self.dirs:
            shutil.rmtree(d, ignore_errors=True)

    def export(self, days: dict, month: str = "2026-10") -> bytes:
        cfg, tmp = new_cfg()
        self.dirs.append(tmp)
        write_days(cfg, days)
        self.cfg = cfg
        return docgap.render_export(cfg, month)

    @staticmethod
    def section(days, day, sec, n, down=0, corr=0, errata=0, doc="canopen", prod=None, prefix=None, users=("u1",)):
        prefix = prefix or f"{sec}-{day.isoformat()}-"
        for i in range(n):
            rid = f"{prefix}{i}"
            f = None
            if i < corr:
                f = fb(rid, day, users[i % len(users)], "down", "other", "a correction")
            elif i < corr + errata:
                f = fb(rid, day, users[i % len(users)], "down", "wrong_fact")
            elif i < corr + errata + down:
                f = fb(rid, day, users[i % len(users)], "down", "unclear")
            days.setdefault(day, []).extend([req(rid, day, users[i % len(users)], doc, sec, prod)] + ([f] if f else []))
        return days

    def base(self) -> dict:
        d = {}
        self.section(d, OCT, "secA", 12, down=6)
        self.section(d, OCT, "secB", 7, down=4, doc="pji57", prod="pji57")
        self.section(d, OCT + dt.timedelta(days=1), "secC", 4)
        self.section(d, OCT + dt.timedelta(days=2), "secD", 9, errata=5)
        return d

    @staticmethod
    def rows(b: bytes) -> list[str]:
        return b.decode().splitlines()

    def test_33g2_canaries_absent(self):
        d = self.base()
        day = OCT + dt.timedelta(days=3)
        canary = [req(f"can{i}", day, "canary_user", "canopen", "secA", products=["pjiCANARY"], idents=["0xbeef"],
                      question="CANARY-QX-7731 0xbeef pjiCANARY", display="CanaryUser王") for i in range(6)]
        canary += [fb(f"can{i}", day, "canary_user", "down", "other", "CANARY-CORR-5512") for i in range(6)]
        canary += [req("can-lone", day, "canary_user", "canarydoc", "canary-sec", "canaryprod", question="CANARY-LONE")]
        d.setdefault(day, []).extend(canary)
        b = self.export(d)
        for s in ("CANARY", "0xbeef", "pjiCANARY", "CanaryUser", "canary_user", "canary-sec", "canarydoc", "canaryprod",
                  "Name u1", "u1", "synthetic question", "a correction", "Manual", "Chapter"):
            self.assertNotIn(s.encode(), b, s)

    def test_33g2_allowlisted_columns_schema(self):
        b = self.export(self.base())
        rows = self.rows(b)
        self.assertEqual(rows[0], "period,mode,doc_id,section_key,evidence_product_id,requests,down,corrections,abstain,"
                                  "clarify,errata_candidates")
        allowed_cell = {"", "5–9", "10–19", "20–49", "50+"}
        for r in rows[1:]:
            c = r.split(",")
            self.assertEqual(len(c), 11)
            self.assertEqual(c[0], "2026-10")
            self.assertIn(c[1], ("search", "answer"))
            self.assertTrue(set(c[5:]) <= allowed_cell, r)
            self.assertEqual(c[8:10], ["", ""])  # abstain / clarify: answer mode only

    def test_33g2_zero_to_one_lone_request_no_row(self):
        b0 = self.export(self.base())
        d = self.base()
        self.section(d, OCT + dt.timedelta(days=4), "secLone", 1, down=1, corr=1)
        b1 = self.export(d)
        self.assertEqual(b0, b1)

    def test_33g2_row_4_to_5_creates_row_only(self):
        b0 = self.export(self.base())
        d = self.base()
        self.section(d, OCT + dt.timedelta(days=5), "secC", 1, prefix="secC-extra-")
        b1 = self.export(d)
        r0, r1 = self.rows(b0), self.rows(b1)
        self.assertEqual(len(r1), len(r0) + 1)
        added = sorted(set(r1) - set(r0))
        self.assertEqual(added, ["2026-10,search,canopen,secC,,5–9,,,,,"])
        self.assertEqual([x for x in r1 if x not in added], r0)

    def test_33g2_cell_4_to_5_changes_only_that_cell(self):
        b0 = self.export(self.base())
        d = self.base()
        day = OCT + dt.timedelta(days=6)  # one more 👎 on an existing secB request without feedback (secB-…-6)
        d.setdefault(day, []).append(fb(f"secB-{OCT.isoformat()}-6", day, "u1", "down", "unclear"))
        b1 = self.export(d)
        diff = [(a, b) for a, b in zip(self.rows(b0), self.rows(b1)) if a != b]
        self.assertEqual(len(self.rows(b0)), len(self.rows(b1)))
        self.assertEqual(diff, [("2026-10,search,pji57,secB,pji57,5–9,,,,,", "2026-10,search,pji57,secB,pji57,5–9,5–9,,,,")])

    def test_33g2_bucket_edge_9_to_10(self):
        b0 = self.export(self.base())
        d = self.base()
        self.section(d, OCT + dt.timedelta(days=7), "secD", 1, prefix="secD-extra-")
        b1 = self.export(d)
        diff = [(a, b) for a, b in zip(self.rows(b0), self.rows(b1)) if a != b]
        self.assertEqual(diff, [("2026-10,search,canopen,secD,,5–9,5–9,,,,5–9", "2026-10,search,canopen,secD,,10–19,5–9,,,,5–9")])

    def test_33g2_cells_below_5_blank_zero_equals_three_no_totals(self):
        d0, d3 = {}, {}
        self.section(d0, OCT, "secA", 8, down=0)
        self.section(d3, OCT, "secA", 8, down=3)
        b0, b3 = self.export(d0), self.export(d3)
        self.assertEqual(b0, b3)
        self.assertEqual(self.rows(b0)[1], "2026-10,search,canopen,secA,,5–9,,,,,")
        b = self.export(self.base())
        rows = self.rows(b)
        self.assertEqual(len(rows) - 1, 3)  # secA, secB, secD (secC has 4: omitted); no total row
        for r in rows[1:]:
            self.assertTrue(r.split(",")[3].startswith("sec"))
        self.assertNotIn(b"total", b.lower())

    def test_33g2_three_monthly_releases_with_and_without_lone_canary(self):
        def months(with_canary: bool) -> dict:
            d = {}
            for m in (8, 9, 10):
                day = dt.date(2026, m, 10)
                self.section(d, day, "secA", 11, down=5, prefix=f"m{m}-A-")
                self.section(d, day, "secB", 6, prefix=f"m{m}-B-", doc="pji57", prod="pji57")
                if with_canary and m == 9:
                    d[day].append(req("lone-canary", day, "canary_user", "canopen", "secA", question="CANARY-LONE"))
            return d
        outs = {}
        for wc in (False, True):
            cfg, tmp = new_cfg()
            self.dirs.append(tmp)
            write_days(cfg, months(wc))
            outs[wc] = [docgap.render_export(cfg, f"2026-{m:02d}") for m in (8, 9, 10)]
        self.assertEqual(outs[False], outs[True])
        self.assertTrue(all(len(self.rows(b)) == 3 for b in outs[False]))

    def test_33g2_rerun_identical_and_reissue_refused(self):
        b = self.export(self.base())
        p = docgap.ai_export(self.cfg, "2026-10", today=TODAY)
        self.assertEqual(p.read_bytes(), b)
        self.assertEqual(p.stat().st_mode & 0o777, 0o644)
        self.assertEqual(docgap.render_export(self.cfg, "2026-10"), b)
        anchor.run(self.cfg.handoff, self.cfg.anchor / "anchors.jsonl")
        a = [x for x in logstore.read_anchors(self.cfg.anchor / "anchors.jsonl") if x.get("kind") == "export"]
        self.assertEqual(len(a), 1)
        self.assertEqual(a[0]["month"], "2026-10")
        with self.assertRaises(docgap.ExportRefused):
            docgap.ai_export(self.cfg, "2026-10", today=TODAY)
        with self.assertRaises(docgap.ExportRefused):  # month not ended
            docgap.ai_export(self.cfg, "2026-11", today=TODAY)

    def test_21b_late_records_go_to_next_month(self):
        b = self.export(self.base())
        docgap.ai_export(self.cfg, "2026-10", today=TODAY)
        anchor.run(self.cfg.handoff, self.cfg.anchor / "anchors.jsonl")
        nov = dt.date(2026, 11, 2)
        late = [req(f"late{i}", OCT, "u1", "canopen", "secLate") for i in range(5)]  # ts in October, file of November
        write_days(self.cfg, {nov: late})
        self.assertEqual(docgap.render_export(self.cfg, "2026-10"), b)  # the anchored month is unchanged
        self.assertIn("2026-11,search,canopen,secLate,,5–9,,,,,", self.rows(docgap.render_export(self.cfg, "2026-11")))

    def test_33g2_only_anchored_closed_files(self):
        cfg, tmp = new_cfg()
        self.dirs.append(tmp)
        write_days(cfg, self.base(), do_anchor=False)
        self.assertEqual(len(self.rows(docgap.render_export(cfg, "2026-10"))), 1)  # header only: nothing anchored
        anchor.run(cfg.handoff, cfg.anchor / "anchors.jsonl")
        self.assertEqual(len(self.rows(docgap.render_export(cfg, "2026-10"))), 4)


class TestErrata(unittest.TestCase):
    def test_23_errata_candidate_no_correction_text(self):
        cfg, tmp = new_cfg()
        try:
            cfg.state.mkdir(parents=True)
            r = req("e1", OCT)
            self.assertIsNone(docgap.add_errata_candidate(cfg, fb("e1", OCT, category="unclear"), r))
            c = docgap.add_errata_candidate(cfg, fb("e1", OCT, category="wrong_fact", correction="SECRET-TEXT"), r)
            self.assertEqual(c["cited_ids"], ["canopen-secA-c1"])
            p = cfg.state / "errata_candidates.jsonl"
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertNotIn(b"SECRET-TEXT", p.read_bytes())
            self.assertEqual(json.loads(p.read_text())["status"], "candidate")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
