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
                got, _ = ask(f"Multi-Drive 的 {cmd} 指令碼是多少", *(command(cmd, d, x) for d in ("bvp-com-zh", "dev-com-zh") for x in (False, True)))
                self.assertEqual(got["status"], "answer", got["reply"])
                texts = [c["text"] for c in got["claims"]]
                self.assertEqual(len(texts), 2, texts)  # one line per protocol, not per series
                for t in texts:
                    self.assertTrue(t.startswith("BVP、DEV 系列："), t)
                self.assertEqual(sum("Lite" in t for t in texts), 1)
                for c in got["claims"]:  # every series' page is given
                    self.assertIn(f"第 {c['cite'][1]}", got["reply"])
                self.assertEqual(got["reply"].count("DEV 驅動器通訊說明書"), 2)

    def test_the_same_code_in_the_lite_chapter_only(self):
        for cmd in ("ALM-RST", "BRAKE"):
            with self.subTest(cmd=cmd):
                got, _ = ask(f"Multi-Drive Lite 的 {cmd} 指令碼", *(command(cmd, d, True) for d in ("bvp-com-zh", "dev-com-zh", "lc1-com")))
                # BVP keeps its own line: its notice (a newer English edition) is about that manual only
                self.assertEqual(got["status"], "answer")
                self.assertTrue(all("BVP" in c["text"][:7] or c["text"].startswith("DEV、LC1 系列：") for c in got["claims"]), got["reply"])
                self.assertLess(len(got["claims"]), 3)

    def test_a_sentence_that_leaves_lite_out_gets_the_chapters_name(self):
        said = "在 {s} 系列中，{c} 指令碼為 {n}。"
        got, _ = ask("Multi-Drive 的 JG 指令碼是多少", *(command("JG", d, x, said) for d in ("bvp-com-zh", "dev-com-zh") for x in (False, True)))
        self.assertEqual(got["status"], "answer")
        self.assertEqual([("Lite" in c["text"], "01h" in c["text"]) for c in got["claims"]], [(False, False), (True, True)])

    def test_two_values_for_one_protocol_in_one_series_still_ask_back(self):
        a = command("JG", "bvp-com-zh", False)
        b = ("在 BVP 系列中，Multi-drive 的 JG 指令碼為 110 (6Eh)。", a[1], find("bvp-com-zh", "| JG |", PLAIN)[1])
        got, _ = ask("Multi-Drive 的 JG 指令碼是多少", a, b, command("JG", "dev-com-zh", False))
        self.assertEqual((got["status"], got["claims"]), ("clarify", []))
        echo = [(f"在 BVP 系列中，JG 的 {w} 指令碼為 {n}。", a[1], a[2]) for w, n in (("Echo", "10 (0Ah)"), ("NoEcho", "110 (6Eh)"))]
        self.assertEqual(ask("Multi-Drive 的 JG 指令碼是多少", *echo, command("JG", "dev-com-zh", False))[0]["status"], "answer")

    def test_a_series_that_differs_keeps_its_own_line(self):
        a, b = command("JG", "bvp-com-zh", False), command("JG", "dev-com-zh", False)
        c = command("FREE", "lc1-com", True)  # another value, another protocol
        got, _ = ask("Multi-Drive 的指令碼是多少", a, b, c)
        self.assertEqual([x["text"][:6] for x in got["claims"]], ["BVP、DE", "在 LC1 "])

    def test_english(self):
        said = "For the {s} series, the {v} code of {c} is {n}."
        got, _ = ask("What is the Multi-Drive command code of JG?", *(command("JG", d, False, said) for d in ("bvp-com-zh", "dev-com-zh")))
        self.assertEqual(got["claims"][0]["text"], "BVP, DEV series: The Multi-drive code of JG is 10 (0Ah).")
        self.assertIn("Pages by series", got["reply"])


class SharedManual(unittest.TestCase):
    Q = "09-22 預設值多少 CAN baud rate"

    def bvp(self):
        c, line = find("bvp-com-zh", "| 09-22 |")
        return "BVP 系列的參數 09-22 CAN Baud-Rate 預設值為 4（1000K）。", c, line

    def shared(self, text="參數 09-22 CAN Baud-Rate 的預設值為 4（1000K）。"):
        c, line = find("canopen-zh", "09-22: CAN Baud-Rate")
        return text, c, line.strip()

    def test_the_shared_manual_with_the_same_value_joins_the_line(self):
        reserved = find("dev-com-zh", "| 09-22")[0]  # DEV prints the number as reserved: neither listed nor in the way
        got, _ = ask(self.Q, self.bvp(), self.shared(), extra=(reserved,))
        self.assertEqual((got["status"], len(got["claims"])), ("answer", 1), got["reply"])
        self.assertIn("CANopen", got["reply"])
        self.assertIn(f"第 {self.shared()[1]['pages'][0]}", got["reply"])
        self.assertNotIn("DEV", got["reply"])

    def test_the_shared_manual_with_another_value_is_no_second_series(self):
        c, line = find("canopen-zh", "09-19: RS485/CAN ID")
        got, _ = ask(self.Q, self.bvp(), ("參數 09-19 是 RS485/CAN ID。", c, line.strip()))
        self.assertEqual(got["status"], "clarify")

    def test_one_series_alone_still_asks_back(self):
        self.assertEqual(ask(self.Q, self.bvp())[0]["status"], "clarify")

    def test_a_series_printing_the_number_without_a_sentence_is_named(self):
        rows = {d: find(d, "| 09-05") for d in ("bvp-com-zh", "dev-com-zh", "lc1-com")}
        said = [(f"{SERIES[d]} 系列的參數 09-05 設定 NET 輸入功能。", *rows[d]) for d in ("bvp-com-zh", "dev-com-zh")]
        got, gate = ask("參數 09-05 是什麼", *said, extra=(rows["lc1-com"][0],))
        self.assertEqual((got["status"], gate), ("answer", "s1_uncomparable"))
        self.assertRegex(got["reply"], "LC1.*本次未能確認")


class Exceptions(unittest.TestCase):
    def test_the_exception_response_code(self):
        for q, fc, normal, sect in (("Multi-Drive Lite 條件不符的時候驅動器回什麼", "43h", "41h", LITE), ("Multi-Drive 指令沒辦法執行會回哪個功能碼", "67h", "65h", PLAIN)):
            with self.subTest(fc=fc):
                claims = []
                for d in ("bvp-com-zh", "dev-com-zh"):
                    c, line = find(d, f"| {fc} |", sect)
                    claims.append((f"{SERIES[d]} 系列驅動器收到 {normal} 後若無法正常執行，會以 {fc} 應答。", c, line))
                got, _ = ask(q, *claims)
                self.assertEqual((got["status"], len(got["claims"])), ("answer", 1), got["reply"])
                self.assertTrue(got["claims"][0]["text"].startswith("BVP、DEV 系列"))
                self.assertEqual("Lite" in got["claims"][0]["text"], fc == "43h")

    def test_both_protocols_in_one_series(self):
        claims = [(f"{SERIES[d]} 系列 {v} 的例外應答功能碼為 {fc}。", *find(d, f"| {fc} |", s)) for d in ("bvp-com-zh", "dev-com-zh")
                  for v, fc, s in (("Multi-drive", "67h", PLAIN), ("Multi-drive Lite", "43h", LITE))]
        got, _ = ask("Multi-Drive 例外回應的功能碼", *claims)
        self.assertEqual((got["status"], len(got["claims"])), ("answer", 2), got["reply"])


if __name__ == "__main__":
    unittest.main()
