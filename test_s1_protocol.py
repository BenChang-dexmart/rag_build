"""Protocol questions with no model named (host run 2026-12-21: JG code, 09-22, exception response asked back although every
manual prints the value). The passages are the served chunks; the model's sentences are written here (no model runs)."""
from __future__ import annotations

import json
import os
import re
import unittest

os.environ.setdefault("DEXRAG_MVP", "3")

import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402

CHUNKS = {c["chunk_id"]: c for c in retrieve.load_chunks()}
SERIES = {  # doc -> series
          "bvp-com-zh": "BVP", "dev-com-zh": "DEV", "ev-com-en": "EV", "lc1-com": "LC1", "canopen-zh": ""}


def find(doc: str, line: str, section: str = "") -> tuple[dict, str]:
    """The chunk of the manual, and its line, that starts with / holds `line` under a heading matching `section`."""
    for c in CHUNKS.values():
        if c["doc_id"] == doc and re.search(section, " / ".join(c.get("section_path") or []), re.I):
            for x in c["text"].split("\n"):
                if x.startswith(line) if line.startswith("|") else line in x:
                    return c, x
    raise LookupError((doc, line, section))


def ask(question: str, *claims: tuple[str, dict, str], extra: tuple = ()) -> tuple[dict, str]:
    """(reply, gate) of s1_reply for claims (sentence, chunk, quote), each through the real check; `extra`: more passages."""
    passages = [c for _, c, _ in claims] + list(extra)
    raw = json.dumps({"status": "answer", "answer_type": "detailed", "claims": [
        {"text": t, "passage": i, "quote": q} for i, (t, _, q) in enumerate(claims, 1)]}, ensure_ascii=False)
    ans = mvp4.answer({"id": "t", "question": question}, {"text": raw}, passages, route="s1")
    assert not ans.get("dropped"), ans["dropped"]
    got, gate, _ = infer_scope.s1_reply(question, raw, ans, passages, [scope.passage_scope(p) for p in passages])
    return got, gate


PLAIN, LITE = r"4\.? .*Multi-drive (?!lite)", r"multi-drive lite"


def command(cmd: str, doc: str, lite: bool, sentence: str = "在 {s} 系列中，{v} 的 {c} 指令碼為 {n}。") -> tuple[str, dict, str]:
    c, line = find(doc, f"| {cmd} |", LITE if lite else PLAIN)
    cells = [x.strip() for x in line.strip("|").split("|")]
    return sentence.format(s=SERIES[doc], v="Multi-drive Lite" if lite else "Multi-drive", c=cmd, n=cells[1]), c, "| " + " | ".join(cells[:3]) + " |"


class Commands(unittest.TestCase):
    def test_one_series_with_the_plain_and_the_lite_code_is_no_conflict(self):
        for cmd in ("JG", "FREE", "SVON", "ISTOP"):
            with self.subTest(cmd=cmd):
                got, gate = ask(f"Multi-Drive 的 {cmd} 指令碼是多少", *(command(cmd, d, x) for d, x in (
                    ("bvp-com-zh", False), ("dev-com-zh", False), ("dev-com-zh", True))), command("ALM-RST", "lc1-com", True))
                self.assertEqual((got["status"], gate), ("answer", "s1_differ"), got["reply"])
                texts = [c["text"] for c in got["claims"]]
                self.assertEqual([t[2:5] for t in texts], ["BVP", "DEV", "DEV", "LC1"])  # one line per sentence
                self.assertEqual(["Lite" in t for t in texts], [False, False, True, True])

    def test_a_sentence_that_leaves_the_protocol_out_gets_the_chapters_name(self):
        said = "在 {s} 系列中，{c} 指令碼為 {n}。"
        got, _ = ask("Multi-Drive 的 JG 指令碼是多少", *(command("JG", d, x, said) for d, x in (
            ("bvp-com-zh", False), ("bvp-com-zh", True), ("dev-com-zh", False))))
        self.assertEqual([c["text"].split("：")[0] for c in got["claims"]], ["BVP（Multi-drive）", "BVP（Multi-drive Lite）", "DEV（Multi-drive）"])

    def test_two_values_for_one_protocol_in_one_series_still_ask_back(self):
        a = command("JG", "bvp-com-zh", False)
        b = ("在 BVP 系列中，Multi-drive 的 JG 指令碼為 110 (6Eh)。", a[1], find("bvp-com-zh", "| JG |", PLAIN)[1])
        got, _ = ask("Multi-Drive 的 JG 指令碼是多少", a, b, command("JG", "dev-com-zh", False))
        self.assertEqual((got["status"], got["claims"]), ("clarify", []))
        echo = [(f"在 BVP 系列中，JG 的 {w} 指令碼為 {n}。", a[1], q) for w, n, q in (("Echo", "10 (0Ah)", a[2]), ("NoEcho", "110 (6Eh)", b[2]))]
        self.assertEqual(ask("Multi-Drive 的 JG 指令碼是多少", *echo, command("JG", "dev-com-zh", False))[0]["status"], "answer")

    def test_a_sentence_about_the_other_protocol_than_its_chapter_is_left_out(self):
        for lite, name in ((False, "Multi-drive Lite"), (True, "Multi-drive")):  # both ways round
            with self.subTest(says=name):
                wrong = command("JG", "bvp-com-zh", lite, "在 {s} 系列中，" + name + " 的 {c} 指令碼為 {n}。")
                got, _ = ask("Multi-Drive 的 JG 指令碼是多少", wrong, command("JG", "dev-com-zh", True), command("FREE", "lc1-com", True))
                self.assertEqual([c["text"][2:5] for c in got["claims"]], ["DEV", "LC1"])

    def test_the_wrong_protocol_is_left_out_when_every_value_is_the_same_too(self):
        q, ev = "Multi-Drive 的 JG 指令碼是多少", find("ev-um", "|JG|10 ")[0]
        right = [command("JG", "dev-com-zh", False)[:2] + ("| JG | 10 (0Ah) |",),
                 ("在 EV 系列中，Multi-drive 的 JG 指令碼為 10 (0Ah)。", ev, "|JG|10 (0Ah)|")]
        for name in ("Multi-Drive Lite", "MD Lite", "MD-Lite", "Lite", "Multi-Drive（Lite）", "Multi-Drive 與 Multi-Drive Lite", "Multi-Drive 與 Lite"):
            with self.subTest(says=name):
                wrong = command("JG", "bvp-com-zh", False, "在 {s} 系列中，" + name + " 的 {c} 指令碼為 {n}。")[:2] + ("| JG | 10 (0Ah) |",)
                got, gate = ask(q, wrong, *right)
                self.assertEqual((got["status"], gate, len(got["claims"])), ("answer", "s1_same", 2), got["reply"])
                self.assertNotRegex(got["reply"], "Lite|BVP 系列中")
                self.assertEqual(len(got["dropped"]), 1)
                self.assertEqual(ask(q, wrong, right[0])[0]["status"], "clarify")  # one series left
                self.assertEqual(ask(q, wrong)[0]["status"], "clarify")  # nothing left

    def test_the_short_names_of_lite_are_right_in_its_own_chapter(self):
        for name in ("MD Lite", "Lite", "Multi-Drive 的 Lite 版"):
            with self.subTest(says=name):
                said = "在 {s} 系列中，" + name + " 的 {c} 指令碼為 {n}。"
                got, gate = ask("Lite 的 JG 指令碼是多少", *(command("JG", d, True, said) for d in ("bvp-com-zh", "lc1-com")))
                self.assertEqual((got["status"], gate, len(got["claims"])), ("answer", "s1_same", 2), got["reply"])

    def test_english(self):
        said = "For the {s} series, the code of {c} is {n}."
        got, _ = ask("What is the Multi-Drive command code of JG?", command("JG", "bvp-com-zh", False, said), command("JG", "dev-com-zh", True, said))
        self.assertEqual([c["text"] for c in got["claims"]], ["BVP (Multi-drive): For the BVP series, the code of JG is 10 (0Ah).",
                                                              "DEV (Multi-drive Lite): For the DEV series, the code of JG is 01h."])


class SharedManual(unittest.TestCase):
    Q = "09-22 預設值多少 CAN baud rate"

    def bvp(self):
        c, line = find("bvp-com-zh", "| 09-22 |")
        return "BVP 系列的參數 09-22 CAN Baud-Rate 預設值為 4（1000K）。", c, line

    def test_the_shared_manual_has_a_line_of_its_own_and_reserved_is_not_listed(self):
        c, line = find("canopen-zh", "09-22: CAN Baud-Rate")
        got, _ = ask(self.Q, self.bvp(), ("參數 09-22 CAN Baud-Rate 的預設值為 4（1000K）。", c, line.strip()),
                     ("DEV 系列的參數 09-22 為保留。", find("dev-com-zh", "| 09-22")[0], "4515h ~<br>4518h | 保留 | - | - | - |"))
        self.assertEqual(got["status"], "answer")
        self.assertEqual([x["text"].split(" ")[0] for x in got["claims"]], ["BVP", "共用協定手冊（CANopen）：參數"])
        self.assertIn("\nDEV 的手冊標為保留。", got["reply"])

    def test_reserved_is_said_only_where_the_manual_prints_it(self):
        lc1 = find("lc1-com", "| 09-22")[0]  # no sentence about LC1: its row is read by the program
        got, _ = ask(self.Q, self.bvp(), extra=(lc1, find("dev-com-zh", "| 09-22")[0], find("ev-com-en", "| JG |")[0]))
        self.assertEqual((got["status"], len(got["claims"])), ("answer", 1))
        self.assertRegex(got["reply"], r"\n(?:LC1、DEV|DEV、LC1) 的手冊標為保留。")
        self.assertNotIn("EV、", got["reply"].replace("DEV、", ""))

    def test_one_series_alone_still_asks_back(self):
        self.assertEqual(ask(self.Q, self.bvp())[0]["status"], "clarify")

    def test_a_series_printing_the_number_without_a_sentence_is_named(self):
        rows = {d: find(d, "| 09-05") for d in ("bvp-com-zh", "dev-com-zh", "lc1-com")}
        said = [(f"{SERIES[d]} 系列的參數 09-05 設定 NET 輸入功能。", *rows[d]) for d in ("bvp-com-zh", "dev-com-zh")]
        got, gate = ask("參數 09-05 是什麼", *said, extra=(rows["lc1-com"][0],))
        self.assertEqual((got["status"], gate), ("answer", "s1_uncomparable"))
        self.assertRegex(got["reply"], "LC1.*本次未能確認")


    def test_the_word_in_an_editors_note_or_a_description_is_no_reserved_mark(self):
        m1, dev, lc1 = frozenset({"m1"}), frozenset({"dev"}), frozenset({"lc1"})
        marks = infer_scope._row_marks()
        self.assertFalse(marks[m1, "02-02"])  # '[手冊不一致：…各處照原文保留]' is ours; the row has a value
        self.assertTrue(marks[dev, "09-22"] and marks[lc1, "09-22"] and marks[dev, "02-04"])  # 保留; '(保留參數)'


class Exceptions(unittest.TestCase):
    def test_both_protocols_in_one_series(self):
        claims = [(f"{SERIES[d]} 系列 {v} 的例外應答功能碼為 {fc}。", *find(d, f"| {fc} |", s)) for d, v, fc, s in (
            ("bvp-com-zh", "Multi-drive", "67h", PLAIN), ("bvp-com-zh", "Multi-drive Lite", "43h", LITE), ("dev-com-zh", "Multi-drive", "67h", PLAIN))]
        got, _ = ask("Multi-Drive 例外回應的功能碼", *claims)
        self.assertEqual((got["status"], len(got["claims"])), ("answer", 3), got["reply"])


class HostOutputs(unittest.TestCase):
    """The model's own outputs on the host (version 3, 2026-12-21), replayed: they were asked back or not found."""
    RUNS = {next(k for k in ("JG", "09-22", "條件不符", "09-26") if k in x["question"]): x
            for x in json.loads((mvp4.ROOT / "eval/sys1/proto_host.json").read_text("utf-8"))}

    def replay(self, key: str, now: str = "") -> dict:
        """`now`: the gate when it is not the host's any more."""
        x = self.RUNS[key]
        passages = [mvp4.passage(c, CHUNKS) for c in x["chunk_ids"]]
        ans = mvp4.answer({"id": "t", "question": x["question"]}, {"text": x["llm_raw"]}, passages, route="s1")
        got, gate, _ = infer_scope.s1_reply(x["question"], x["llm_raw"], ans, passages, [scope.passage_scope(p) for p in passages])
        self.assertEqual(gate, now or x["gate"])
        return got

    def test_jg(self):
        texts = [c["text"] for c in self.replay("JG")["claims"]]
        self.assertEqual(len(texts), 6)
        for t in texts:  # each line: the plain code with Multi-drive, the Lite code with Lite
            self.assertEqual("Lite" in t.replace("lite", "Lite"), "01h" in t, t)
        self.assertTrue(texts[-1].startswith("共用協定手冊（CANopen）（Multi-drive Lite）："), texts[-1])

    def test_09_22(self):
        got = self.replay("09-22")
        self.assertEqual(len(got["claims"]), 2)
        self.assertTrue(got["claims"][1]["text"].startswith("共用協定手冊（CANopen）："))
        self.assertRegex(got["reply"], r"\nDEV、LC1 的手冊標為保留。$")
        self.assertNotRegex(" ".join(c["text"] for c in got["claims"]), "DEV|LC1|保留")

    def test_the_exception_response(self):
        got = self.replay("條件不符", "s1_same")  # EV and the shared manual both print 43h
        self.assertEqual(len(got["claims"]), 2)
        self.assertNotIn("67h", got["reply"])  # the model said Lite of the Multi-drive chapter's note
        self.assertIn("EV（p.36）", got["reply"])

    def test_09_26_stays_not_found(self):
        self.assertEqual(self.replay("09-26")["status"], "abstain")


if __name__ == "__main__":
    unittest.main()
