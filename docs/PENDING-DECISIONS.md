- Rerank: gte-rr needs a shim for transformers 5.20.2 (`get_extended_attention_mask` removed); added in embed.py outside the reviewed remote code (one retry, spec item 1). jina-rr skipped: einops missing and a moved transformers import; reference-only and non-commercial anyway. Code review: reviews/2026-10-25-Rerank-code-review.md.
- Benchmark-4: 64 of 186 drafted questions shared an evidence string with v2 dev (product documents are nearly fully covered by dev); same-fact pass replaces or drops them, shortfall accepted outside the Gate categories.
- Benchmark-4: ambiguous ended 19 of 30 planned (37 % short) after the one allowed top-up (H12); unsupported 55 of 45. Gate's ambiguous -> CLARIFY on v3 is measured on n = 19 (wide Wilson interval). Option: a second top-up batch after acceptance.
- Benchmark-4 sealing slips: two agent reports named the topics (not answers) of 6 holdout ids; recorded in reviews/2026-10-25-Benchmark4-agent-log.md.
- Gate: spec item 1 says "no fit -> UNAVAILABLE / NO_FIT", item 6 says "not adopted -> result['gate'] absent". Code follows item 6, so if an adopted Gate_fit.json is later deleted, results silently carry no gate. Option: a code constant marking Gate as adopted, so a missing fit gives UNAVAILABLE / NO_FIT.
- Gate: "off" threshold represented as None (never fires) instead of the spec's literal 0, because cross-encoder logits can be negative (code review 2026-10-25).

## Dense-2 verdict (2026-10-25 08:22)
- Rule verdict: no switch; base bm25(B2-adopted)+granite stays. Selected by the simplest-of-tie rule: bm25+emb-gemma (dev 0.743 → 0.758, holdout_v2 0.698 → 0.726), fails S6 check (b) on dev (multi_worse = 1).
- Best overall dev (not live): bm25+qwen3-4b+m3-colbert dev 0.812 / holdout_v2 0.767 (9.2 GB, 3.49 s); for the GPU server.
- Operator option: accept emb-gemma despite check (b) (one multi-product dev question worse). Recommended: keep the rule (no switch) for this hand-in; list emb-gemma as next candidate.
- qwen3 (0.6B, bf16) query median 1.43 s on this CPU (slower than larger fp32 models); recorded as measured.

## Rerank stopped (operator 2026-10-25 10:15)
- Operator: 「我覺得本機處理rerank不是很划算跟有效率的方法」, chose 「停掉，改到 GPU 做」 and 「先停，等我指示」 (no further stages until told).
- bge-rr-m3 measurement stopped after 82 min, unfinished; nothing stored. Estimate > 1.2 s per pair.
- Follow-up when resumed: --bench4 must accept a missing Rerank.json; Gate D = not run.
- Goal requirement "at least 3 cross-encoders" not met on this machine (all moved to GPU).
- docs/PROJECT_CONTEXT.md §二 「目前沒有 reranker」 vs code present (reviewer note); status text to update.

## 2026-10-25 iGPU reranker trial (trial only, not spec measurement)
- 20 pairs (2 dev sample questions x BM25 top-10), all 512 tokens (worst case).
- bge-rr-m3: torch CPU 4 threads 2.43 s/pair (8: 2.75, 12: 2.87); OpenVINO GPU f16 0.71 s/pair, same order, max diff 0.032.
- gte-rr: torch CPU 4 threads 0.91 s/pair; OpenVINO GPU f16 0.147 s/pair, max diff 0.014, global order not identical (near-tie swaps); peak 4.28 GB.
- BUG: embed.reranker("gte-rr") under transformers 5.20 leaves non-persistent buffers (position_ids, rope cos/sin) uninitialised -> IndexError on CPU. Trial fix: rebuild from_config + load_state_dict (missing/unexpected empty). Must fix in embed.py before any gte-rr scoring (also on GPU server).
- Decision for operator: allow Rerank on local iGPU via OpenVINO f16 (needs dated spec change); RR_THREADS 8 -> 4 is faster on this CPU.

## 2026-10-25 20:20 bge-rr-m3 conversion check failed (amendment B), model skipped
- conversion_check: finite, relevant > irrelevant on all 8 triples (torch and IR), max |IR - torch| 0.0177 (limit 0.1), Spearman 0.9801 (limit 0.99) -> fail.
- Cause: bge gives every irrelevant pair about -11.03 (spread < 0.09); f16 resolution near 11 is ~0.008, so ranks inside that cluster reshuffle. The relevant scores keep their order. The statistic is weak (it ranks a saturated floor), not the IR.
- Rule says no tuning after a failure and one attempt per model, so bge is skipped (quality-only reference lost; live verdict unaffected, bge expected > 5 s at N = 10).
- Operator option: approve a revised check (e.g. Spearman over the 8 relevant scores, or over the 8 margins) and one more conversion attempt: ~3 min + tier 2 dev N = 20 (~70 min).
- Rerank compared 2 models (gte-rr live, bge-rr-m3 skipped at conversion), not the 3 the goal asked for; jina-rr skipped (transformers 5.20.2, non-commercial).
- docs/PROJECT_CONTEXT.md §二 still lists reranker under 「目前沒有」: status text to update (operator decides wording).

## 2026-10-25 Rerank review round 1 (rag-reviewer) operator items
- Only 1 model compared live (bge-rr-m3 skipped by the Spearman rule, see above): accept, or approve a second conversion attempt with a revised check.
- Item 0 says the eligibility table is written to Rerank.json before any dev scoring; Rerank.json was committed once with all results, so the order cannot be shown from git (meta.json `live` matches it). Accept, or require a separate eligibility snapshot next time.
- Default retrieve() now needs the iGPU for questions without stored scores (~5 s load + ~2.5 s per question), and several tests depend on the gitignored index/rerank/gte-rr/scores.jsonl (same kind of dependency as other index/ files).

## 2026-10-25 Gate and Benchmark-4 scoring reviews (round 1) operator items
- Gate adopted (C) although both v3 targets are missed (CLARIFY 8/19, ABSTAIN 14/55). Recommendation: accept as "adopted, targets not met"; the fix is answer checking in 14b / 15.
- holdout_v3 has ambiguous 19 (plan 30) and unsupported 55 (plan 45): CLARIFY numbers have low power. Check whether H12 ran (Benchmark-4 agent log); recommendation: write a fresh ambiguous batch before the next Gate refit.
- On the rr-10 path Gate D equals B (same thresholds, same counts): keep D listed for the record, or drop it.
- Gate grid "off" value is None, not the spec's 0 (rerank logits can be negative); behaviour is as intended, spec text not changed: approve the wording.
- Dense-2 selection bm25+emb-gemma scores 0.805 on v3 (interval vs base wholly above 0), equal to the reranked path and needs no iGPU; emb-gemma is stronger on non-CANopen questions (0.814 vs 0.763). Decision on whether to revisit Dense-2 (rule said no on dev).
- Bench4 gate_fit_commit does not check a dirty Gate_fit.json (clean at scoring; Gate.json records fit_sha256).
- CLI prints transformers' 'Do you wish to run the custom code? [y/N]' line when the gte-rr tokenizer loads (it continues without input); cosmetic, fix by passing trust_remote_code with the pinned code_revision to AutoTokenizer, or ignore.

## 2026-10-26 GPU host: data on AWS (operator decision)
- Operator: 「可以傳，用完刪除」. Company documents and `index/` may be uploaded to the Isaac workstation (AWS ap-northeast-1, account 248812875305, `i-0c69a8517c63b94f1`, g6e.2xlarge). After each session, delete the documents and `index/` from the machine; open models may stay. PJI57/78/106 are `confidential` in corpus.json.
- Operator: 「本機先處理晚點再測試」. Local preparation first; the GPU session comes later.
- Operator: 「claude不參與任何訓練自家模型」. Claude does not train or fine-tune company models. Later (operator 2026-10-26) the GPU machine may be used by the team to train a local LLM; the current GPU work (dense and rerank selection) is inference only.
- Access check (2026-10-26, IsaacOperator role): ec2 start/stop allowed (dry-run); ssm:SendCommand, ec2:DescribeVolumes and ce:GetCostAndUsage denied. An interactive SSM shell (`aws ssm start-session --target i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1`) works without the DCV password (operator trial 2026-10-25); the operator runs it in their own terminal. Measured 2026-10-25: L40S 46068 MiB, driver 580.126.09, 8 vCPU, 61 GiB RAM, 471 GB free on /, Python 3.12.3, docker present, no pip3/conda, huggingface.co reachable. Open: how to copy files to and from the machine (SSH over SSM port forwarding, untested). YC has left the company; permission requests go to the new IT contact.
- Cost: g6e.2xlarge Tokyo on-demand about US$3.25/h (third-party price lists; confirm with company billing). Auto-stop after 60 min idle or at 22:00.
