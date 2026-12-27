"""DEXRAG_LANG on the page (docs/briefs/2026-12-27/swarm15-spec.md, package P): what the page, its forms and the service's next steps
say around a reply has a Chinese and an English form, and the English next steps name the buttons as the page prints them. The page
in a browser: test_page.py. Synthetic questions."""
from __future__ import annotations

import re
import unittest
from unittest import mock

import desk
from deploy import tickets
from deploy.config import ENGINE_ENV_ABSENT, REPO, T48, lang_on, t48_conf
from deploy.tests.test_human_mail import ON, Base, asked

HAN = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")
PAIR = re.compile(r'(\w+)(?::| =) \{ zh: ("(?:[^"\\]|\\.)*"),\s*en: ("(?:[^"\\]|\\.)*") \}')
LANG = {"DEXRAG_LANG": "1"}


def page(by_mail: bool) -> str:
    html = (REPO / "demo" / "static" / "index.html").read_text("utf-8")
    return tickets.mail_page(html) if by_mail else html


def english(html: str) -> list[tuple[str, str]]:
    return [(k, en[1:-1].replace('\\"', '"')) for k, _, en in PAIR.findall(html)]


class TestTexts(unittest.TestCase):
    def test_the_switch_is_off_until_it_is_set(self):
        self.assertIn("DEXRAG_LANG", ENGINE_ENV_ABSENT)
        self.assertIsNone(T48["env"]["DEXRAG_LANG"])
        self.assertFalse(lang_on(t48_conf({})))
        self.assertTrue(lang_on(t48_conf({"t48": {"env": LANG | {"DEXRAG_DESK": "1"}}})))

    def test_every_text_has_both_languages_and_is_there_once(self):
        for by_mail in (False, True):
            html = page(by_mail)
            script = html[html.index("<script>"):]
            pairs = PAIR.findall(script)
            self.assertGreater(len(pairs), 90)
            self.assertEqual(script.count("zh: \""), len(pairs))  # none that the pattern misses
            for key, zh, en in pairs:
                self.assertIsNone(HAN.search(en), key)
                self.assertEqual(set(re.findall(r"\{\w+\}|\$\d", zh)), set(re.findall(r"\{\w+\}|\$\d", en)), key)
            table = re.search(r"  const TEXT = \{\n.*?\n  \};\n", script, re.S)[0] + "".join(re.findall(r"^  Object\.assign\(TEXT, \{.*?^  \}\);\n|^  TEXT\.\w+ = [^\n]*\n", script, re.S | re.M))
            known = {k for k, _, _ in PAIR.findall(table)}
            used = set(re.findall(r"TEXT\.(\w+)", script))
            self.assertEqual(used - known, set())
            self.assertEqual(known - used, {"today", "yesterday", "earlier", "principle", "inference", "check"})  # named by the reply or the list

    def test_no_chinese_text_stands_outside_the_tables(self):
        for by_mail in (False, True):
            script = page(by_mail).split("<script>")[1]
            code = re.sub(r'\{ "?zh"?: "(?:[^"\\]|\\.)*",\s*"?en"?: "(?:[^"\\]|\\.)*" \}', "", script)
            code = re.sub(r"(?<![:\"])//.*", "", code)
            left = [x for x in re.findall(r'"((?:[^"\\\n]|\\.)*)"', code) if HAN.search(x)]
            self.assertEqual(sorted(left), sorted(["「", "、", "第 ", " 頁"] if by_mail else ["「", "第 ", " 頁"]))  # the manual's own marks, a reply's own page

    def test_the_english_next_steps_name_the_buttons_of_the_page(self):
        for names, by_mail in ((desk.ENGLISH, False), (desk.MAILED + desk.ENGLISH, True)):
            said = [desk.front_reply(k, "hello there") for k in desk.FRONT] + [desk.trouble(c, "hello there") for c in desk.TROUBLE]
            said += [desk.packed("x", "en", [], nxt=[x]) for x in re.findall(r'"([^"\n]*(?:轉人工|建立工單|重試)[^"\n]*)"', (REPO / "desk.py").read_text("utf-8").split("# --- DEXRAG_HUMAN_MAIL")[0])
                     if re.match(r"[A-Z]", x)]
            texts = dict(reversed(english(page(by_mail))))  # TEXT stands before the table of the mail form
            buttons = {texts["hand"], texts["retry"]} | (set() if by_mail else {texts["ticketSend"]})
            named = set()
            for out in (desk.mailed(x, names) for x in said):
                for line in (*out["sections"]["next"], out["text"]):
                    self.assertIsNone(HAN.search(line), line)
                    named |= set(re.findall(r'[Pp]ress "([^"]+)"', line))
            self.assertEqual(named, buttons)

    def test_the_page_names_its_own_buttons(self):
        for by_mail in (False, True):
            texts = [en for _, en in english(page(by_mail))]
            named = {x for t in texts for x in re.findall(r'[Pp]ress "([^"]+)"|then "([^"]+)"', t) for x in x if x}
            self.assertTrue(named)
            self.assertLessEqual(named, set(texts))

    def test_the_english_refusals(self):
        for error, said in tickets.SAID.items():
            self.assertEqual(set(said), {"zh", "en"})
            self.assertIsNone(HAN.search(said["en"]), error)
        self.assertEqual(tickets.refused("daily", {"lang": "fr"}, n=3)["message"], "今天已送出 3 次，已達每日上限，請明天再試。")


class TestOn(Base):
    t48 = {"env": ON["env"] | LANG}

    def test_the_page_is_told_and_the_next_step_names_its_button(self):
        self.assertIs(self.s.c.get("/api/session").json()["lang"], True)
        body = self.s.ask("查無 顏色 what colour is it, I want to talk to a person")
        zh = self.s.ask("查無 顏色是什麼")
        self.assertIn("請按「寄給真人處理」", zh["text"])
        with mock.patch.object(desk, "front", lambda q: "human"):
            body = self.s.ask("I want to talk to a person")
        self.assertEqual(body["lang"], "en")
        self.assertIsNone(HAN.search(body["text"]))

    def test_the_form_answers_in_the_language_of_the_page_and_the_mail_stays_chinese(self):
        case = asked(self.s.ask("查無 顏色"))
        ask = lambda **more: self.s.c.post("/api/tickets/preview", json=case | more).json()  # noqa: E731
        self.assertEqual(ask(contact_email="x")["message"], tickets.SAID["email"]["zh"])
        self.assertEqual(ask(contact_email="x", lang="en")["message"], tickets.SAID["email"]["en"])
        self.assertEqual(ask(contact_name="長" * 81, lang="en")["message"], "Too long: a name has at most 80 characters, every other field at most 1000.")
        self.assertEqual(ask(lang="en"), ask())
        self.assertIn("【客人補充的資料】", ask(lang="en")["text"])
        changed = self.s.c.post("/api/tickets", json=case | {"preview": "0", "lang": "en"})
        self.assertEqual((changed.status_code, changed.json()), (409, {"error": "changed", "message": tickets.SAID["changed"]["en"]}))
        self.assertEqual(self.send(case | {"lang": "en"}).status_code, 200)


class TestOff(Base):
    def test_as_before(self):
        self.assertNotIn("lang", self.s.c.get("/api/session").json())
        with mock.patch.object(desk, "front", lambda q: "complaint"):
            self.assertIn("press 寄給真人處理 (send to a person)", self.s.ask("this did not help")["text"])


if __name__ == "__main__":
    unittest.main()
