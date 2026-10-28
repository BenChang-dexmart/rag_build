# LLM-1 candidate models (MILESTONES LLM-1 item 9)

Checked 2026-10-28 on the official Hugging Face model pages and API (`/api/models/<repo>`, `/tree/main`), plus PyPI and vLLM v0.32.0 source. Sizes are the sums of the `.safetensors` file sizes in decimal GB. The pinned values are in `llm1_host.MODELS`. Every weight file's LFS sha256 is written to the meta json on the host (freeze part 1).

| Name in `llm1_host.MODELS` | Official instruction repo | Licence | Gated | Params | Quantised repo used (revision) | Format | Download | BF16 repo size |
|---|---|---|---|---|---|---|---|---|
| `qwen3-14b` | [Qwen/Qwen3-14B](https://huggingface.co/Qwen/Qwen3-14B) | apache-2.0 | no | 14.77B dense | [Qwen/Qwen3-14B-FP8](https://huggingface.co/Qwen/Qwen3-14B-FP8) (`9a283b4a5efbc09ce247e0ae5b02b744739e525a`) | FP8 E4M3, official | 16.33 GB | 29.54 GB |
| `qwen3.6-27b` | [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B) | apache-2.0 | no | 27.78B dense (48 Gated-DeltaNet + 16 full-attention layers; vision tower included) | [Qwen/Qwen3.6-27B-FP8](https://huggingface.co/Qwen/Qwen3.6-27B-FP8) (`e89b16ebf1988b3d6befa7de50abc2d76f26eb09`) | FP8, official | 30.87 GB | 55.56 GB |
| `gemma4-26b-moe` | [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it) | apache-2.0 ([licence page](https://ai.google.dev/gemma/docs/gemma_4_license)) | no | 25.2B total, 3.8B active (MoE, 128 experts, 8 active + 1 shared) | [RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic](https://huggingface.co/RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic) (`ed35d7abe5d940da41b4ff06eb482feb0be8cb44`) | FP8-dynamic (weights per channel, activations per token), RedHatAI, validated on vLLM | 28.64 GB | 51.61 GB |

Total download with an empty HF cache: 75.8 GB.

## How each candidate matches the item-9 names

- **"Qwen3 14B class."** No Qwen 3.5 or 3.6 model of about 14B exists. The Qwen3.5 sizes are 0.8, 2, 4, 9, 27, 35-A3B, 122-A10B and 397-A17B; the Qwen3.6 sizes are 27 and 35-A3B. `Qwen/Qwen3-14B` is a single hybrid model with no separate Instruct repo. Thinking is turned off with the chat-template switch `enable_thinking=False`, which is a hard switch: no `<think>` block is produced. The official 4-bit [Qwen/Qwen3-14B-AWQ](https://huggingface.co/Qwen/Qwen3-14B-AWQ) (9.98 GB) also exists. FP8 is used because item 9 says "8-bit where it fits".
- **"Qwen 3.6-27B class."** This model exists as named, `Qwen/Qwen3.6-27B`. It thinks by default, and thinking is turned off with `enable_thinking=False`. Qwen publishes no 4-bit build of 3.6-27B. The official [Qwen/Qwen3.5-27B-GPTQ-Int4](https://huggingface.co/Qwen/Qwen3.5-27B-GPTQ-Int4) is 30.24 GB, so it saves nothing. The vLLM recipe on the card asks for `vllm>=0.19.0`.
- **"Gemma 4 26B MoE class (about 4B active)."** This is `google/gemma-4-26B-A4B-it`. The repo id has capital letters; the lowercase id does not resolve. Gemma 4 is released under Apache 2.0, not the older Gemma terms, so it is not flagged. Google publishes no FP8 or AWQ build for the 26B, so the FP8 build used here is RedHatAI's. Thinking is off when `<|think|>` is not in the system prompt; `enable_thinking=False` is passed anyway. **Caveat from the card:** with thinking off, the 26B model still emits an empty thought channel before the answer. Constrained JSON decoding should stop that from happening. The first id phase shows whether it does: a parse failure counts under item (g).

## Fit on the L40S 48 GB next to the T48 models (12.2 GB tier cost)

The KV figures below are estimated from `config.json` (2 × layers × KV heads × head_dim × 2 bytes). They were not measured; the latency run measures the real values.

| Model | Weights | KV per 10k-token sequence (estimate) | Fits the latency pool (`gpu_memory_utilization` 0.77 of about 45 GiB, about 34.6 GiB; requests mode 0.90) |
|---|---|---|---|
| qwen3-14b FP8 | 16.3 GB | about 1.6 GB | yes, easily |
| qwen3.6-27b FP8 | 30.9 GB | about 0.7 GB, plus a fixed linear-attention state per sequence | **marginal** (about 33–34 GB with activations). If it does not fit, lower `--max-len` (the vision tower is skipped with `language_model_only`) |
| gemma4-26b-moe FP8 | 28.6 GB | under 0.5 GB (sliding window, 2 global KV heads) | yes, tight (about 30–31 GB) |

## Runtime: vLLM 0.32.0

vLLM 0.32.0 is the latest stable release on [PyPI](https://pypi.org/project/vllm/), dated 2026-10-18.

- **Architectures.** All three are listed in [supported_models](https://raw.githubusercontent.com/vllm-project/vllm/v0.32.0/docs/models/supported_models.md): `Qwen3ForCausalLM`, `Qwen3_5ForConditionalGeneration` and `Gemma4ForConditionalGeneration`.
- **Determinism and output settings.**
  - JSON-schema constrained decoding: `SamplingParams(structured_outputs=StructuredOutputsParams(json=schema))`. `GuidedDecodingParams` no longer exists in this version ([sampling_params.py](https://raw.githubusercontent.com/vllm-project/vllm/v0.32.0/vllm/sampling_params.py)).
  - Per-request `seed`, with `temperature=0`.
  - Thinking off through `LLM.chat(..., chat_template_kwargs={"enable_thinking": False})`.
  - `generation_config="vllm"`, so the cards' sampling defaults (temperature 0.6–1.0, top_k 20/64) are ignored.
- **One process.** `VLLM_ENABLE_V1_MULTIPROCESSING=0` keeps the engine in-process, which item 8 needs.
- **Memory.** `gpu_memory_utilization` is a share of total memory. vLLM refuses to start if free memory is less than util × total ([gpu_worker.py](https://raw.githubusercontent.com/vllm-project/vllm/v0.32.0/vllm/v1/worker/gpu_worker.py)). The latency mode therefore loads the LLM first and the T48 models after it.
- **Separate venv.** vLLM 0.32.0 pins `torch==2.13.0` and `transformers>=5.16.1,<5.20.0` ([requirements/cuda.txt](https://raw.githubusercontent.com/vllm-project/vllm/v0.32.0/requirements/cuda.txt)), and its default wheel is CUDA 13.0. No released vLLM is built on torch 2.14.x. Installing it into `.venv-gpu` (torch 2.14.1+cu126, transformers 5.20.2) would replace the versions behind every stored GPU rerank score. It therefore goes into its own `.venv-llm`.
