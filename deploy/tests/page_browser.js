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
    ready: () => ({ body: { ready: true } }), conv: () => ({ code: 404, body: { error: "not found" } }), list: () => ({ body: { items: [], next: null } }) };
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
      else a = { code: 404, body: { error: "not found" } };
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
    await send(p, "表格");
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
