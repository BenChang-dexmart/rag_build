# 本地讀證據模型候選（取代 Qwen3.6-27B 思考關）

查證日期：2026-12-17。資料來源：Hugging Face API 與模型卡、vLLM recipes／原始碼、AWS 官方價目 API。查不到的寫 UNKNOWN。
「公開評測」都是模型卡上廠商自報數字，不是我們的題組結果；沒有任何一張卡公開「幻覺率」或「表格列讀取」專項分數（UNKNOWN），所以排序只能當測試順序，不能當結論。

## 一、重要發現

- 現行的 Qwen3.6-27B 已不是 Qwen 最新：[Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B)（2026-08 發布，Apache-2.0）與 [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B)（2026-12-03 發布）都已出。
- Qwen3.8-27B 的架構、參數量、權重大小與 Qwen3.6-27B 完全相同（皆 `Qwen3_5ForConditionalGeneration`，27,781,427,952 參數；FP8 皆 30.9 GB），推論：可直接換 repo id，vLLM 0.32.0 與現有 L40S 設定不必改。
- Qwen4-35B-A3B 在 vLLM 穩定版 0.35.0（2026-12-08，[PyPI](https://pypi.org/project/vllm/)）還不能用：vLLM recipe 寫 0.36.0+ 或 nightly／`vllm/vllm-openai:qwen4` 映像（[recipe](https://recipes.vllm.ai/Qwen/Qwen4-35B-A3B)）；v0.35.0 的 [supported_models](https://raw.githubusercontent.com/vllm-project/vllm/v0.35.0/docs/models/supported_models.md) 沒有 `Qwen4MoeForConditionalGeneration`，main 分支才有（[main](https://raw.githubusercontent.com/vllm-project/vllm/main/docs/models/supported_models.md)）。
- 現行 vLLM 0.32.0 之後已有 0.33、0.34、0.35.0。

## 二、候選表

| # | 模型（HF repo id） | 總／活化參數 | 授權 | 量化版（repo id，權重大小） | 中文與長上下文 | vLLM 最低版 | 結構化輸出 | 思考開關 |
|---|---|---|---|---|---|---|---|---|
| A | [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B)（對照，思考開） | 27.78B 稠密／27.78B | Apache-2.0 | [Qwen/Qwen3.6-27B-FP8](https://huggingface.co/Qwen/Qwen3.6-27B-FP8) 30.9 GB（官方）；BF16 55.6 GB。無官方 int4 | C-Eval 91.4、MMLU-Pro 86.2；原生 262,144，可擴到 1,010,000 | 卡片建議 `vllm>=0.19.0`；0.32.0 已驗證可跑（LLM1-models.md） | 0.32.0 以 `structured_outputs` 使用（LLM1-models.md）；思考開時是否與 anyOf schema 並用：UNKNOWN，需實測 | 預設思考開；關閉用 `chat_template_kwargs={"enable_thinking": False}`；vLLM 加 `--reasoning-parser qwen3` |
| B | [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B)（新，思考開） | 27.78B 稠密／27.78B（HF 安全張量計數） | Apache-2.0 | [Qwen/Qwen3.8-27B-FP8](https://huggingface.co/Qwen/Qwen3.8-27B-FP8) 30.9 GB（官方）；另有 [nvidia/Qwen3.8-27B-NVFP4-QAD](https://huggingface.co/nvidia/Qwen3.8-27B-NVFP4-QAD)（大小未查）；BF16 55.6 GB | 卡片自報 IFBench 79.5（3.6-27B 為 69.1）、GPQA 89.2；無 C-Eval／長上下文表（UNKNOWN）；原生 262,144，可擴到 1,000,000 | recipe 標 0.17.0+（[recipe](https://recipes.vllm.ai/Qwen/Qwen3.8-27B)）；需 transformers >= 5.8.0；0.32.0 登錄表同架構（推論，需實測） | 同 A（同架構）；思考關或開後 anyOf 行為：UNKNOWN | 預設開；`enable_thinking`、`reasoning_effort` = xhigh（預設）／medium／low；`preserve_thinking` 預設開（[卡片](https://huggingface.co/Qwen/Qwen3.8-27B)）；`--reasoning-parser qwen3` |
| C | [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B)（新架構） | 35B／3B（另有 20B n-gram embedding 放主機 RAM、2B MTP；HF 計 56.8B） | Apache-2.0 | [Qwen/Qwen4-35B-A3B-FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8) repo 60.2 GB，其中 GPU 常駐 39.7 GB、主機 RAM 20.5 GB（[recipe](https://recipes.vllm.ai/Qwen/Qwen4-35B-A3B)）；BF16 repo 113.6 GB（GPU 72.7 GB） | 原生 1,048,576；中文專項數字卡片只有圖片（UNKNOWN） | 0.36.0+ 或 nightly／qwen4 映像（recipe）；穩定版 0.35.0 不支援 | recipe 另有 `/structured decisions` 相關 issue 未結（vLLM issue 72437，開啟中）；與 JSON schema anyOf 相容性：UNKNOWN | 預設思考開；`reasoning_effort` = xhigh／high／low／off；`enable_thinking=False` 等同 off；`--reasoning-parser qwen4`（[卡片](https://huggingface.co/Qwen/Qwen4-35B-A3B)） |
| D | [google/gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it)（跨廠對照） | 31.27B 稠密／31.27B | Apache-2.0（[條款](https://ai.google.dev/gemma/docs/gemma_4_license)） | [RedHatAI/gemma-4-31B-it-FP8-dynamic](https://huggingface.co/RedHatAI/gemma-4-31B-it-FP8-dynamic) 33.3 GB；[nvidia/Gemma-4-31B-IT-NVFP4](https://huggingface.co/nvidia/Gemma-4-31B-IT-NVFP4) 32.6 GB（授權標 other）；BF16 62.5 GB | 卡片 MMMLU 88.4、MRCR v2 8-needle 128k 66.4；Qwen 卡自報 C-Eval 82.6（遠低於 Qwen 的 90.5–91.4）；256K | `Gemma4ForConditionalGeneration` 已在 v0.35.0 支援清單；最低版本 UNKNOWN（0.32.0 對 26B 同類架構已驗證） | 同為 vLLM `structured_outputs`；思考開時 anyOf：UNKNOWN | 系統提示開頭放 `<|think|>` 開啟，移除即關；`enable_thinking=True/False`（[卡片](https://huggingface.co/google/gemma-4-31B-it)） |
| E | [Qwen/Qwen3.5-122B-A10B](https://huggingface.co/Qwen/Qwen3.5-122B-A10B)（大型對照，非首選） | 125.1B／10B | Apache-2.0 | [Qwen/Qwen3.5-122B-A10B-FP8](https://huggingface.co/Qwen/Qwen3.5-122B-A10B-FP8) 127.2 GB（官方）；[Intel/Qwen3.5-122B-A10B-int4-AutoRound](https://huggingface.co/Intel/Qwen3.5-122B-A10B-int4-AutoRound) 76.7 GB（授權標籤空白，UNKNOWN） | C-Eval 91.9、IFEval 93.4、IFBench 76.1、MultiChallenge 61.5、AA-LCR 66.9；262,144 | 卡片寫需 main 分支（2026-04）；現已有 0.35.0 登錄 `Qwen3_5MoeForConditionalGeneration` | 同 A | 同 A（`enable_thinking`） |

說明：
- B 的 IFBench 優勢（79.5 對 69.1）是廠商自報，C-Eval、IFEval、長上下文等 3.6 卡片有而 3.8 卡片沒有的欄位，無法直接比。
- 已評估但不列入（理由見來源）：openai/gpt-oss-120b（2025-08，Qwen 卡上 C-Eval 76.2，中文弱）；zai-org/GLM-5.3-Flash（FP8 328 GB，需 8 卡以上）；deepseek-ai/DeepSeek-V4-Flash（160 GB）；Qwen/Qwen3.8-Flash-Next（180B，授權標 other）；mistralai/Mistral-Medium-3.5-128B（授權標 other）。
- 其他卡片 benchmark 全為廠商自報；表格理解、事實抽取、幻覺率專項公開數據：UNKNOWN（本次沒有找到可信第三方數字）。

## 三、AWS 東京（ap-northeast-1）機型與隨需單價

單價來源：AWS 官方價目 API（EC2 Tokyo offer file，publicationDate 2026-12-17T00:26:33Z；Linux、共享租用、無預裝軟體）：<https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-northeast-1/index.json>。機型規格頁：[g6e](https://aws.amazon.com/ec2/instance-types/g6e/)（L40S 48 GB／卡）、[g7e](https://aws.amazon.com/ec2/instance-types/g7e/)（RTX PRO 6000 Blackwell Server Edition 96 GB／卡）。

| 機型 | GPU | 隨需 USD/h（東京） |
|---|---|---|
| g6e.xlarge | 1×L40S 48 GB，32 GiB RAM | 2.699 |
| g6e.2xlarge | 1×L40S 48 GB，64 GiB RAM | 3.2517 |
| g6e.12xlarge | 4×L40S 192 GB | 15.2174 |
| g7e.2xlarge | 1×RTX PRO 6000 96 GB，64 GiB RAM | 4.8775 |
| g7e.12xlarge | 2×RTX PRO 6000 192 GB | 12.0173 |
| p5.4xlarge | 1×H100 80 GB，256 GiB RAM | 8.60 |
| p4d.24xlarge | 8×A100 320 GB | 30.0978 |

| 候選 | 最小可行機型 | 單價 USD/h | 依據與風險 |
|---|---|---|---|
| A Qwen3.6-27B FP8 | g6e.xlarge（1×L40S 48 GB） | 2.699 | 權重 30.9 GB；現行已在 L40S 48 GB 跑（LLM1-models.md 估 33–34 GB 含 activation，併發 4、16k 夠）；32 GiB RAM 偏緊，裝載時若 OOM 改 g6e.2xlarge（3.2517） |
| B Qwen3.8-27B FP8 | g6e.xlarge | 2.699 | 同 A；KV 估算：16 層全注意力、4 KV 頭、head_dim 256，每 token 約 64 KB，4×16k≈4 GB（推論，未實測） |
| C Qwen4-35B-A3B FP8 | g7e.2xlarge（1×96 GB Blackwell，64 GiB RAM） | 4.8775 | GPU 常駐 39.7 GB 加主機 RAM 20.5 GB 的 n-gram 表；recipe 列 H200／Blackwell／H100，且有 RTX PRO 6000 的調校說明。L40S 48 GB 是否可行：UNKNOWN（未列在 recipe，也很緊）。H100 備案：p5.4xlarge 8.60 |
| D Gemma-4-31B FP8 | g6e.xlarge | 2.699 | 權重 33.3 GB；KV 用量未查（UNKNOWN），卡片稱 256K 上下文；若緊則 g6e.2xlarge |
| E Qwen3.5-122B-A10B | INT4：g7e.2xlarge；FP8：g6e.12xlarge | 4.8775／15.2174 | INT4 76.7 GB 可放 96 GB 單卡（餘裕約 19 GB）；FP8 127.2 GB 需 4×L40S（192 GB）TP4 |

註：Tokyo 是否有實際庫存無法由價目 API 得知（UNKNOWN）；p5.4xlarge 與 g7e 在價目表上都列為 Tokyo 可用機型。

## 四、推薦測試組合（最多 3 個）

1. **Qwen3.8-27B FP8，思考開（B）**，g6e.xlarge，2.699 USD/h。理由：與現行同架構，換 repo id 就能跑，不用升級 vLLM、不用換機型；卡片自報 IFBench 提升最明顯（指令遵循是「不把推論寫成事實」的最直接代理指標）；Apache-2.0。
2. **Qwen3.6-27B FP8，思考開（A，對照）**，g6e.xlarge，2.699 USD/h。理由：現況只有思考關的數字；這組把「思考開」與「換模型」兩個變因分開。B 與 A 共用同一台機器、同一份 vLLM 環境，載入換模型即可，兩者可在同一個開機窗口跑完。
3. **Qwen4-35B-A3B FP8（C）**，g7e.2xlarge，4.8775 USD/h。理由：Qwen 最新架構，只有 3B 活化參數，延遲低，可能有 B 以上的品質；風險是需 vLLM nightly 或 qwen4 映像（獨立 venv／容器，不動現行 0.32.0 環境）、結構化輸出相容性未知。若 C 啟動或 schema 測試失敗，替補為 D Gemma-4-31B FP8（g6e.xlarge，跨廠、錯誤類型與 Qwen 不相關，但中文自報較弱）。

排序理由：B 風險最低、潛在收益高，先測；A 是必要對照；C 賭注較高，放在最後，且要先過「vLLM 版本＋anyOf 結構化輸出」的啟動關卡再開 GPU 長跑。

建議的啟動關卡（開 GPU 前先做）：以 5–10 題確認每個模型在「思考開」且帶含 anyOf 的 JSON schema 時能輸出合法 JSON（vLLM 需設 `--reasoning-parser`；此組合在本文所列模型上的實測結果：UNKNOWN）。

## 五、未驗證項目

- 所有模型的幻覺率、表格列讀取、型號混淆表現：沒有公開專項數據，只能靠我們的題組實測。
- Qwen3.8-27B 在 vLLM 0.32.0 實際啟動與記憶體用量：推論，未實測。
- Qwen4-35B-A3B 在 L40S 48 GB 可否運作：UNKNOWN。
- Tokyo 實際 GPU 庫存：UNKNOWN。
