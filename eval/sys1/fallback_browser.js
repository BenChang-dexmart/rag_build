// The fallback page in a real browser (test_fallback.py runs this): node fallback_browser.js SPEC.json
// SPEC: { url, core, chrome, shots, answered, missing, miss, all }. `all`: click every recorded question as well.
"use strict";
const fs = require("fs"), path = require("path"), assert = require("assert");
const SPEC = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const { chromium } = require(SPEC.core);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch({ executablePath: SPEC.chrome, headless: true });
  try {
    for (const [w, h] of [[1920, 1080], [1024, 768], [390, 844]]) {
      const p = await (await browser.newContext({ viewport: { width: w, height: h } })).newPage(), bad = [];
      p.setDefaultTimeout(10000);
      p.on("pageerror", (e) => bad.push(String(e)));
      const shot = async (name) => { await sleep(400); if (SPEC.shots) await p.screenshot({ path: path.join(SPEC.shots, "fallback-" + name + "-" + w + ".png") }); };
      const banner = async (when) => {  // on top at every point of it, and the page does not run out of the window
        const v = await p.evaluate(() => {
          const b = document.querySelector("#fallback-banner"), r = b.getBoundingClientRect();
          return { text: b.innerText, top: r.top, seen: [0.02, 0.5, 0.98].every((x) => [2, r.height - 2].every((y) => b.contains(document.elementFromPoint(r.width * x, y)))),
            fits: document.documentElement.scrollHeight <= innerHeight && document.documentElement.scrollWidth <= innerWidth,
            box: document.querySelector("#ask-form").getBoundingClientRect().bottom <= innerHeight };
        });
        assert(v.text.includes("備援頁") && v.top === 0 && v.seen && v.fits && v.box, w + " " + when + " " + JSON.stringify(v));
      };
      const last = () => p.evaluate(() => { const m = [...document.querySelectorAll(".message")]; return { asked: m[m.length - 2].innerText, text: m[m.length - 1].innerText, tags: m[m.length - 1].querySelectorAll(".tag").length, buttons: m[m.length - 1].querySelectorAll(".act").length }; });
      const settled = (n) => p.waitForFunction((k) => document.querySelectorAll(".message.assistant:not(.typing)").length === k && !document.querySelector(".typing"), n);
      const wide = w > 1100;
      await p.goto(SPEC.url);
      await banner("start");
      const items = p.locator((wide ? "#side-list" : "#fallback-start") + " .fallback-q");
      assert.strictEqual(await items.first().isVisible(), true, "the list is out of sight at the start");
      await shot("start");
      await items.filter({ hasText: SPEC.answered }).first().click();
      await settled(1);
      let v = await last();
      assert.strictEqual(v.asked, SPEC.answered);
      assert.strictEqual(v.buttons, 0, "ticket or feedback buttons that cannot work");
      await p.locator("button.ref").first().click();
      await sleep(200);
      await banner("panel");
      await shot("answer");
      await p.click("#ev-close");
      await p.fill("#question-input", SPEC.missing); await p.click("#submit-btn");
      await settled(2);
      v = await last();
      assert.deepStrictEqual([v.asked, v.text.trim(), v.tags], [SPEC.missing, SPEC.miss, 0]);
      await banner("not recorded");
      await shot("not-recorded");
      if (!wide) {  // later in the talk the list is in the drawer
        await p.click("#side-toggle");
        await banner("drawer");
        await shot("list");
        await p.locator("#side-list .fallback-q").filter({ hasText: SPEC.answered }).first().click();
        await settled(3);
        assert.strictEqual(await p.locator("#sidebar").isVisible(), false);
      }
      if (SPEC.all && wide) {
        const n = await items.count(), start = await p.locator(".message.assistant").count();
        for (let i = 0; i < n; i++) {
          const q = await items.nth(i).innerText();
          await items.nth(i).click(); await settled(start + i + 1);
          v = await last();
          if (v.asked !== q || v.text.includes(SPEC.miss) || /^(回答無法顯示|以純文字顯示|服務暫時無法使用|頁面發生問題|未知)/.test(v.text)) bad.push(q + ": " + v.text.slice(0, 80));
        }
        console.log("played " + n);
      }
      assert.deepStrictEqual(bad, []);
      await p.context().close();
    }
  } finally { await browser.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
