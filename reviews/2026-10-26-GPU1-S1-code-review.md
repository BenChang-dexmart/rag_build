# GPU-1 S1 code review (2026-10-26)

`reviewer` agent, read-only, verbatim. Scope: `gpu.py`, `gpu_s1.sh`, `gpu_pack.sh`, `requirements-gpu.txt`, `docs/GPU-RUNBOOK.md`, GPU-1 anchor test, `.gitignore`.

## Review (verbatim)

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | gpu_pack.sh:5-7、gpu.py:165 (`embed.check_code`)、embed.py:353-378 | 打包檔沒有 `index/rerank/gte-rr/ov/ir_sha256.json`。主機上 `ir_info()` 會回傳 `{}`，`rr_settings('gte-rr')` 算出的 hash 就和 meta.json 的 `settings` 不一樣，`check_code`→`rr_meta` 會丟出 `SystemExit`。 | 我把 `gpu_job/s1_job.tgz` 解到 scratch，在那裡呼叫 `embed.check_code('gte-rr')`，結果是 `SystemExit: gte-rr: stored rerank scores were made with other settings (d39ccb53 vs b3aaaaee)`。你本機的 CPU dry run 會過，是因為本機有 `ov/ir_sha256.json`。所以在主機上 gte-rr anchor 每次都會失敗，S1 拿不到 item 6 要的 rerank 判定，租的 GPU 時間就浪費了。 | 把 `index/rerank/gte-rr/ov/ir_sha256.json` 加進 gpu_pack.sh 的 tar 清單。這個檔只有 hash 和版本號，不含 IR 權重。 |
| 🔴 必修 | gpu.py:199 | `except Exception` 攔不到 `SystemExit`，因為它是 `BaseException`。`check_code`、`hf_snapshot`、`torch_reranker:173`、`load_scores` 都用 `SystemExit` 回報錯誤。 | 承上一列，gte-rr 丟出 `SystemExit` 後整個 `anchors()` 直接中止：`s1.json` 不會寫出，也沒有 `ANCHORS` 行。程式註解寫明「the summary must come back」，這個承諾因此不成立。 | 改成 `except (Exception, SystemExit) as e`。 |
| 🟡 應修 | gpu_s1.sh:32 | Python 的 stderr 和 traceback 全被 `grep` 濾掉。`s1.log` 是 `exec > >(tee)` 接的，只拿得到 grep 之後的輸出。另外沒有檢查 exit code，後面照樣跑 `tar` 和 `== done`。 | 以上面的 🔴 為例：操作員只會看到 granite 和 bge-m3 兩行，接著就是 `== done`，跟 runbook 第 5 步說的「最後一行應該是 `== done`」一樣，看不出有問題。帶回來的 `s1_result.tgz` 也沒有錯誤原因，要再開一次機才查得到。 | 把完整輸出寫進 `gpu_job/out/anchors.log`（例如 `2>&1 \| tee gpu_job/out/anchors.log \| grep …`），並在 `PIPESTATUS[0]` 不是 0 時印出 `ANCHORS FAILED`。 |
| 🟡 應修 | requirements-gpu.txt:1-2、gpu_s1.sh:16-17 對照 docs/MILESTONES.md GPU-1 item 10 | 規格寫的是「Python 3.12」和「torch built for the host driver (580, CUDA 12.x)」；程式用的是 Python 3.14，而且先試 cu130。版本本身和本機 .venv 一致（我已核對：3.14.4、torch 2.14.1，其他 pin 都相同），但規格和程式對不上。 | 驗收時拿 item 10 對 S1 log，會看到 Python 3.14 和 CUDA 13.0，跟規格不符。依 rag/CLAUDE.md，這種差異要回報，不能自己挑一邊。 | 交給操作員決定：修改 item 10（要操作員核准），或改成 3.12 加 cu12x。 |
| 🟡 應修 | gpu_s1.sh（全檔）對照 MILESTONES item 10 (S1) | S1 規格列了「5-question run」，gpu_s1.sh 和 runbook 都沒有這一步。 | 照 runbook 跑完 S1 時，item 10 的 S1 範圍沒做完。 | 補上這一步，或請操作員把它從 S1 拿掉。 |
| 🟢 可選 | gpu_s1.sh:17-21 | cu128 備援只在安裝失敗時才會用。如果 cu130 裝得起來，但 `torch.cuda.is_available()` 是 False，這行只會印出 `cuda False`，腳本不會停。 | 腳本會繼續下載約 3 GB 的模型，然後三個 anchor 都在 CUDA 上報錯。 | `cuda False` 時改用 cu128 重裝，或直接 `exit 1`。 |
| 🟢 可選 | gpu_job/s1_job.tgz | 現在這個打包檔比工作目錄裡的檔案舊：裡面的 gpu_s1.sh 還沒有 `</dev/null`。 | 如果直接上傳現有的 tgz、沒有重跑 runbook 第 0 步，主機會跑到舊版腳本。 | 修完上面兩個 🔴 之後重跑 `gpu.py --anchor-ref && ./gpu_pack.sh`。 |

關於 `[y/N]` 提示：
- **觸發來源：** `gpu.py:168` 的 `AutoTokenizer.from_pretrained(cfg["id"], revision=…)` 沒有帶 `trust_remote_code`。它內部會呼叫 `AutoConfig.from_pretrained(trust_remote_code=None)`，而 config.json 有 `auto_map`，所以進到 `resolve_trust_remote_code`。
- **不會卡住：** 這個函式用 15 秒的 SIGALRM 加 `input()`。不管是逾時還是讀到 EOF（現在接了 `</dev/null`），都會丟出 `ValueError`，被 tokenization_auto.py:804 攔下，改用 `PreTrainedConfig` 讀，tokenizer 照樣是 tokenizer_config 指定的標準 `XLMRobertaTokenizer`。舊版腳本的 stdin 是 SSM 的 tty，最多也只會停 15 秒，提示文字還被 grep 吃掉、看不到。
- **不要改成 `True`：** 本機產生 stored logits 時（`embed.reranker:529`、`convert_reranker:619`）走的是同一條路。把 tokenizer 改成 `trust_remote_code=True`，反而會和 stored 的路徑分岔。
- **建議：** 想要確定不出提示的話，傳 `trust_remote_code=False`，結果和現在一樣（同樣走 fallback）。模型本身在 gpu.py:169-170 已經明確傳了 `True` 和 `code_revision`。

其他項目查過，沒有發現問題：
- **anchor 的計算方式和本機產生 stored 值的方式一致：**
  - granite：用 prefix 文字、prompts 用 model card 的設定、normalize、fp32。
  - m3：`parts` 和 `embed.m3_parts` 的做法完全相同；`load_scores` 會檢查 corpus hash，所以 top10 和 `all_documents` 是同一組 chunk。
  - rerank：pair 是（問題，prefix 文字），經過 `rr_score`，`RR_MAXLEN` 是 512。
  - 重建方式（`from_config` 加 `load_state_dict` 加 shim）和 `convert_reranker` 相同。
- **打包內容：** 30 個檔，沒有 `holdout_v3`、`holdout_v4` 或 sealed 路徑。eval 底下只打包 `*.py`。
- **主機上的相依套件：** 打包進去的 retrieve、benchmark、tokenizer 都只 import stdlib。
- **第 7 步的清除：** `find rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu -exec rm -rf {} +` 會保留 .venv-gpu，並刪掉 rag 底下其他所有東西，包括 gpu_job、index、corpus.json 和 `__pycache__`。程式不會把公司資料寫到 rag 以外的地方。
- **對外連線：** 只有下載（uv installer、PyPI、PyTorch、HF hub），沒有任何上傳公司資料的地方。
- **新測試：** 數字我手算對過，能涵蓋 item 12「anchors refuse a perturbed vector / logit and accept the near-miss band」。

需上機確認：
- 主機上 CUDA fp32 對 iGPU f16 的 gte-rr 差距能不能 ≤ 0.05。本機 CPU 是 0.0274，CUDA 還沒量。
- torch 2.14.1 在 cu130 和 cu128 index 上有沒有 cp314 wheel。
- 從終端機 A 前景執行 gpu_s1.sh 時，如果 SSM session 閒置逾時或斷線，腳本會不會被 SIGHUP 中止。考慮改用 nohup 或 tmux。
- 第 4 步的 SSM port forward 會不會被 IAM 擋下；本機要有 session-manager-plugin。
- 重新連線後如果沒有再 `sudo -iu ubuntu`，第 7 步的 `cd ~` 會進到 ssm-user 的家目錄，`find rag` 找不到目錄，什麼都不會刪（會有錯誤訊息，不是無聲失敗）。
- 主機上的 uv 版本遇到 `.venv-gpu` 已存在時，`uv venv` 會怎麼處理（之後的 session 會重跑）。

未檢查：主機和 GPU 上的實際行為；依 coordinator 指示沒有跑 pytest，也沒有載入模型（我只用 scratch 裡解開的打包檔測了 `check_code`，這一步不載模型）；`.claude/worktrees/`；MILESTONES item 4 和 6 以外的 GPU-1 條文；new-impl modeling.py 在 CUDA 上的 attention 實作。

## Fixes by claude_2 (2026-10-26)

- 🔴 pack: `index/rerank/gte-rr/ov/ir_sha256.json` added to `gpu_pack.sh`; `embed.check_code('gte-rr')` from the unpacked job now passes.
- 🔴 `gpu.py`: `except (Exception, SystemExit)`; test `test_gpu1_anchors_report_systemexit_and_stop`.
- 🟡 log: full output to `gpu_job/out/anchors.log`; `ANCHORS FAILED (exit N)` on non-zero exit.
- 🟡 item 10 mismatch: code changed to match the spec (no spec edit): Python 3.12, torch 2.14.1 from the cu126 index (CUDA 12.6; the cu128 index has no torch 2.14.1 cp312 wheel; all other pins resolve for 3.12, checked with `pip install --dry-run --python-version 3.12`).
- 🟡 5-question run: `gpu.five()` (granite over all chunks, gte-rr on the top 20, 5 dev questions, timings), run after the anchors when they do not stop.
- 🟢 CUDA unavailable: script exits with `CUDA NOT AVAILABLE`.
- 🟢 stale pack: rebuilt; runbook step 0 says to rebuild before every session.
- SIGHUP: runbook step 5 runs the script under `nohup` and follows the log with `tail -f`. Step 7 uses absolute `/home/ubuntu/rag` paths. `uv venv --allow-existing` for later sessions.
