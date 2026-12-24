"""Asks the real model of the host for typing errors, one short call a question, and writes each reply at once. Standard library only.
usage: und_real.py in.jsonl out.jsonl prompt.txt [url] ; the same command goes on where it stopped."""
import concurrent.futures as cf, json, os, sys, threading, time, urllib.request
IN, OUT, PROMPT = sys.argv[1:4]; URL = (sys.argv[4] if len(sys.argv) > 4 else "http://127.0.0.1:8000").rstrip("/")
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["words"], "properties": {"words": {"type": "array", "maxItems": 4, "items": {
    "type": "object", "additionalProperties": False, "required": ["typed", "means"], "properties": {"typed": {"type": "string"}, "means": {"type": "string"}}}}}}
SYSTEM = open(PROMPT, encoding="utf-8").read(); LOCK = threading.Lock()
MODEL = json.load(urllib.request.urlopen(URL + "/v1/models", timeout=20))["data"][0]["id"]
done = {json.loads(l)["key"] for l in open(OUT, encoding="utf-8")} if os.path.exists(OUT) else set()
def ask(q):
    t0 = time.perf_counter(); said = error = None
    body = {"model": MODEL, "temperature": 0, "seed": 0, "max_tokens": 200, "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q["question"]}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "claims", "schema": SCHEMA}}}
    try:
        r = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        said = json.load(urllib.request.urlopen(r, timeout=60))["choices"][0]["message"]["content"]
    except Exception as e: error = type(e).__name__
    if error is None:
        with LOCK, open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps({**q, "said": said, "s": round(time.perf_counter() - t0, 3)}, ensure_ascii=False) + "\n")
    return error
rows = [q for l in open(IN, encoding="utf-8") if (q := json.loads(l))["key"] not in done]
with cf.ThreadPoolExecutor(4) as ex: errs = [e for e in ex.map(ask, rows) if e]
print("asked", len(rows), "errors", len(errs), errs[:3], "model", MODEL)
