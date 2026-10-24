Reviewer: Sonnet 5.5 (high) subagent, 2026-10-25. Static read of the cached remote code of gte-rr (Alibaba-NLP/new-impl) and jina-rr. Text verbatim.

SECURITY REVIEW OF REMOTE CODE FOR THE RERANK STAGE (spec item 1, "Pinning")

Method: I read every .py file below in full from the HF cache (/home/ben/.cache/huggingface/hub). I also grepped all of them for network, process, dynamic-code, I/O, environment and obfuscation keywords. Nothing was run, imported or written. I read the installed transformers 5.20.2 source in /data/Dexmart/rag/.venv only to check compatibility. All of this is static reading; compatibility conclusions are from source inspection, not execution.

SUMMARY
- Neither model's code does anything malicious or suspicious. I found no network access, no subprocess/exec/eval/compile, no pickle or torch.load in the code, no file writes, no environment reads and no telemetry.
- Neither model is likely to load as-is on transformers 5.20.2 (details in each section).
  - jina-rr fails at import time: einops is not installed, and one import no longer exists in transformers 5.20.2.
  - gte-rr should import but fail at the first forward call: it uses a transformers helper that was removed.
- The spec says a model that cannot be loaded in one retry at the pinned versions is skipped and reported. Both currently fall under that rule unless the operator accepts a shim or patch.

Cache state: each model has exactly one snapshot, and refs/main in the cache equals that snapshot sha. No jinaai flash-implementation repo (jina-bert-flash-implementation or xlm-roberta-flash-implementation) is referenced or present in the cache.

=== 1. gte-rr: Alibaba-NLP/gte-multilingual-reranker-base ===

Snapshots
- Model repo: 8215cf04918ba6f7b6a62bb44238ce2953d8831c. It contains no .py files, only config, tokenizer files and model.safetensors.
- Code repo (Alibaba-NLP/new-impl): 40ced75c3017eb27626c9d4ea981bde21a2662f4. It is in the cache.

auto_map in config.json
- Every entry is "Alibaba-NLP/new-impl--configuration.NewConfig" or "Alibaba-NLP/new-impl--modeling.New*". All code therefore comes from the other repo, new-impl, never from the model repo.
- For this model, code_revision should be 40ced75…, the new-impl sha.
- Loading offline works only through the cache layout, and only if that repo's refs/main exists (it does, and equals the snapshot sha). Alternatively, rewrite auto_map to a local path. A rewrite changes config.json, so hash it and note it.
- transformers will copy the code into ~/.cache/huggingface/modules/transformers_modules/. That directory does not exist yet. The copy is a write done by transformers, not by the model code. The sha256 should be checked against the copy that is actually executed.

Files reviewed (new-impl, 40ced75…) with sha256
- configuration.py, 145 lines. sha256 3411088045ffb8a9a0aa9936eae275896b39983a2ee5b08f091b44e6289e4fe4
- modeling.py, 1418 lines. sha256 374670b416fcc82f081c9cd28b5fd61c2bd91bbe18eb4798fcc48a81f9c250a0
- README.md, README_zh.md and .gitattributes are not code and were not reviewed.

Findings
- Network: none. The only imports are math, dataclasses, typing, torch and transformers (modeling.py:18-37, configuration.py:17-18). There are no hub calls.
- subprocess / os.system / exec / eval / compile / dynamic imports: none. The only getattr is a fixed-name projection lookup at modeling.py:476.
- pickle / torch.load: none in the code. The weights are model.safetensors only; there is no .bin.
- File writes and environment reads: none.
- Telemetry: none.
- Import-time execution: class and function definitions only. The only module-level statements are:
  - the optional xformers import (modeling.py:39-42);
  - `index_first_axis` / `index_put_first_axis = ….apply` (modeling.py:91, 140);
  - the `LAYER_NORM` dict (modeling.py:271);
  - `NEW_ATTENTION_CLASSES` (modeling.py:590).
- Benign runtime side effects, all in memory only:
  - modeling.py:377-379 and 205-206/243-251 register buffers.
  - modeling.py:403 runs `token_type_ids.mul_(0)`, which mutates a caller-supplied token_type_ids tensor in place. This is harmless, since type_vocab_size is 1 and the XLM-R tokenizer normally returns no token_type_ids.
  - The only warnings are at modeling.py:639 and 930.
- xformers / flash-attn / triton:
  - Only xformers is used, and it is optional. It is imported inside try/except at modeling.py:39-42 and used at 453-455, 494-507 and 912-920, but only if `use_memory_efficient_attention` is true.
  - config.json sets `use_memory_efficient_attention: false` and `unpad_inputs: false`, so the plain eager/SDPA path is used.
  - xformers is not installed in the venv, and nothing needs it.
  - There is no flash-attn or triton dependency at all.
  - Do not pass `use_memory_efficient_attention=True` or `unpad_inputs=True`: both would need xformers. unpad_inputs=True only matters together with it.
- Compatibility with transformers 5.20.2 (obvious breakage only):
  - Likely hard failure at the first forward call. modeling.py:917 calls `self.get_extended_attention_mask(...)`. A grep of the whole installed transformers package finds no definition of `get_extended_attention_mask` or `invert_attention_mask`; they were removed with the old ModuleUtilsMixin. On every forward this raises AttributeError unless a shim is added.
  - Possible issue, not confirmed. In 5.x, `config.rope_scaling` is a property alias for `rope_parameters` (configuration_utils.py:712-717), so configuration.py:138 stores the dict {"factor": 8.0, "type": "ntk"} as rope_parameters. modeling.py:318-324 still reads ["factor"] and ["type"], so it probably works, but the non-standard "ntk" type might trip rope validation. I did not verify this.
  - Deprecation warnings only, not failures: `config.use_return_dict` (used from modeling.py:878) and `config._attn_implementation` (modeling.py:634).
  - `_tied_weights_keys` is a list at modeling.py:991, but only in NewForMaskedLM, which is not loaded for a reranker.

Verdict: safe to run offline: yes with conditions (security only). Functionally it will not run as-is on 5.20.2 because of `get_extended_attention_mask`.
Conditions:
1. HF_HUB_OFFLINE=1, with model revision 8215cf0… and code_revision 40ced75….
2. The sha256 values above go into meta.json.
3. Leave `use_memory_efficient_attention` and `unpad_inputs` false.
4. If the operator wants this model despite the AttributeError, the workaround must be added outside the reviewed files, for example a shim before load. Patching the reviewed files would invalidate the pins.

=== 2. jina-rr: jinaai/jina-reranker-v2-base-multilingual ===

Snapshot: 9cfeff2df7d40d1b78e75e5e9cebec92a99813c9 (the only one).

auto_map in config.json
- AutoConfig → "configuration_xlm_roberta.XLMRobertaFlashConfig".
- AutoModel → "modeling_xlm_roberta.XLMRobertaModel".
- AutoModelForSequenceClassification → "modeling_xlm_roberta.XLMRobertaForSequenceClassification".
- None of the entries has a "repo--" prefix, so all code is in this same repo and no other repo is pulled.
- code_revision should be 9cfeff2….
- The tokenizer_config.json has tokenizer_class "XLMRobertaTokenizer" and no auto_map, so there is no remote tokenizer code.

Files reviewed (all in the snapshot dir) with sha256
- modeling_xlm_roberta.py, 1119 lines: 7ed2106d74c6f5f97df0dd91a7859dde2786eb12c6152efe86191827fc48282c
- mha.py, 662 lines: e36454af5fef7d10c1e05b639474d974f33920e3476f26d72f01694f31e66e1c
- block.py, 470 lines: 184470bf2871b30118b8625d051b9d62c4e4263217c8fb2743e97cf9f01989e3
- xlm_padding.py, 217 lines: ba87729414947b1ad67c267b5949eaa991728530fdd553279c907f9bd0a799d0
- mlp.py, 193 lines: c026f787cb16118237d3d060e0711795960d98b61fb77783e06424605bc74238
- stochastic_depth.py, 97 lines: 60458e6c05fbffd2c6ab6619e21a84f7a9bf41cc1fde9fcb8b31d2a1d6ff926e. Nothing imports this file (block.py defines its own copy), so it would not be loaded.
- embedding.py, 62 lines: 321d10722fa6eb59ab65a5e4a2b453e92d19b71b9ac280ab0cce16a53862f22f
- configuration_xlm_roberta.py, 69 lines: d107ec206af5ff360a659e69332aeea072e1a67929b4d6bbf08c629d43cc1656
- Not reviewed, because they are not code: README.md, .gitignore, .gitattributes.

Findings
- Network:
  - The model code has no direct network calls.
  - There is one indirect hub path: `AutoTokenizer.from_pretrained(self.name_or_path, trust_remote_code=True)` at modeling_xlm_roberta.py:482 (inside `encode`), 918 (inside `compute_score`) and 982 (inside `rerank`).
  - These run only if one of those three methods is called. If you use your own tokenizer and a plain `forward`, they never run.
  - If they do run, it is a hub or cache lookup, and it is local-only under HF_HUB_OFFLINE=1.
  - `trust_remote_code=True` there is harmless here, because the tokenizer has no auto_map.
  - Recommendation: do not call these methods; use a separately loaded tokenizer and `forward`. Note that `compute_score` and `rerank` also apply a sigmoid, unlike raw logits.
- subprocess / os.system / exec / eval / compile / `__import__`: none. `importlib.util.find_spec("flash_attn")` at modeling_xlm_roberta.py:78 only checks whether a module exists.
- pickle / torch.load / file writes: none in the code.
- Environment reads and telemetry: none. There are no `os`, `sys` or `environ` uses, and no non-ASCII or encoded blobs.
- Dynamic imports of further remote code: none, apart from the tokenizer loads above.
- Import-time execution: only try/except-guarded optional imports (flash_attn in mha.py:11-27, mlp.py:12-25, block.py:18-21, modeling_xlm_roberta.py:48-62, and tqdm at modeling_xlm_roberta.py:64-67). `torch.fx.wrap("stochastic_depth")` at block.py:61 (and stochastic_depth.py:79) registers a function in torch.fx's wrap list, which is harmless. `from torch.distributed import ProcessGroup` (mlp.py:9) is just an import.
- Weights: the snapshot has both model.safetensors and pytorch_model.bin. The .bin is a pickle. transformers prefers safetensors, but load with `use_safetensors=True` to rule out the pickle. The onnx/ files are unused.
- flash-attn / triton:
  - config.json has `use_flash_attn: true`.
  - `get_use_flash_attn` (modeling_xlm_roberta.py:73-83) returns False if the config flag is false, or if CUDA is unavailable, or if flash_attn is not found.
  - The venv is a CPU-only torch build (2.14.1+cpu), and flash_attn, triton and xformers are not installed, so flash is already off.
  - To make it explicit, call `from_pretrained(..., use_flash_attn=False)`. The config class accepts it (configuration_xlm_roberta.py:31, 62). This is the README's own advice (README lines 121-123).
  - With flash off, attention is the pure-PyTorch `SelfAttention` (mha.py:201-250).
  - Triton is only needed if the config sets `fused_dropout_add_ln` (default False; checks at block.py:140/375 and modeling_xlm_roberta.py:313/406). It is not set in config.json.
  - Inference-cache code that references an undefined `self.rotary_emb_dim` (mha.py:600, 647) is unreachable without `inference_params`.
- Compatibility with transformers 5.20.2 (obvious breakage only):
  - HARD FAILURE 1: `einops` is imported at the top level of embedding.py:8, mha.py:9, xlm_padding.py:8 and modeling_xlm_roberta.py:23. einops is not installed in /data/Dexmart/rag/.venv (checked). transformers' import check will refuse to load the code. Adding it means a new dependency in requirements-embed.txt, which the spec requires you to list.
  - HARD FAILURE 2: embedding.py:11 does `from transformers.models.xlm_roberta.modeling_xlm_roberta import create_position_ids_from_input_ids`. In 5.20.2 that function exists only as a @staticmethod of XLMRobertaEmbeddings (modeling_xlm_roberta.py:141-142), not at module level, so this raises ImportError. It cannot be fixed without patching the reviewed code or monkeypatching the transformers module before load.
  - These do exist in 5.20.2: `XLMRobertaLMHead`, `BaseModelOutputWithPoolingAndCrossAttentions` and `BertForPreTrainingOutput` (modeling_xlm_roberta.py:27, 29-32).
  - Old-style `_set_gradient_checkpointing(module, value)` (modeling_xlm_roberta.py:381) is still handled, and the `torch_dtype` kwarg injected at modeling_xlm_roberta.py:391-393 is handled by a backward-compatibility path in transformers 5.x (modeling_utils.py:1401). `config.use_return_dict` is a deprecated alias that only warns.

Verdict: safe to run offline: yes with conditions (security only). It cannot load on this environment today, because of the einops and `create_position_ids_from_input_ids` failures above.
Conditions:
1. HF_HUB_OFFLINE=1, with revision and code_revision both 9cfeff2….
2. `use_flash_attn=False` and `use_safetensors=True`.
3. Do not call `encode`, `compute_score` or `rerank`; use `forward` with your own tokenizer.
4. Record the sha256 values above in meta.json.
5. If the operator wants jina-rr, two things are needed: einops added to requirements-embed.txt, and a transformers-side shim for `create_position_ids_from_input_ids`. Otherwise, apply the spec's rule and skip it.
