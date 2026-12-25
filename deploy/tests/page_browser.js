// The page in a real browser (test_page.py runs this): node page_browser.js SPEC.json -> one JSON line per scenario.
// SPEC: { page, core, chrome, shots, only, errors, replies, service, wait_s }. With `service` the browser goes through a
// proxy to the real web process; without it a small server here plays the service. "Down" closes the port, so the
// browser gets a refused connection as when the tunnel is gone.
"use strict";
const fs = require("fs"), http = require("http"), net = require("net"), path = require("path"), assert = require("assert");
const SPEC = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const { chromium } = require(SPEC.core);
const DOWN = "服務暫時無法使用", BACK = "服務已恢復";
const OK = { status: "answer", desk: "answer", lang: "zh", reply: "合成回答", claims: [], options: [],
  sections: { answer: [{ text: "合成回答", refs: [] }], notes: [], sources: [], next: [] } };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

class Front {  // one port that can go down and come up again
  constructor(make) { this.make = make; this.port = 0; }
  async up() {
    this.sockets = new Set();
    this.srv = this.make();
    this.srv.on("connection", (s) => { this.sockets.add(s); s.on("close", () => this.sockets.delete(s)); });
    await new Promise((r, no) => this.srv.once("error", no).listen(this.port, "127.0.0.1", r));
    this.port = this.srv.address().port;
  }
  async down() { const closed = new Promise((r) => this.srv.close(r)); this.sockets.forEach((s) => s.destroy()); await closed; }
}

function fakeService() {
  const S = { asked: [], ask: () => ({ body: OK }), session: () => ({ body: { username: "demo", csrf: "c", desk: true } }),
    ready: () => ({ body: { ready: true } }), conv: () => ({ code: 404, body: { error: "not found" } }), list: () => ({ body: { items: [], next: null } }), more: {} };
  S.make = () => http.createServer((q, r) => {
    let sent = "";
    q.on("data", (d) => { sent += d; });
    q.on("end", async () => {
      const u = q.url.split("?")[0];
      let a;
      if (u === "/" || u === "/login") a = { html: u === "/" ? fs.readFileSync(SPEC.page, "utf8") : "<p>login</p>" };
      else if (u === "/api/session") a = S.session();
      else if (u === "/readyz") a = S.ready();
      else if (u === "/api/conversations") a = S.list();
      else if (u.startsWith("/api/conversations/")) a = S.conv(u.split("/").pop());
      else if (u === "/api/ask") { S.asked.push(JSON.parse(sent)); a = await S.ask(JSON.parse(sent), S.asked.length); }
      else a = S.more[u] ? S.more[u](sent ? JSON.parse(sent) : null) : { code: 404, body: { error: "not found" } };
      if (a.cut) { r.writeHead(200, { "Content-Type": "application/json", "Content-Length": "5000" }); r.write('{"reply":'); return setTimeout(() => q.socket.destroy(), 100); }
      r.writeHead(a.code || 200, { "Content-Type": a.html ? "text/html; charset=utf-8" : "application/json" });
      r.end(a.html || a.raw || JSON.stringify(a.body));
    });
  });
  return S;
}

// --- what a customer sees and does
const view = (p) => p.evaluate(() => {
  const t = (e) => e ? e.innerText.trim() : "", note = document.querySelector("#service-note");
  return { input: document.querySelector("#question-input").value, users: [...document.querySelectorAll(".message.user")].map(t),
    replies: [...document.querySelectorAll(".message.assistant")].map((e) => ({ tag: t(e.querySelector(".status-tag")), text: e.innerText })),
    note: note && !note.classList.contains("hidden") ? t(note) : "" };
});
const settled = (p) => p.waitForFunction(() => document.querySelector("#submit-btn").textContent === "送出" && !document.querySelector(".typing"), null, { timeout: 150000 });
async function send(p, q) { await p.fill("#question-input", q); await p.click("#submit-btn"); await settled(p); const v = await view(p); return Object.assign(v, { last: v.replies[v.replies.length - 1] }); }
const retry = async (p) => { await p.locator(".message.assistant").last().getByRole("button", { name: /重試|再問/ }).click(); await sleep(50); await settled(p); };
const noteSays = (p, text) => p.waitForFunction((w) => { const n = document.querySelector("#service-note"); return n && !n.classList.contains("hidden") && n.textContent.includes(w); }, text, { timeout: 20000 });
const notDown = (v) => assert(!v.last.text.includes("連線") && !v.last.text.includes(DOWN) && !v.note.includes(DOWN), "called a connection error: " + v.last.text);
async function shot(p, name) {
  if (!SPEC.shots) return;
  for (const [w, h, k] of [[1440, 900, "desktop"], [390, 844, "phone"]]) {
    await p.setViewportSize({ width: w, height: h });
    await p.evaluate(() => { const m = document.querySelector("#messages").lastElementChild; if (m) m.scrollIntoView({ block: "start", behavior: "instant" }); });
    await sleep(300);
    await p.screenshot({ path: path.join(SPEC.shots, name + "-" + k + ".png") });
  }
  await p.setViewportSize({ width: 1440, height: 900 });
}

const FAKE = {
  async real_replies({ p, S }) {  // each live, then all of them again as an earlier conversation
    const real = JSON.parse(fs.readFileSync(SPEC.replies, "utf8")), bad = [];
    const squash = (t) => t.replace(/[\s\d]/g, "");
    const check = (r, x, how) => {
      const c = (r.body.claims || [])[0];
      if (!x || /連線|無法使用|無法顯示|純文字|問題$|未知/.test(x.tag) || (c && !squash(x.text).includes(squash(c.text)))) bad.push([how, r.kind, r.body.request_id, x && x.tag]);
    };
    for (const r of real) {
      S.ask = () => ({ code: r.code, body: r.body });
      await p.click("#new-chat");
      check(r, (await send(p, r.question.slice(0, 500))).last, "live");
    }
    S.conv = () => ({ body: { id: "c1", title: "t", turns: real.map((r) => ({ question: r.question, state: null, code: r.code, reply: r.body, ticket: null, rating: null })) } });
    await p.evaluate(() => sessionStorage.setItem("dexrag-conversation", "c1"));
    await p.reload();
    await p.waitForFunction((n) => document.querySelectorAll(".message.assistant").length >= n, real.length, { timeout: 60000 });
    const again = (await view(p)).replies;
    real.forEach((r, i) => check(r, again[i], "replay"));
    assert.deepStrictEqual(bad, []);
    return { live: real.length, replay: again.length };
  },
  async broken_replies({ p, S }) {
    for (const [name, a] of Object.entries({ empty: { body: {} }, null: { body: null }, html: { raw: "<html>x</html>" }, sections: { body: { status: "answer", desk: "answer", sections: {} } } })) {
      S.ask = () => a;
      const v = await send(p, "問題 " + name);
      notDown(v);
      assert.strictEqual(v.last.tag, "回答無法顯示", name);
      assert.strictEqual(v.input, "問題 " + name);
    }
    await shot(p, "3-page-cannot-show");
    S.ask = () => ({ body: { status: "answer", desk: "answer", sections: {}, reply: "甲句。\n乙句。", warning: "請先斷電" } });
    const v = await send(p, "版面壞掉");
    notDown(v);
    for (const w of ["甲句。", "乙句。", "請先斷電"]) assert(v.last.text.includes(w), v.last.text);
    assert.strictEqual(v.input, "");
  },
  async service_errors({ p, S }) {
    for (const e of SPEC.errors) {  // the service's own bodies, with the service desk and without it
      S.ask = () => ({ code: e.code, body: e.body });
      const q = "問題 " + e.name, v = await send(p, q);
      notDown(v);
      assert.strictEqual(v.last.tag, e.tag, e.name);
      assert.strictEqual(v.input, q, e.name + ": the question is gone");
      assert(!/語言模型|HTTP|JSON|error/i.test(v.last.text), v.last.text);
      if (e.name === "desk error_timeout") await shot(p, "2-service-error");
      if (e.retry) {
        S.ask = () => ({ body: OK });
        await retry(p);
        const w = await view(p);
        assert.strictEqual(w.replies[w.replies.length - 1].text.includes("合成回答"), true, e.name);
        assert.deepStrictEqual([w.input, w.users.filter((x) => x === q).length], ["", 1], e.name);
      }
    }
  },
  async unreachable_and_back({ p, S, front }) {
    await front.down();
    const v = await send(p, "DEV 電壓");
    assert.strictEqual(v.last.tag, DOWN);
    assert.strictEqual(v.input, "DEV 電壓");
    await noteSays(p, DOWN);
    await shot(p, "1-unreachable");
    await p.fill("#question-input", "客人新打的字");
    await retry(p);
    const again = await view(p);
    assert.deepStrictEqual([again.input, again.users], ["客人新打的字", ["DEV 電壓"]]);  // not over the new text; one bubble, not two
    await front.up();
    await noteSays(p, BACK);
    await shot(p, "4-back");
    await sleep(6000);
    assert.strictEqual(S.asked.length, 0, "the question was sent without the customer");
    await retry(p);
    const w = await view(p);
    assert.deepStrictEqual([S.asked.map((x) => x.question), w.input, w.note], [["DEV 電壓"], "客人新打的字", ""]);
    assert(w.replies[0].text.includes("合成回答"));
  },
  async retry_is_in_sight({ p, front }) {  // not under the composer, also below a long conversation on a phone
    await p.setViewportSize({ width: 390, height: 844 });
    for (let i = 0; i < 6; i++) await send(p, "第 " + i + " 題");
    await front.down();
    await send(p, "DEV 電壓");
    await noteSays(p, DOWN); await sleep(1500);
    const [button, note] = await p.evaluate(() => [[...document.querySelectorAll(".message.assistant .chip")].pop(), document.querySelector("#service-note")].map((e) => e.getBoundingClientRect().toJSON()));
    assert(button.top > 110 && button.bottom <= note.top, JSON.stringify([button, note]));
  },
  async an_earlier_question_retried_after_another({ p, S, front }) {  // the later answer stays on the page
    await front.down();
    await send(p, "第一題");
    await front.up();
    await noteSays(p, BACK);
    S.ask = () => ({ body: Object.assign({}, OK, { conversation_id: "c1" }) });
    await send(p, "第二題");
    await p.getByRole("button", { name: "重試" }).click(); await sleep(50); await settled(p);
    const v = await view(p);
    assert.deepStrictEqual([v.users, v.replies.length], [["第二題", "第一題"], 2]);
    assert.deepStrictEqual(S.asked.map((x) => [x.question, x.conversation_id]), [["第二題", null], ["第一題", "c1"]]);
  },
  async sent_again_from_the_box({ p, S, front }) {
    S.ask = () => ({ body: Object.assign({}, OK, { status: "clarify", desk: "model", state: { pending: "電壓多少", candidates: [], inferred: false } }) });
    await send(p, "電壓多少");
    await front.down();
    await send(p, "BVP");
    await front.up();
    await noteSays(p, BACK);
    await p.click("#submit-btn");
    await sleep(50); await settled(p);
    assert.strictEqual(S.asked[1].question, "BVP");
    assert.strictEqual((S.asked[1].state || {}).pending, "電壓多少", "the follow-up lost the question it belongs to");
    assert.deepStrictEqual((await view(p)).users, ["電壓多少", "BVP"]);
  },
  async gateway_page_and_broken_off_reply({ p, S }) {
    for (const a of [{ code: 502, raw: "<html>Bad Gateway</html>" }, { cut: true }]) {
      S.ask = () => a;
      const v = await send(p, "閘道");
      assert.deepStrictEqual([v.last.tag, v.input], [DOWN, "閘道"]);
    }
    S.ask = () => ({ code: 500, raw: "Internal Server Error" });
    const v = await send(p, "程式錯誤");
    assert.deepStrictEqual([v.last.tag, v.input], ["系統錯誤", "程式錯誤"]);
  },
  async back_but_not_ready({ p, S, front }) {
    await front.down();
    await send(p, "Q");
    S.ready = () => ({ code: 503, body: { ready: false } });
    await front.up();
    await noteSays(p, "準備中");
    S.ready = () => ({ body: { ready: true } });
    await noteSays(p, BACK);
  },
  async session_unknown_at_load({ p, S, url }) {
    S.session = () => ({ code: 502, raw: "x" });
    await p.goto(url);
    await noteSays(p, DOWN);
    S.session = () => ({ body: { username: "demo", csrf: "c", desk: true } });
    await noteSays(p, BACK);
    const v = await send(p, "Q");
    assert.deepStrictEqual([S.asked.length, v.last.text.includes("合成回答")], [1, true]);
  },
  async token_renewal_while_down({ p, S }) {
    S.ask = () => { S.session = () => ({ code: 502, raw: "x" }); return { code: 403, body: { error: "csrf" } }; };
    const v = await send(p, "Q");
    assert.deepStrictEqual([new URL(p.url()).pathname, v.last.tag, v.input], ["/", DOWN, "Q"]);
  },
  async login_expired_and_reload({ p, S, url, front }) {
    S.ask = () => ({ code: 401, body: { error: "login" } });
    await p.fill("#question-input", "登入前的問題");
    await Promise.all([p.waitForURL("**/login"), p.click("#submit-btn")]);
    await p.goto(url);
    await p.waitForFunction(() => document.querySelector("#question-input").value === "登入前的問題", null, { timeout: 5000 });
    S.session = () => ({ body: { username: "other", csrf: "c", desk: true } });
    await p.reload(); await sleep(500);
    assert.strictEqual((await view(p)).input, "", "another account sees the question");
    S.session = () => ({ body: { username: "demo", csrf: "c", desk: true } });
    await p.reload(); await sleep(300);
    await front.down();
    await send(p, "重新整理也要在");
    await front.up();
    await p.reload(); await sleep(500);
    assert.strictEqual((await view(p)).input, "重新整理也要在");
    S.ask = () => ({ body: OK });
    await p.click("#submit-btn"); await sleep(50); await settled(p);
    await p.reload(); await sleep(500);
    assert.strictEqual((await view(p)).input, "", "an answered question came back");
  },
  async conversation_taken_off_the_list({ p, S }) {
    S.ask = () => ({ body: Object.assign({}, OK, { conversation_id: "c1" }) });
    await send(p, "第一題");
    S.ask = (b) => b.conversation_id ? { code: 404, body: { error: "not found", status: "not_found", message: "這段對話已不在清單中，請按「新對話」再問一次。" } } : { body: OK };
    const v = await send(p, "第二題");
    assert.deepStrictEqual([v.last.tag, v.input], ["對話已移除", "第二題"]);
    await retry(p);
    assert.deepStrictEqual([S.asked[2].question, S.asked[2].conversation_id, (await view(p)).users], ["第二題", null, ["第二題"]]);
  },
  async opening_a_conversation({ p, S, front }) {
    S.list = () => ({ body: { items: [{ id: "c9", title: "舊對話", date: "2026-12-21", group: "yesterday" }], next: null } });
    const turns = [["Q1", { body: OK }], ["Q2", null], ["Q3", { body: OK }]].map(([question, r]) => ({ question, state: null, code: 200, reply: r ? r.body : { status: "answer", desk: "answer", sections: {} }, ticket: null, rating: null }));
    S.conv = () => ({ code: 500, body: { error: "x" } });
    await p.reload();
    const open = () => p.locator(".side-open").first().click();
    await open(); await settled(p); await sleep(300);
    let v = await view(p);
    assert.strictEqual(v.replies[0].tag, "對話無法開啟");
    assert.strictEqual(v.note, "");
    await front.down();
    await open(); await settled(p); await sleep(300);
    v = await view(p);
    assert.strictEqual(v.replies[0].tag, DOWN);
    S.conv = () => ({ body: { id: "c9", title: "舊對話", turns } });
    await front.up();
    await p.waitForFunction(() => document.querySelectorAll(".message.user").length === 3, null, { timeout: 20000 });
    v = await view(p);
    assert.deepStrictEqual(v.replies.map((x) => x.text.includes("合成回答")), [true, false, true]);  // one bad turn, two shown
  },
  async an_accident_that_is_none({ p, S }) {  // its button is one like the others, live and after a reload; typed text goes with the same state
    const reply = SPEC.accident, button = reply.options[0], q = reply.state.pending;
    const press = async () => { await p.locator(".message.assistant").first().getByRole("button", { name: button }).click(); await sleep(50); await settled(p); };
    S.ask = (b) => ({ body: Object.assign({ conversation_id: "c1" }, b.question === q ? reply : OK) });
    const v = await send(p, q);
    assert(v.last.text.includes(reply.sections.answer[0].text), v.last.text);
    await press();
    S.conv = () => ({ body: { id: "c1", title: "t", turns: [{ question: q, state: null, code: 200, reply, ticket: null, rating: null }] } });
    await p.reload();
    await p.waitForFunction(() => document.querySelectorAll(".message.assistant").length === 1, null, { timeout: 5000 });
    await press();
    await p.reload();
    await p.waitForFunction(() => document.querySelectorAll(".message.assistant").length === 1, null, { timeout: 5000 });
    await send(p, "LC1");
    assert.deepStrictEqual(S.asked.slice(1).map((x) => [x.question, x.state, x.conversation_id]), [[button, reply.state, "c1"], [button, reply.state, "c1"], ["LC1", reply.state, "c1"]]);
  },
  async page_moved_on({ p, S, front }) {
    let go; const gate = new Promise((r) => { go = r; });
    S.ask = async () => { await gate; return { cut: true }; };
    await p.fill("#question-input", "離開前的問題"); await p.click("#submit-btn"); await sleep(300);
    await p.click("#new-chat");
    go();
    await noteSays(p, DOWN).catch(() => {});
    const v = await view(p);
    assert.strictEqual(v.input, "離開前的問題");
    assert(v.replies[0].text.includes("離開前的問題"));
  },
  async one_filled_button({ p, S }) {  // what the customer should do next is what stands out
    const filled = () => p.evaluate(() => [...document.querySelectorAll("button")].filter((b) => b.checkVisibility() && getComputedStyle(b).backgroundColor === "rgb(0, 180, 160)").map((b) => b.textContent));
    const reply = (more) => ({ body: Object.assign({}, OK, { request_id: "r1", ticket_offer: "engineering" }, more) });
    S.ask = () => reply({ desk: "highrisk" });
    await send(p, "第一題"); await p.fill("#question-input", "還沒送出");
    assert.deepStrictEqual(await filled(), ["轉人工", "送出"]);
    await p.getByRole("button", { name: "轉人工" }).click();
    assert.deepStrictEqual(await filled(), ["建立工單"]);
    S.ask = () => reply({ desk: "model", status: "clarify", options: ["BVP", "DEV"], sections: { answer: [{ text: "請告知型號。", refs: [] }], notes: [], sources: [], next: ["請點選或輸入型號。"] } });
    await p.getByRole("button", { name: "轉人工" }).click();  // closes the form
    await send(p, "第二題");
    assert.deepStrictEqual(await filled(), ["轉人工"]);  // the first reply's; on the ask-back the models stand out
    const [model, hand] = await p.evaluate(() => { const m = [...document.querySelectorAll(".message.assistant")].pop(); return [".chip", ".act:nth-of-type(3)"].map((q) => { const s = getComputedStyle(m.querySelector(q)); return [parseFloat(s.fontSize), s.backgroundColor, m.querySelector(q).textContent]; }); });
    assert.deepStrictEqual([model[2], hand[2], hand[1]], ["BVP", "轉人工", "rgb(255, 255, 255)"]);
    assert(model[0] > hand[0] && model[1] !== hand[1], JSON.stringify([model, hand]));
  },
  async wide_table_and_growing_input_on_a_phone({ p, S }) {
    const row = "| " + Array(8).fill("一格內容").join(" | ") + " |";
    S.ask = () => ({ body: Object.assign({}, OK, { sections: { answer: [], notes: [{ item: null, text: "表\n" + row + "\n" + row }], sources: [], next: [] } }) });
    await p.setViewportSize({ width: 390, height: 844 });
    await send(p, "表格"); await sleep(200);
    const cue = () => p.evaluate(() => { const t = document.querySelector(".table"); return [t.classList.contains("before"), t.classList.contains("after"), document.documentElement.scrollWidth <= innerWidth]; });
    assert.deepStrictEqual(await cue(), [false, true, true]);
    await p.evaluate(() => { document.querySelector(".table-scroll").scrollLeft = 9999; }); await sleep(200);
    assert.deepStrictEqual(await cue(), [true, false, true]);
    const height = () => p.evaluate(() => document.querySelector("#question-input").offsetHeight), one = await height();
    await p.fill("#question-input", "很長的問題".repeat(12));
    const box = await p.evaluate(() => { const i = document.querySelector("#question-input"); return i.scrollHeight - i.clientHeight; });
    assert(await height() > one * 2 && box <= 1, "the input did not grow");
    await p.fill("#question-input", "");
    assert.strictEqual(await height(), one);
  },
  async the_selected_quote_is_bold({ p, S }) {  // its table's first row too; the other quotes are not
    const claim = (n) => ({ text: "句" + n, title: "手冊", doc_id: "d", pages: [n, n], quote: "項目" + n + " | " + n + " A\n| 次列" + n + " | 1 |" });
    S.ask = () => ({ body: Object.assign({}, OK, { claims: [claim(1), claim(2)], sections: { notes: [], next: [],
      answer: [{ text: "句1", refs: [1] }, { text: "句2", refs: [2] }], sources: [1, 2].map((n) => ({ n, title: "手冊", page: "第 " + n + " 頁" })) } }) });
    await send(p, "電流");
    const weights = () => p.evaluate(() => [...document.querySelectorAll(".ev-item")].map((i) => [...i.querySelectorAll("td")].map((d) => getComputedStyle(d).fontWeight)));
    const bold = Array(4).fill("600"), plain = Array(4).fill("400");
    await p.locator("button.ref").nth(0).click();
    assert.deepStrictEqual(await weights(), [bold, plain]);
    await p.locator("button.ref").nth(1).click();
    assert.deepStrictEqual(await weights(), [plain, bold]);
  },
  async the_cited_sentence_is_in_sight({ p, S }) {  // beside the panel; in the panel when that covers the answer
    const n = 6, says = (i) => "第 " + i + " 個型號的指令碼與它的條件，這一句長到旁邊開著手冊原文時一定要折成兩行以上才放得下。";
    S.ask = () => ({ body: Object.assign({}, OK, { claims: Array.from({ length: n }, (_, i) => ({ text: says(i + 1), title: "手冊", pages: [i + 1, i + 1], quote: "原文" + (i + 1) })),
      sections: { notes: [], next: [], answer: Array.from({ length: n }, (_, i) => ({ text: says(i + 1), refs: [i + 1] })), sources: Array.from({ length: n }, (_, i) => ({ n: i + 1, title: "手冊", page: "第 " + (i + 1) + " 頁" })) } }) });
    await send(p, "指令碼");
    const bad = [];
    for (const [w, h] of [[1366, 768], [1366, 900], [1400, 900], [1500, 900], [1536, 864], [1920, 1080], [1280, 720], [390, 844], [360, 740]]) {
      await p.setViewportSize({ width: w, height: h });
      await p.locator("button.ref").last().click(); await sleep(150);
      const v = await p.evaluate(() => {
        const box = document.querySelector("#scroller").getBoundingClientRect(), line = [...document.querySelectorAll(".line")].pop().getBoundingClientRect();
        const claim = document.querySelector(".ev-item.active .ev-claim"), panel = document.querySelector("#evidence").getBoundingClientRect();
        return { line: line.top >= box.top - 1 && line.bottom <= box.bottom + 1, covered: line.right > panel.left + 1, told: !!claim && claim.checkVisibility() };
      });
      if (!v.line || v.covered !== v.told) bad.push([w, h, v]);
      await p.click("#ev-close");
      await p.evaluate(() => { const s = document.querySelector("#scroller"); s.scrollTop = s.scrollHeight; });
    }
    assert.deepStrictEqual(bad, []);
  },
  async rows_quoted_on_one_line({ p, S }) {  // many rows the model wrote as one: text that wraps; a table that is that wide stays one
    const run = Array.from({ length: 12 }, (_, i) => i + " | OUT-" + i + " | What output " + i + " does.").join(" | ");
    const bits = "| Bit | " + Array.from({ length: 16 }, (_, i) => 15 - i).join(" | ") + " |";
    const claim = (n, quote) => ({ text: "句" + n, title: "手冊", pages: [n, n], quote });
    S.ask = () => ({ body: Object.assign({}, OK, { claims: [claim(1, run), claim(2, bits + "\n" + bits.replace("Bit", "Use"))], sections: { notes: [], next: [],
      answer: [{ text: "句1", refs: [1] }, { text: "句2", refs: [2] }], sources: [1, 2].map((n) => ({ n, title: "手冊", page: "第 " + n + " 頁" })) } }) });
    await p.setViewportSize({ width: 360, height: 740 });
    await send(p, "功能表");
    await p.locator("button.ref").first().click();
    const v = await p.evaluate(() => [...document.querySelectorAll(".ev-quote")].map((q) => ({ tables: q.querySelectorAll("table").length, rows: q.querySelectorAll("tr").length, wide: q.scrollWidth > q.clientWidth, text: q.innerText })));
    assert.deepStrictEqual([v[0].tables, v[0].wide, v[1].tables, v[1].rows], [0, false, 1, 2]);
    assert(v[0].text.includes("11 | OUT-11 | What output 11 does."), v[0].text);
  },
  async our_remarks_are_not_the_manuals_words({ p, S }) {  // what we wrote into the text of a manual is taken off; a bracket the manual prints stays
    const quotes = ["| 連接台數 | 最多 14 台 (Multi-drive 協定最多 4 台)[中英版不一致：zh p3 = max 14；en p3 = 14 units max] |",
      "| 09-03 | 範圍 [單位=1%] | -32767 ~ +32768[手冊疑似錯誤：範圍印 -32767 ~ +32768；原文照留] | ALM-RST [8] |",
      "| 04-05 | 0408h ~ 040Bh [原印 0404h ~ 0407h，依同份 p17 M2 編排修正（操作員 2026-11-23）] | 4008h ~ 400Bh[原印 4004h ~ 4007h，依同份 p17 M2 編排修正（操作員 2026-11-23）] |",
      "範圍 -255~255[截圖印 Limit ±256；操作員 2026-11-23 確認範圍 -255~255；本頁 p3]", "[圖] 3.3. 連接\n| [判讀] overall width | 190 max. |"];
    S.ask = () => ({ body: Object.assign({}, OK, { claims: quotes.map((quote, i) => ({ text: "句" + i, title: "手冊", pages: [i + 1, i + 1], quote })), sections: { notes: [], next: [],
      answer: quotes.map((_, i) => ({ text: "句" + i, refs: [i + 1] })), sources: quotes.map((_, i) => ({ n: i + 1, title: "手冊", page: "第 " + (i + 1) + " 頁" })) } }) });
    await send(p, "連接台數");
    await p.locator("button.ref").first().click();
    const v = await p.evaluate(() => [...document.querySelectorAll(".ev-item")].map((e) => [[...e.querySelectorAll(".ev-quote td, .ev-quote .quote-text")].map((c) => c.innerText.trim()),
      e.querySelector(".ev-quote").nextElementSibling ? e.querySelector(".ev-quote").nextElementSibling.innerText : ""]));
    assert.deepStrictEqual(v, [[["連接台數", "最多 14 台 (Multi-drive 協定最多 4 台)"], ""],
      [["09-03", "範圍 [單位=1%]", "-32767 ~ +32768", "ALM-RST [8]"], ""],
      [["04-05", "0408h ~ 040Bh", "4008h ~ 400Bh"], "上面有更正過的內容，手冊此頁印的是「0404h ~ 0407h」、「4004h ~ 4007h」。"],
      [["範圍 -255~255"], "上面有更正過的內容，手冊此頁印的是「Limit ±256」。"],
      [["3.3. 連接", "overall width（依圖判讀，手冊未印名稱）", "190 max."], ""]]);
  },
  async a_rating_keeps_the_open_form({ p, S }) {
    S.ask = () => ({ body: Object.assign({}, OK, { request_id: "r1" }) });
    S.more["/api/feedback"] = () => ({ body: { ok: true } });
    await send(p, "第一題");
    await p.getByRole("button", { name: "轉人工" }).click();
    await p.fill(".trial-box textarea", "馬達會異音");
    await p.getByRole("button", { name: "有幫助" }).click();
    await p.waitForFunction(() => document.querySelector(".trial-msg").textContent.includes("已收到回饋"));
    assert.strictEqual(await p.locator(".trial-box textarea").inputValue(), "馬達會異音");
    await p.getByRole("button", { name: "沒幫助" }).click();
    await p.locator(".trial-box").getByRole("button", { name: "送出" }).click();
    await p.waitForFunction(() => !document.querySelector(".trial-box"));  // its own form closes
  },
  async a_low_window({ p, S }) {  // a phone on its side: the conversations can be reached, and 送出 with the keyboard open
    S.list = () => ({ body: { items: Array.from({ length: 4 }, (_, i) => ({ id: "c" + i, title: "舊對話 " + i, date: "2026-12-21", group: "yesterday" })), next: null } });
    await p.setViewportSize({ width: 740, height: 360 });
    await p.reload(); await sleep(300);
    await p.click("#side-toggle");
    const seen = await p.evaluate(() => {
      const last = [...document.querySelectorAll(".side-item")].pop(); last.scrollIntoView({ block: "end", behavior: "instant" });
      return [...document.querySelectorAll(".side-item")].filter((e) => { const r = e.getBoundingClientRect(); return [r.top + 2, r.bottom - 2].every((y) => y >= 0 && y <= innerHeight && e.contains(document.elementFromPoint(r.left + 20, y))); }).length;
    });
    assert(seen >= 3, "conversations in sight: " + seen);
    await p.click("#side-close");
    const bad = [];
    for (const [w, h] of [[740, 180], [844, 200], [360, 400]]) for (const n of [1, 120, 500]) {
      await p.setViewportSize({ width: w, height: h });
      await p.fill("#question-input", "字".repeat(n));
      const low = await p.evaluate(() => document.querySelector("#submit-btn").getBoundingClientRect().bottom - innerHeight);
      if (low > 0) bad.push([w, h, n, low]);
      if (SPEC.shots && n === 120) await p.screenshot({ path: path.join(SPEC.shots, "8-low-window-" + w + ".png") });
    }
    assert.deepStrictEqual(bad, []);
  },
  async too_long_is_said({ p, S }) {  // the whole text reaches the service's own check, and comes back whole
    const text = "參數表 ".repeat(200) + "以上，請問 04-02 的範圍是多少？";
    S.ask = (b) => b.question.length > 500 ? { code: 413, body: { status: "rejected_input", message: "問題超過 500 字。" } } : { body: OK };
    await p.evaluate((t) => { const i = document.querySelector("#question-input"); i.focus(); document.execCommand("insertText", false, t); }, text);
    assert.strictEqual(await p.locator("#char-count").innerText(), text.length + " / 500");
    await p.click("#submit-btn"); await sleep(50); await settled(p);
    const v = await view(p);
    assert.deepStrictEqual([v.replies[0].tag, v.replies[0].text.includes("超過 500 字"), v.input], ["請重新輸入", true, text]);
    await shot(p, "5-too-long");
  },
  async typed_text_stays_when_another_conversation_is_opened({ p, S }) {
    S.list = () => ({ body: { items: ["c1", "c2"].map((id) => ({ id, title: "舊對話 " + id, date: "2026-12-21", group: "yesterday" })), next: null } });
    S.conv = (id) => ({ body: { id, title: id, turns: [{ question: "Q " + id, state: null, code: 200, reply: OK, ticket: null, rating: null }] } });
    await p.reload(); await sleep(300);
    await p.fill("#question-input", "打到一半的下一題");
    await p.locator(".side-open").first().click(); await settled(p); await sleep(200);
    const v = await view(p);
    assert.deepStrictEqual([v.users, v.input], [["Q c1"], "打到一半的下一題"]);
    await p.click("#new-chat");
    assert.strictEqual((await view(p)).input, "");
    // 取消 in the list gives the keyboard back where it was
    await p.locator(".side-remove").nth(1).focus(); await p.keyboard.press("Enter"); await p.keyboard.press("Enter");
    assert.strictEqual(await p.evaluate(() => document.activeElement.getAttribute("aria-label")), "從清單移除：舊對話 c2");
  },
  async waiting_and_a_dead_connection({ p, S, url }) {  // nothing arrives and nothing breaks off: after the service's own limit it is a lost connection
    await p.clock.install(); await p.goto(url); await sleep(300);
    let go; const gate = new Promise((r) => { go = r; });
    S.ask = async () => { await gate; return { body: OK }; };
    await p.fill("#question-input", "慢的題"); await p.click("#submit-btn"); await sleep(300);
    const says = () => p.locator(".typing-indicator").innerText();
    await p.clock.runFor(5000);
    assert(!/人較多/.test(await says()), await says());
    await p.clock.runFor(20000);
    assert(/正在查閱手冊，已等待 2\d 秒.*人較多/.test(await says()), await says());
    await shot(p, "6-long-wait");
    await p.clock.runFor(220000);
    assert(/已等待 24\d 秒/.test(await says()), "given up before the service: " + await says());
    await p.clock.runFor(20000); await sleep(300);
    const v = await view(p);
    assert.deepStrictEqual([v.replies.map((x) => x.tag), v.input, await p.locator("#submit-btn").innerText()], [[DOWN], "慢的題", "送出"]);
    go();
  },
  async an_answer_that_came_while_another_was_waited_for({ p, S }) {  // both are in the conversation the page shows
    const turn = (question) => ({ question, state: null, code: 200, reply: OK, ticket: null, rating: null }), turns = [];
    S.list = () => ({ body: { items: turns.length ? [{ id: "c1", title: "起頭", date: "2026-12-21", group: "today" }] : [], next: null } });
    S.conv = () => ({ body: { id: "c1", title: "起頭", turns } });
    S.ask = async (b) => { await sleep(b.question === "慢題" ? 1500 : b.question === "快題" ? 1800 : 0); turns.push(turn(b.question)); return { body: Object.assign({}, OK, { conversation_id: "c1" }) }; };
    await send(p, "起頭"); await sleep(200);
    await p.fill("#question-input", "慢題"); await p.click("#submit-btn"); await sleep(100);
    await p.click("#new-chat");
    await p.locator(".side-open").first().click(); await settled(p); await sleep(100);
    await p.fill("#question-input", "快題"); await p.click("#submit-btn"); await sleep(2600);
    assert.deepStrictEqual((await view(p)).users, ["起頭", "慢題", "快題"]);
  },
  async mail_form({ p, S }) {  // the page with the hand-off by mail
    S.ask = () => ({ body: Object.assign({}, OK, { request_id: "r1", ticket_offer: "engineering" }) });
    S.more["/api/tickets/draft"] = () => ({ body: { contact_name: "展示", case_details: { model: "BVP", alarm: "" } } });
    S.more["/api/tickets/preview"] = () => ({ body: { subject: "[技術] BVP", reply_to: "a@example.com", text: "內文一行\n".repeat(60), preview: "x" } });
    S.more["/api/tickets"] = (b) => ({ body: b ? { ticket: "ABCD1234", mail: "sent" } : { items: [] } });
    const has = (sel) => p.evaluate((q) => !!document.activeElement.closest(q), sel), bad = [];
    for (const [w, h] of [[360, 740], [360, 640], [390, 664], [740, 360], [1366, 768], [1280, 720]]) {
      await p.setViewportSize({ width: w, height: h });
      await p.reload(); await sleep(200);
      await send(p, "重量");
      await p.getByRole("button", { name: "寄給真人處理" }).click(); await sleep(400);
      await p.fill(".mail-form input[type=email]", "a@example.com");
      await p.locator(".mail-form .primary").focus(); await p.keyboard.press("Enter");
      await p.waitForFunction(() => document.querySelector(".mail-text")); await sleep(900);
      const top = await p.evaluate(() => { const r = document.querySelector(".mail-note").getBoundingClientRect(), s = document.querySelector("#scroller").getBoundingClientRect(); return r.top >= s.top - 1 && r.bottom <= s.bottom; });
      if (!top) bad.push([w, h, "the preview does not start at its top"]);
      if (!await has(".mail-sheet") || await has("button")) bad.push([w, h, "focus after the preview"]);  // not on the button: a second Enter would send unread
      await p.locator(".mail-sheet").getByRole("button", { name: "返回修改" }).focus(); await p.keyboard.press("Enter");
      if (!await has(".mail-form")) bad.push([w, h, "focus after going back"]);
      await p.locator(".mail-form .primary").focus(); await p.keyboard.press("Enter"); await sleep(300);
      await p.locator(".mail-sheet .primary").focus(); await p.keyboard.press("Enter");
      await p.waitForFunction(() => document.querySelector(".trial-msg").textContent.includes("已寄出")); await sleep(100);
      if (!await has(".trial-msg")) bad.push([w, h, "focus after sending"]);
    }
    assert.deepStrictEqual(bad, []);
  },
  async long_answer({ p, S }) {
    S.ask = async () => { await sleep(SPEC.wait_s * 1000); return { body: OK }; };
    const t = Date.now(), v = await send(p, "慢");
    assert(v.last.text.includes("合成回答") && v.note === "", v.last.text);
    return { waited_s: Math.round((Date.now() - t) / 1000) };
  }
};

// --- through the real web process: SPEC.service = { port, user, password, calls: file the engine's calls are counted in }
const calls = () => fs.readFileSync(SPEC.service.calls, "utf8").split("\n").filter(Boolean);
async function login(p, url) {
  await p.goto(url + "/login");
  await p.fill("input[name=username]", SPEC.service.user); await p.fill("input[name=password]", SPEC.service.password);
  await Promise.all([p.waitForURL(url + "/"), p.click("button[type=submit]")]);
  await sleep(500);
}
const REAL = {
  async lost_first_answer({ p, front, url }) {  // the connection breaks while the engine works; the answer is stored
    await login(p, url);
    await p.fill("#question-input", "SLEEP 第一題"); await p.click("#submit-btn"); await sleep(250);
    await front.down(); await settled(p);
    assert.strictEqual((await view(p)).replies[0].tag, DOWN);
    await sleep(1000);
    await front.up();
    await noteSays(p, "已經顯示");
    await sleep(500);
    const v = await view(p);
    assert.deepStrictEqual([v.users, v.input, v.replies.length], [["SLEEP 第一題"], "", 1]);
    assert.strictEqual(v.replies[0].tag, "");
    assert.strictEqual(calls().filter((c) => c.includes("第一題")).length, 1);
    assert.deepStrictEqual(await p.locator(".side-title").allInnerTexts(), ["SLEEP 第一題"]);
  },
  async reload_while_waiting({ p, url }) {  // the service finishes the question; 送出 looks for its answer first
    await login(p, url);
    for (const talk of ["new", "the same"]) {  // the second time the same words were already answered in it
      const n = calls().length;
      await p.fill("#question-input", "SLEEP 第四題"); await p.click("#submit-btn"); await sleep(250);
      await p.reload();
      await noteSays(p, "再按「送出」");
      assert.strictEqual((await view(p)).input, "SLEEP 第四題", talk);
      await shot(p, "7-reloaded-while-waiting");
      await sleep(1200);
      await p.click("#submit-btn"); await sleep(50); await settled(p); await sleep(500);
      const v = await view(p);
      assert.deepStrictEqual([v.users.length, v.replies.length, v.input, v.note, calls().length], [talk === "new" ? 1 : 2, talk === "new" ? 1 : 2, "", "", n + 1], talk);
    }
    const n = calls().length;
    await p.fill("#question-input", "SLEEP 第四題"); await p.click("#submit-btn"); await sleep(250);
    await p.goto(url + "/login"); await sleep(1200); await p.goto(url + "/"); await sleep(1000);  // finished before the page is back
    const v = await view(p);
    assert.deepStrictEqual([v.users.length, v.input, v.note, calls().length], [3, "", "", n + 1]);
  },
  async lost_answer_by_retry({ p, front, url }) {  // the same question was answered before in the conversation: only a new answer counts
    await login(p, url);
    await send(p, "SLEEP 第二題");
    await p.fill("#question-input", "SLEEP 第二題"); await p.click("#submit-btn"); await sleep(250);
    await front.down(); await settled(p); await sleep(1000); await front.up();
    await retry(p); await sleep(500);
    let v = await view(p);
    assert.deepStrictEqual([v.users, calls().filter((c) => c.includes("第二題")).length], [["SLEEP 第二題", "SLEEP 第二題"], 2]);
    await front.down();
    await send(p, "SLEEP 第二題");  // this one never reached the service
    await front.up(); await noteSays(p, "可以再問");
    await retry(p); await sleep(500);
    v = await view(p);
    assert.deepStrictEqual([v.users.length, v.replies.length, calls().filter((c) => c.includes("第二題")).length], [3, 3, 3]);
  },
  async login_gone({ p, url, ctx }) {
    await login(p, url);
    await ctx.clearCookies();
    await p.fill("#question-input", "CLAIMS 登入後要在");
    await Promise.all([p.waitForURL("**/login"), p.click("#submit-btn")]);
    await login(p, url);
    assert.strictEqual((await view(p)).input, "CLAIMS 登入後要在");
    await Promise.all([p.waitForURL("**/login"), p.click("#logout")]);
    await p.goto(url + "/");
    assert.strictEqual(new URL(p.url()).pathname, "/login");
  }
};

(async () => {
  const browser = await chromium.launch({ executablePath: SPEC.chrome, headless: true });
  try {
    for (const [name, run] of Object.entries(SPEC.service ? REAL : FAKE)) {
      if (SPEC.only && !SPEC.only.includes(name)) continue;
      const S = SPEC.service ? null : fakeService();
      const front = new Front(S ? S.make : () => net.createServer((a) => {
        const b = net.connect(SPEC.service.port, "127.0.0.1");
        a.pipe(b); b.pipe(a); a.on("error", () => b.destroy()); b.on("error", () => a.destroy());
        a.on("close", () => b.end());
      }));
      await front.up();
      const url = "http://127.0.0.1:" + front.port, ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } }), p = await ctx.newPage();
      const csp = [];
      p.on("console", (m) => { if (/Content Security Policy/.test(m.text())) csp.push(m.text()); });
      p.setDefaultTimeout(15000);
      const out = { name, ok: true };
      try {
        if (S) { await p.goto(url); await sleep(200); }
        out.info = await run({ p, S, front, url, ctx });
        assert.deepStrictEqual(csp, []);
      } catch (e) { out.ok = false; out.why = String(e.message).slice(0, 700); }
      console.log(JSON.stringify(out));
      await ctx.close();
      await front.down().catch(() => {});
    }
  } finally { await browser.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
