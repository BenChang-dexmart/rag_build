"""Asks the running demo a few chats as the page does (login, then /api/ask with the conversation and the waiting state). Prints replies; no password is printed."""
import http.cookiejar, json, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, "C:/data/Dexmart/rag")
from deploy import load
URL, LOGIN, WHO, OUT = sys.argv[1], Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
lines = [x.split(": ", 1) for x in LOGIN.read_text(encoding="utf-8").splitlines() if ": " in x]
pw = {lines[i][1]: lines[i + 1][1] for i in range(len(lines) - 1) if lines[i][0] == "帳號" and lines[i + 1][0] == "密碼"}
c = load.Client(URL, None, timeout=240)
jar = http.cookiejar.CookieJar(http.cookiejar.DefaultCookiePolicy(secure_protocols=("http", "https")))
c.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar))
load.login(c, WHO, pw[WHO])
CHATS = json.loads(Path(sys.argv[5]).read_text(encoding="utf-8"))
rows = []
for name, turns in CHATS:
    more = {}
    for q in turns:
        t = time.time(); r = c.post("/api/ask", json={"question": q} | more); s = round(time.time() - t, 1)
        try: b = r.json()
        except ValueError: b = {}
        state = b.get("state") if isinstance(b.get("state"), dict) else {}
        more = {k: v for k, v in (("conversation_id", b.get("conversation_id")), ("state", state if state.get("pending") else None)) if v}
        reply = " ".join(str(b.get("reply") or b.get("message") or "").split())
        rows.append({"chat": name, "q": q, "http": r.status_code, "s": s, "status": b.get("status"), "options": b.get("options"), "state": state, "reply": reply})
        print(f"[{name}] {q}\n   {r.status_code} {s}s status={b.get('status')} options={b.get('options')} waiting={bool(state.get('pending'))}\n   {reply[:260]}", flush=True)
OUT.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8", newline="\n")
