# 讀證據模型：性價比候選（查證日 2026-12-19）

範圍：開放權重、可商用、單卡；基準是現行 Qwen/Qwen3.8-27B-FP8（思考關、vLLM 0.32.0、L40S）。2026-12-17 已查事實（`../2026-12-17/model_candidates.md`）不重做。
標記：「廠商自報」＝模型卡數字，非我們的題組；「推論」＝由來源算出或類推，未實測；UNKNOWN＝沒查到。所有大小為 HF API 檔案大小加總（1 GB＝10^9 bytes）。搜尋與請求只用通用字詞。

## 一、結論（先看這裡）

建議測試順序，最多 3 個：
1. **RedHatAI/Qwen3.8-27B-INT4**，g6e.xlarge。同一個模型，只換權重精度；風險最低，且能回答「4-bit 能否保品質又更快」。
2. **Qwen3.6-35B-A3B 的 4-bit（QuantTrio AWQ）**，g6e.xlarge。活化只有 3B，每題可能明顯更快；同一個 vLLM 0.32.0 環境即可；但是上一代模型，品質風險最高。
3. **openbmb/MiniCPM5-15B-A2.5B-GPTQ**，g6.xlarge（L4 24 GB，US$1.1672/h）。唯一能換到便宜機型的選項（時價為 g6e.xlarge 的 43 %）；需 vLLM 0.35.0 的獨立環境，中文表格未知。

不建議：NVFP4（見二）、Qwen4-35B-A3B（放不進 35 GiB，見三）。

## 二、Qwen3.8-27B 的 4-bit 版本

| repo id | revision sha | 大小 | 發布者／授權 | 量化方式 | 公開品質 |
|---|---|---|---|---|---|
| [RedHatAI/Qwen3.8-27B-INT4](https://huggingface.co/RedHatAI/Qwen3.8-27B-INT4) | 23af0959d2c3a48290e57392f450dfcdce98246f | 19,475,894,794 B（18.1 GiB） | RedHatAI／Apache-2.0 | W4A16，AWQ 平滑＋GPTQ，compressed-tensors，LLM Compressor；512 筆 open-perfectblend 校正 | 見下 |
| [cyankiwi/Qwen3.8-27B-AWQ-INT4](https://huggingface.co/cyankiwi/Qwen3.8-27B-AWQ-INT4) | e3a700906e6a73ba4290b1873dc2ba8198527ab5 | 21,041,256,853 B（19.6 GiB） | 個人帳號 cyankiwi／Apache-2.0 | compressed-tensors 4-bit；linear_attn、lm_head、視覺、mtp 不量化 | 未查到（卡片未開） |
| [nvidia/Qwen3.8-27B-NVFP4](https://huggingface.co/nvidia/Qwen3.8-27B-NVFP4) | 482ca0f3832238542f8f5295dde86b5f22711d80 | 21,945,291,730 B（20.4 GiB） | NVIDIA／Apache-2.0 | 混合：MLP＋lm_head 用 NVFP4，注意力用 FP8 | 見下 |
| [nvidia/Qwen3.8-27B-NVFP4-QAD](https://huggingface.co/nvidia/Qwen3.8-27B-NVFP4-QAD) | 34ab1b382201436efdc9868de50921981585958b | 20,027,470,624 B（18.7 GiB） | NVIDIA／**other（nvidia-open-model-license）**，商用條款未讀 | NVFP4＋QAD | 未查 |

- RedHatAI 自報（3 次種子平均，AIME 為 8 次；BF16→INT4，召回率）：IFEval 92.24→91.93（99.67 %）、MMLU-Pro 84.46→83.45（98.81 %）、GPQA Diamond 89.23→87.88（98.49 %）、AIME 2025 95.42→94.17（98.69 %）。**沒有中文、表格、忠實度或長上下文數字（UNKNOWN）。**
- NVIDIA 自報（BF16→NVFP4，思考模式、262,144 上下文）：IFBench 80.07→78.93、GPQA 88.92→88.01、AA-LCR 72.63→73.38。同樣沒有中文與表格。
- **AutoRound int4：** Intel、Lorbus 名下查到的清單沒有 Qwen3.8-27B 的 int4（Intel 只有 q4km／bpw2.8／q2ks 等 AutoRound 變體；Lorbus 只有 3.6 版）。搜尋有多個個人帳號的 `Qwen3.8-27B-int4-AutoRound`（如 Avuja、devan-carlin），未逐一檢查，不建議當正式候選。
- **vLLM 在 L40S（Ada，SM89）：**
  - INT4（compressed-tensors W4A16）：RedHat 卡片未寫最低 vLLM 版本（UNKNOWN）。現行 a0（Lorbus int4-AutoRound，3.6）已在 L40S／vLLM 0.32.0 跑過（reader1 判定），但格式不同，compressed-tensors 在 0.32.0 是否直接可用：UNKNOWN，需實測。
  - NVFP4：卡片只列 Blackwell、建議 nightly 映像。vLLM v0.35.0 原始碼顯示有 NVFP4 weight-only Marlin 路徑（`is_fp4_marlin_supported` 要求算力 >= 7.5；記錄訊息「GPU 沒有原生 FP4 … 僅權重壓縮 … 運算密集負載可能變慢」，見 [marlin_utils_fp4.py](https://raw.githubusercontent.com/vllm-project/vllm/v0.35.0/vllm/model_executor/layers/quantization/utils/marlin_utils_fp4.py)、[modelopt.py](https://raw.githubusercontent.com/vllm-project/vllm/v0.35.0/vllm/model_executor/layers/quantization/modelopt.py) 前 10 萬字）。推論：L40S 能跑但沒有 FP4 運算加速，且 0.32.0 是否有此路徑 UNKNOWN。**L40S 上的速度與精度：UNKNOWN，沒有找到公開實測；INT4 沒有輸給它的理由，故不列入。**
- 加速手段（未測）：RedHat 卡片建議 MTP 推測解碼（`num_speculative_tokens=3`）；與結構化輸出並用是否正常：UNKNOWN。

## 三、更快的 MoE／較小模型（至今 2026-12-19，放得進 35 GiB 含 KV）

KV 估算由 config 推論（K＋V、BF16）：每 token 位元組＝全注意力層數×KV 頭數×head_dim×2×2。

| 模型 | 總／活化 | 4-bit 版（repo、大小、sha） | 授權 | vLLM 最低版 | 思考開關 | 廠商自報數字 |
|---|---|---|---|---|---|---|
| [Qwen/Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B)（BF16 71.9 GB，sha 345d467b…） | 35B／3B（40 層：10 全注意力＋30 線性；256 專家取 8） | [QuantTrio/Qwen3.6-35B-A3B-AWQ](https://huggingface.co/QuantTrio/Qwen3.6-35B-A3B-AWQ) 25,493,907,918 B（23.7 GiB），sha 119886a1072372348f73ef0df2d801cdcc0f455b，Apache-2.0，個人帳號、無校正資料、無精度數字 | Apache-2.0 | 卡片 >=0.19.0；0.32.0 已驗證 3.6 系列架構 | `enable_thinking=False` | C-Eval 90.0、MMLU-Pro 85.2（Qwen 卡自報，對照 Gemma4-26B-A4B 82.5／82.6）；IFEval、IFBench、AA-LCR 卡上沒有 |
| [openbmb/MiniCPM5-15B-A2.5B](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) | 15B／2.5B | [openbmb/MiniCPM5-15B-A2.5B-GPTQ](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GPTQ) 8,614,325,901 B（8.0 GiB），sha 5f1cb9bfee0a7fbb373f0afd1d17ab69c507ce42；repo 名寫 GPTQ，config 寫 AWQ 4-bit，未標群組大小 | Apache-2.0 | **0.35.0**（0.32.0 不支援，推論） | `enable_thinking=False` | Multi-IF 80.7、MultiChallenge 53.5、IFBench 64.3、AA-LCR 76.0、LongBench v2 51.1（皆廠商自報）；無中文專項、無 IFEval、無忠實度；GPTQ 版無精度數字 |
| [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it)（備案） | 26B／4B | [cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit](https://huggingface.co/cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit) 17,227,430,295 B（16.0 GiB），sha 5c5db8a7aeabb70b27923ef56536aa5343ecbb5b | Apache-2.0 | UNKNOWN（本次未查） | UNKNOWN（本次未查） | Qwen 卡自報 C-Eval 82.5，中文偏弱 |

- Qwen3.6-35B-A3B：每 token KV 約 10×2×256×4＝20 KB，24,576 token 約 0.5 GB；權重 23.7 GiB 加 KV、啟動緩衝，推論約 26 GiB，放得進 L40S 的 35 GiB；不放進 24 GB 卡。官方 FP8 版大小本次未查（UNKNOWN）。
- MiniCPM5：每 token KV 約 28×2×128×4＝28 KB，24,576 token 約 0.7 GB；權重 8.0 GiB，加 9 GiB 檢索模型約 18 GiB，推論可放進 L4 的 24 GB（尚餘約 4 GiB 給啟動緩衝，需實測）。
- 沒有 Qwen3.8 的中型 MoE：Qwen3.8 系列只有 27B、Flash-Next（180B，2026-12-17 已排除）、2.4T（Qwen 帳號清單）。
- **Qwen4-35B-A3B 排除：** [nvidia/Qwen4-35B-A3B-NVFP4](https://huggingface.co/nvidia/Qwen4-35B-A3B-NVFP4) 46,920,554,475 B（Apache-2.0；僅列 Blackwell）超過 35 GiB；官方 FP8 GPU 常駐 39.7 GB（已知事實）也超過；穩定版 vLLM 最新仍是 0.35.0（[PyPI](https://pypi.org/pypi/vllm/json) 的 info.version），而 Qwen4 需 0.36.0+。
- 其他：Nemotron-Labs-Cascade-3-30B-A3B 授權為 OpenMDW-1.1（商用條款未讀）、卡上無指令遵循／中文數字，其 4-bit 版未查，不列入。gpt-oss 系列中文偏弱（已知，2026-12-17），不列入。
- 結構化輸出：以上模型卡都沒寫 JSON schema／anyOf 的支援；vLLM 的 `structured_outputs` 與模型無關，但與 reasoning parser 並用的行為：UNKNOWN，需先做 5–10 題啟動關卡。

## 四、東京（ap-northeast-1）單卡機型

來源：AWS 官方價目檔 [AmazonEC2 ap-northeast-1 offer file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-northeast-1/index.json)，publicationDate 2026-12-19T00:55:51Z；Linux、共享租用、無預裝軟體、隨需。GPU 記憶體與主機 RAM 為該檔 attributes。

| 機型 | GPU | 主機 RAM | USD/h | 對 g6e.xlarge |
|---|---|---|---|---|
| g6.xlarge | 1×L4 24 GB | 16 GiB | 1.1672 | 43 % |
| g6.2xlarge | 1×L4 24 GB | 32 GiB | 1.4178 | 53 % |
| g6.4xlarge | 1×L4 24 GB | 64 GiB | 1.9190 | 71 % |
| g5.xlarge | 1×A10G 24 GB | 16 GiB | 1.4590 | 54 % |
| g5.2xlarge | 1×A10G 24 GB | 32 GiB | 1.7578 | 65 % |
| g6e.xlarge | 1×L40S 48 GB | 32 GiB | 2.6990 | 100 % |
| g6e.2xlarge | 1×L40S 48 GB | 64 GiB | 3.2517 | 120 % |

另有 g4dn.xlarge（16 GB，0.7100）與 g6f 分割卡（3／6 GB），16 GB 以下不夠，不考慮。

| 選項 | 可放的最便宜機型 | 說明 |
|---|---|---|
| Qwen3.8-27B INT4（18.1 GiB） | g6e.xlarge | 加 9 GiB 檢索共約 29 GiB 以上，放不進 24 GB 卡（推論）；省下的是 KV／併發餘裕，不是機型；若把檢索模型移到 CPU 可再議，UNKNOWN |
| Qwen3.6-35B-A3B AWQ（23.7 GiB） | g6e.xlarge | 同上，放不進 24 GB 卡 |
| MiniCPM5 4-bit（8.0 GiB） | g6.xlarge（16 GiB RAM）；RAM 不足退 g6.2xlarge（32 GiB） | 載入 8.6 GB 權重與 vLLM 0.35 的主機 RAM 夠不夠：UNKNOWN，需實測；L4 與 A10G 的頻寬與算力本次未查（UNKNOWN） |

g6e.xlarge 只有 32 GiB RAM，現行 FP8 載入是否吃緊：UNKNOWN（2026-12-17 已提醒）。Tokyo 實際庫存：UNKNOWN（價目檔不含庫存）。

## 五、每 1,000 題成本：要量什麼

公式：成本＝(每小時單價×（開機＋載入＋推論時數）)／題數×1,000。換機型要划算，速度須大於價差：g6.xlarge 對 g6e.2xlarge 為 0.359，吞吐量只要達到基準的 36 % 就持平。
參考（僅供量級，來自 reader1 判定，皆在 g6e.2xlarge、不含開機）：a2（3.8 FP8）13.8 題/分 → 約 US$3.93／千題；a0（3.6 int4）20.6 題/分 → 約 US$2.63／千題。兩者模型與精度同時不同，不能拆因果。

每個候選必須實測：
1. 每分鐘題數與 p95 延遲（單請求、併發 4）；同樣 10 段證據、24,576 token 上限。
2. 檢索模型與重排序同時常駐下的 GPU 記憶體峰值與主機 RAM 峰值；載入時間。
3. anyOf schema 輸出合法率、逐字引文通過率（思考關）。
4. 品質：沿用 a2 的 Gate-3 封存 200 題（目前確認錯誤 2 題＝1.0 %）與同一批 run2 重放開發題，盲評；INT4 還要看有無表格讀錯段新增。
5. 開機到可服務的時間與閒置浪費，用來算實際每千題與每日成本。
6. 測試單位：同一份 vLLM 版本、同一組參數；MiniCPM5 用獨立 venv（0.35.0），不動現行 0.32.0。

## 六、UNKNOWN 清單

- 所有候選在中文、表格列讀取、忠實度上的公開數字（只有 IFBench／C-Eval 等通用自報）。
- compressed-tensors INT4 在 vLLM 0.32.0／L40S 的啟動與速度；NVFP4 在 L40S 的實測速度。
- 與 JSON anyOf 並用時各模型（含 MTP 推測解碼）的行為。
- cyankiwi、QuantTrio、MiniCPM5 GPTQ 版的精度損失（無數字）。
- L4／A10G 實際吞吐、MiniCPM5 在 L4 的記憶體餘裕、g6.xlarge 16 GiB RAM 是否足夠。
- Tokyo 庫存；NVIDIA QAD 版授權的商用條款。
