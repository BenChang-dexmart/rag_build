# DEMO-1 developer brief (for the Gemini agent)

You build the DEMO-1 stage of the Dexmart customer-support RAG. The spec is in `docs/MILESTONES.md`, section
"## DEMO-1". Read that section first, then this brief. The spec wins on any conflict. Read `CLAUDE.md` in this
directory too.

## Hard rules

- Never read anything under `/data/*-sealed/` or any file whose name contains `holdout` or `sealed`. Those are sealed
  test questions.
- Do not edit `mvp4.py`, `retrieve.py`, `mvp3_gpu.py`, `embed.py`, `gpu.py`, `llm1_host.py`, `mvp4_prompts/` or
  `deploy/`. Import from them. If you need a change there, stop and write the request in `demo/NOTES.md`.
- New files only under `demo/`, plus `gpu_demo.sh` at the repository root.
- Do not run `git commit`, `git push` or `git add`. Do not install system packages.
- Do not download models on this laptop. There is no CUDA GPU here, only CPU.
- Use only libraries already importable in the existing Python (`python3`) here: stdlib, torch, transformers,
  huggingface_hub. Use the stdlib HTTP server (`http.server.ThreadingHTTPServer`), with one lock around the model
  calls, and `urllib.request` for the LLM endpoint. No FastAPI, no new pip packages.

## The answer path (reuse it, do not rewrite it)

Run everything with `DEXRAG_MVP=3` in the environment. Batch version of the same path:

- `mvp3_gpu.t48_lanes()` gives the stored-score T48 path.
- `mvp4.retrieved()` gives the top-10 chunks per question.
- `mvp4.requests()` turns them into chunk ids and messages: `widen`, then `exact`, then `messages`.
- `mvp4.answer(q, out, chunks)` checks the claims and renders the reply.

The live version of the T48 path already exists in `llm1_host.latency()`:

- `m3_live()` encodes with bge-m3: a dense vector plus fp16 colbert vectors.
- Colbert MaxSim runs over all chunk vectors on the device.
- `retrieve.Dense` gets a live query vector; `retrieve.Scored` gets live colbert scores per question.
- `retrieve.Fused` merges the lanes, then `retrieve.Reranked` reranks with `gpu.scorer("mxbai-rr-large", device)`, top 50.

That function was written for an older index, so take the pattern, not the config:

- Use `retrieve.load_chunks()`, `retrieve.DEFAULT` switches and `mvp3_gpu.RR` / `mvp3_gpu.N`, as `mvp3_gpu.t48_lanes` does.
- No Gate.
- Product route: the rule analyzer (`retrieve.Analyzer(retrieve.DEFAULT).route(question)`), as `mvp4.routes` does when
  `DEXRAG_ROUTE=rule`. An empty route returns `mvp4.answer(q, None, None)`, which gives the clarify reply.

For each question:

1. Take the top 10 reranked chunk ids, then apply `mvp4.widen`.
2. Prepend `mvp4.exact(question, route, ids, by_id)`.
3. Build `chunks = [mvp4.passage(c, by_id) for c in ids]` and `messages = mvp4.messages(question, chunks)`.
4. Call the LLM.
5. Pass the result to `mvp4.answer({"id": "live", "question": question}, {"text": llm_text}, chunks)`.

Use the claims it returns (each has `cite` = [doc_id, page_a, page_b] and `quote`) for the citation list. Manual titles
come from `mvp4.titles()`.

## The LLM call

POST `{DEMO_LLM_URL}/v1/chat/completions` with this body:

```
{"model": DEMO_LLM_MODEL, "messages": messages, "temperature": 0, "seed": 0, "max_tokens": 2000,
 "response_format": {"type": "json_schema", "json_schema": {"name": "claims", "schema": mvp4.SCHEMA}},
 "chat_template_kwargs": <llm1_host.MODELS[name]["template"]>}
```

`llm_text` is `choices[0].message.content`.

Replay mode is for the parity check and the laptop smoke test:

- `--replay gpu_job/mvp4_out/qwen3.6-27b.jsonl`.
- Return the stored `text` for key `qwen3.6-27b|<dev id>|k10`.
- When the live question is not a dev question, or the key is missing, return `{"status":"insufficient","claims":[],"answer_type":"concise"}`.

## Files to write

- **`demo/server.py`**:
  - CLI: `--host 127.0.0.1 --port 8800 --device cuda|cpu --replay FILE`.
  - Env: `DEMO_LLM_URL`, `DEMO_LLM_MODEL`, `DEMO_MODEL_NAME` (the `llm1_host.MODELS` key, for the chat template kwargs).
  - Load everything at start, and print `ready` with the load seconds.
  - Routes:
    - `GET /` serves the page.
    - `GET /questions` serves `demo/questions.json` (`[]` if missing).
    - `POST /ask {"question": str}` returns `{status, reply, claims: [{text, title, doc_id, pages, quote}], timings: {retrieval_s, llm_s, total_s}, model}`.
  - Question length limit: 500 characters.
- **`demo/static/index.html`**:
  - One self-contained page, with no CDN and no external fonts.
  - Traditional Chinese labels.
  - The reply text keeps its line breaks.
  - Cited manual title and pages per claim; the quote folded under `<details>`.
  - A status badge (回答 / 請客戶補充型號 / 手冊查無).
  - Timings and the model name.
  - Clickable prepared questions.
  - Clean, readable on a projector: large font, high contrast.
- **`demo/parity.py`**: spec item 5. Prints counts and differing ids only. Writes `demo/parity_result.json`.
- **`gpu_demo.sh <model name> [tier GB]`**:
  - Start `vllm serve <repo> --revision <rev> --port 8000 --max-model-len 24576 --gpu-memory-utilization <u>`, plus
    `--language-model-only` when that engine flag is set, using `.venv-llm/bin/vllm`.
  - u is `llm1_host.tier_util(tier, total)` when a tier is given, else 0.55, which leaves room for bge-m3 and mxbai.
  - Wait for `/v1/models` to answer.
  - Then start `demo/server.py` with `.venv-llm/bin/python`, which also has torch and transformers.
  - Run it from the unpacked job directory, as `gpu_mvp4.sh` does.
- **`demo/test_demo.py`** (stdlib unittest, CPU, no network):
  - The replay LLM.
  - `/ask` on one dev PASS question returns the same reply as run12.
  - A question with no product returns clarify.
  - An over-long question is refused.
  - Use a tiny fake encoder and scorer if real models are too slow, but keep one test that runs the real path when
    `DEMO_REAL=1`.
- **`demo/README.md`**: how to run on the laptop (smoke) and on the GPU host, in Traditional Chinese, short.

## Done means

- `python3 -m unittest demo.test_demo` passes.
- The laptop smoke run works: `DEXRAG_MVP=3 python3 demo/server.py --device cpu --replay gpu_job/mvp4_out/qwen3.6-27b.jsonl`.
  Two curl calls return JSON: one dev question and one question with no product.
- Finish with a short report in `demo/NOTES.md`:
  - files written;
  - commands run and their results;
  - CPU load time;
  - anything you could not do.
