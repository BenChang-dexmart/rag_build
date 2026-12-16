#!/usr/bin/env python3
"""GPU run 3 fail-fast (PM 2026-12-16 round 3): one fact request with the C schema (mvp4.fact_schema(), the anyOf of
the row form and the quote form) to the served vLLM before the 729 rows. Exit 0 when the server answers and the reply
parses against that schema; exit 1 (and one line saying why) when the HTTP call fails or the reply does not parse, so
gpu_flow1.sh refuses the session and its finish trap writes DONE and shuts the host down.

  DEXRAG_MVP=3 DEXRAG_ROWNUM=1 python3 eval/run3/probe.py --url http://127.0.0.1:8000 --model REPO [--out FILE]

The request is built as demo/server.py call_llm builds a fact request with DEXRAG_ROWNUM=1 (mvp4.messages with rows,
response_format json_schema, temperature 0, seed 0, the model's chat template kwargs). --out keeps the raw reply."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEXRAG_MVP", "3")

QUESTION = "DEV D 版 SW2-1 ON、SW2-2 OFF 時軸 1 的 ID？"
PASSAGE_TEXT = "SW2 通訊 ID 設定 (D 版以後)"  # dev-ss: a table passage, so the prompt carries row tags


def valid(x, s: dict) -> bool:
    """x against the subset of JSON Schema mvp4.fact_schema uses (type, enum, properties, required,
    additionalProperties false, items, maxItems, anyOf); the host venv need not have jsonschema."""
    if "anyOf" in s:
        return any(valid(x, a) for a in s["anyOf"])
    if "enum" in s and x not in s["enum"]:
        return False
    t = s.get("type")
    if t == "object":
        props = s.get("properties", {})
        return (isinstance(x, dict) and all(k in x for k in s.get("required", []))
                and not (s.get("additionalProperties") is False and set(x) - set(props))
                and all(valid(v, props[k]) for k, v in x.items() if k in props))
    if t == "array":
        return (isinstance(x, list) and len(x) <= s.get("maxItems", len(x))
                and all(valid(v, s["items"]) for v in x))
    if t == "string":
        return isinstance(x, str)
    if t == "integer":
        return isinstance(x, int) and not isinstance(x, bool)
    return t is None


def request(model: str) -> tuple[dict, dict]:
    """(the payload, the schema it carries)."""
    import llm1_host
    import mvp4
    import retrieve
    if not mvp4.rownum_on():
        raise SystemExit("probe: DEXRAG_ROWNUM=1 is required (the request must carry the C schema)")
    schema = mvp4.fact_schema()
    passage = next(c for c in retrieve.load_chunks() if c["doc_id"] == "dev-ss" and PASSAGE_TEXT in c["text"])
    name = os.environ.get("DEMO_MODEL_NAME") or "qwen3.6-27b"
    template = llm1_host.MODELS.get(name, {}).get("template", {"enable_thinking": False})
    payload = {"model": model, "messages": mvp4.messages(QUESTION, [passage], rows=True), "temperature": 0, "seed": 0,
               "max_tokens": mvp4.MAX_TOKENS,
               "response_format": {"type": "json_schema", "json_schema": {"name": "claims", "schema": schema}},
               "chat_template_kwargs": template}
    return payload, schema


def probe(url: str, model: str, out: Path | None = None, timeout: float = 300) -> str | None:
    """None when the served model answers within the schema, else why not."""
    payload, schema = request(model)
    req = urllib.request.Request(f"{url.rstrip('/')}/v1/chat/completions", data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}"
    except (urllib.error.URLError, OSError) as e:
        return f"request failed: {e}"
    if out:
        out.write_text(body, "utf-8")
    try:
        text = json.loads(body)["choices"][0]["message"]["content"]
        reply = json.loads(text)
    except (ValueError, KeyError, IndexError, TypeError) as e:
        return f"the reply is not a chat completion holding JSON ({type(e).__name__}): {body[:500]}"
    if not valid(reply, schema):
        return f"the reply does not parse against fact_schema(): {text[:500]}"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    why = probe(a.url, a.model, a.out)
    if why:
        print(f"run3 probe FAILED: {why}", file=sys.stderr)
        return 1
    print("run3 probe ok: one fact request with the C schema (anyOf) answered within it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
