#!/usr/bin/env python3
"""The fallback page of a live show, for when the GPU host stops: it plays the replies the host recorded, nothing else.

  python3 eval/sys1/fallback.py RECORDS [--port 8813]      page http://127.0.0.1:8813, this machine only; Ctrl-C ends it

RECORDS: a req-<day>.jsonl, or a folder with some below it (gpu_job/sys1/demo/records-<time>/). They are customers' questions:
never commit them. Standard library only; no login, no model, nothing is written.

The page is the checkout's demo/static/index.html with a banner and the list of recorded questions put in here. Without
/api/session it asks /ask and shows no ticket, feedback or login button. A question that was not recorded gets MISS and
no tag, so that it reads neither as an answer nor as "not understood" (2026-12-21)."""
import argparse
import http.server
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DEXRAG_MVP"] = "3"  # the product list of the service
import asked  # noqa: E402

PAGE = ROOT / "demo" / "static" / "index.html"
MISS = "這是備援頁，這一題沒有錄製；主機恢復後可以直接問"
DAY = timezone(timedelta(hours=8))
INJECT = """<style>
  body { display: flex; flex-direction: column; }
  #fallback-banner { flex: none; position: relative; z-index: 60; padding: .55rem 1.25rem; background: var(--ink); color: #fff; font-size: 1rem; line-height: 1.5; }
  #fallback-banner b { margin-right: .8em; color: var(--teal-light); }
  .app { flex: 1; height: auto; min-height: 0; }
  .evidence, .rail, .scrim { top: var(--fallback-top) !important; }
  .fallback-h { margin: 1.2rem .7rem .4rem; font-size: .95rem; font-weight: 600; color: var(--ink-2); }
  .fallback-q { display: block; width: 100%; padding: .45rem .7rem; border: 0; border-radius: .35rem; background: transparent; text-align: left; line-height: 1.4; }
  .fallback-q:hover { background: #fff; }
  #fallback-start { margin-top: 1rem; }
  #fallback-start .fallback-h { margin-left: 0; font-size: 1rem; }
  #fallback-start .fallback-q { margin-top: .4rem; border: 1px solid var(--teal); }
  #fallback-start .fallback-q:hover { background: var(--tint); }
  @media (min-width: 1101px) { #fallback-start { display: none; } }
  @media (max-width: 1100px) { body:not(.talking) .main-col { align-content: stretch; grid-template-rows: minmax(0, 1fr) auto; } body:not(.talking) .scroller { padding-top: 1.2rem; } }
</style>
<script>
(function () {
  const data = __DATA__, $ = function (id) { return document.getElementById(id); };
  const make = function (tag, cls, text) { const e = document.createElement(tag); e.className = cls; e.textContent = text; return e; };
  const banner = make("div", "", "");
  banner.id = "fallback-banner";
  banner.setAttribute("role", "note");
  banner.append(make("b", "", "備援頁"), "只播放 " + data.days + " 主機錄下的問題與回答，不是即時查詢，也不能轉人工。沒有錄製的題目，主機恢復後可以直接問。");
  document.body.prepend(banner);
  document.title = "備援頁｜" + document.title;
  const place = function () { document.documentElement.style.setProperty("--fallback-top", banner.offsetHeight + "px"); };
  new ResizeObserver(place).observe(banner);
  place();
  function ask(question) {
    if (document.querySelector(".typing")) return;  // one at a time
    if (document.body.classList.contains("side-drawer")) $("side-scrim").click();
    $("question-input").value = question;
    $("question-input").dispatchEvent(new Event("input"));
    $("submit-btn").click();
  }
  function list(target) {
    target.append(make("h2", "fallback-h", "已錄製的問題（" + data.questions.length + "）"));
    data.questions.forEach(function (q) {
      const b = make("button", "fallback-q", q);
      b.type = "button";
      b.addEventListener("click", function () { ask(q); });
      target.append(b);
    });
  }
  list($("side-list"));
  const start = make("div", "", "");
  start.id = "fallback-start";
  list(start);
  $("welcome").append(start);
  $("side-toggle").textContent = "已錄製的問題";
  $("side-toggle").classList.remove("hidden");
})();
</script>
</body>"""


def key(question: str) -> str:
    """The question without case, width, spaces and punctuation. What tells two questions apart stays: a separator between
    two digits (1.5 is not 15) and a sign after a letter or digit or before a number (MB+ is not MB-), but RS-485 is RS485."""
    q = "".join(c for c in unicodedata.normalize("NFKC", question).casefold() if unicodedata.category(c) != "Cf")
    q = re.sub(r"[‐-―−]", "-", q)
    q = re.sub(r"(?<=\d)(?:\s*[^\w.%+]\s*|\s+)(?=\d)", "-", q)  # 09-22, 09 22, 09/22
    out = []
    for m in re.finditer(r".", q, re.S):
        c, a, b = m[0], q[m.start() - 1:m.start()], q[m.end():m.end() + 1]
        word = lambda x: bool(re.match(r"[a-z0-9]", x))
        keep = (c.isalnum() or c in "%°<>=" or c == "." and a.isdigit() and b.isdigit()
                or c in "+-" and (word(a) and not word(b) or b.isdigit() and not (c == "-" and "a" <= a <= "z")))
        out.append(c if keep else "")
    return "".join(out)


def load(path: Path) -> tuple[dict[str, dict], int]:
    """({key: {question, day, reply}}, the number of recorded turns left out). The latest recording of a question counts.
    Left out: a turn that only means something after the one before it."""
    files = [path] if path.is_file() else sorted(path.rglob("req-*.jsonl"))
    recs = [r for f in files for line in f.read_text("utf-8").splitlines() if line.strip()
            for r in [json.loads(line)] if r.get("kind") == "request" and r.get("status") == "ok" and isinstance(r.get("view"), dict)]
    out, before, skipped = {}, {}, 0
    for r in sorted(recs, key=lambda r: r["ts_start"]):
        q, cid, view = r["question"], r.get("conversation_id"), r["view"]
        last, before[cid] = before.get(cid), r.get("question_asked") or q
        if (r.get("state") or {}).get("pending") or last and asked.follow_up(q, last) or view["code"] != 200 or r.get("question_truncated"):
            skipped += 1
            continue
        out.pop(key(q), None)
        out[key(q)] = {"question": q, "day": datetime.fromisoformat(r["ts_start"]).astimezone(DAY).date().isoformat(),
                       "reply": {k: r[k] for k in view["shown"]} | view["body"]}  # as deploy.conversations.shown
    out.pop("", None)
    return out, skipped


def missed(question: str) -> dict:
    return {"status": "desk", "desk": "not_recorded", "lang": "zh", "reply": MISS, "text": MISS, "claims": [], "options": [],
            "question": question, "sections": {"answer": [{"text": MISS, "refs": []}], "notes": [], "sources": [], "next": []}}


def page(recorded: dict[str, dict], html: str) -> str:
    days = sorted({r["day"] for r in recorded.values()})
    data = {"days": days[0] if len(days) == 1 else f"{days[0]} 至 {days[-1]}", "questions": [r["question"] for r in recorded.values()]}
    for needed in ("</body>", 'id="side-list"', 'id="side-toggle"', 'id="side-scrim"', 'id="welcome"', 'id="question-input"', 'id="submit-btn"'):
        if html.count(needed) != 1:
            raise SystemExit(f"fallback: the page has changed ({needed} is there {html.count(needed)} times); fix eval/sys1/fallback.py")
    return html.replace("</body>", INJECT.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")))


def server(recorded: dict[str, dict], port: int, html: str | None = None) -> http.server.ThreadingHTTPServer:
    shown = page(recorded, PAGE.read_text("utf-8") if html is None else html).encode()

    class Handler(http.server.BaseHTTPRequestHandler):
        def send(self, code: int, body: bytes, kind: str = "application/json"):
            self.send_response(code)
            for k, v in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def local(self) -> bool:  # not through another site's name for this address
            return (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

        def do_GET(self):
            if self.path.split("?")[0] == "/" and self.local():
                self.send(200, shown, "text/html")
            else:
                self.send(404, b'{"error": "not found"}')

        def do_POST(self):
            body = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 65536))
            if self.path != "/ask" or not self.local():
                return self.send(404, b'{"error": "not found"}')
            try:
                question = json.loads(body)["question"]
                got = recorded.get(key(question))
            except (ValueError, KeyError, TypeError):
                return self.send(400, b'{"error": "bad json"}')
            self.send(200, json.dumps(got["reply"] if got else missed(question), ensure_ascii=False).encode())

        def log_message(self, *a):
            pass

    return http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> int:
    ap = argparse.ArgumentParser(description="備援頁：只播放錄下的問題與回答")
    ap.add_argument("records", type=Path, help="req-<day>.jsonl, or a folder with some below it")
    ap.add_argument("--port", type=int, default=8813)
    a = ap.parse_args()
    if not a.records.exists():
        raise SystemExit(f"fallback: {a.records} does not exist")
    recorded, skipped = load(a.records)
    if not recorded:
        raise SystemExit(f"fallback: no recorded reply in {a.records} (only records of the service desk keep the reply as shown)")
    srv = server(recorded, a.port)
    print(f"備援頁 http://127.0.0.1:{srv.server_address[1]}　已錄製 {len(recorded)} 題，另有 {skipped} 題接續上一題、不能單獨播放。Ctrl-C 結束。", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
