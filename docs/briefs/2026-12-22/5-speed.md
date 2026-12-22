Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 的一部分）。

GOAL: 找出能縮短回答時間又不改變答案的做法，附 CPU 上算得出的數字，給操作員一份可選的清單。目標：4 人同時問 p95 30 秒，現在 67 秒，瓶頸是 GPU。

FILES: worktree `/data/tmp/dx/sys1/speed`，分支 sys-speed，起點 a895b40（索引是 symlink，不要改）。量測紀錄：主目錄 `gpu_job/sys1/run-3156e30/`（含 `diag/req.jsonl`、`diag/vllm.txt`、`out/*/result.json`）、`gpu_job/sys1/demo/records-20261221-175606/`、`gpu_job/e2e-int4/out/`。程式：`mvp4.py`、`flow.py`、`package2.py`、`retrieve.py`、`demo/`、`deploy/worker.py`、`llm1_host.py`；先前實驗 `eval/v1fast/result.md`。

ACCEPTANCE:
1. 先說明 67 秒花在哪：由紀錄把每題拆成 檢索／重排／排隊／LLM 讀題（prefill）／LLM 產生，單人與 4 人各一張表；最慢的 10 % 是哪一種題（沒寫型號、多次呼叫、輸出長…）。單人 p95 已約 28 秒：算出只靠縮小讀取量或重排，理論上 4 人 p95 能降到多少，達不到 30 秒就直說。
2. 每題約 8,050 prompt tokens 的組成：依呼叫（控制器、作答、核對…）與段落（系統提示、證據、表頭、重複段、歷史）拆開，用本機有的 tokenizer；沒有原模型的 tokenizer 就註明用什麼近似。算出多題之間相同開頭的比例，查主機啟動參數有沒有開 prefix caching、題內多次呼叫能不能共用開頭。
3. 重排：沒寫型號約 469 對、有寫約 50 對。找「分數不變、計算量變少」的做法：重複的配對、跨題或跨階段可重用的分數、按長度排序減少 padding、過長截斷、批次大小、半精度等；各算出減少的對數與 padded tokens。
4. 每個候選分類：A＝模型輸入逐位元組不變（只改排程或快取）；B＝輸入變了但證據集合與順序不變；C＝證據會變。A、B 要用現有開發題加存檔請求在 CPU 上證明輸入或證據不變（題數與差異數都列）。C 只列不做。先前縮小重排候選會改變 63 題中 27–57 題的證據，不要重做。
5. A 類中收益最大且改動小的，最多實作兩項，開關預設關、有測試；其餘只寫成選項。不要加新的鎖、佇列或服務。
6. 上機清單：把要真主機驗證的合成一場，寫出每項量什麼、過關線、時間與費用（費率依既有紀錄推算並標「估計」）；同場併入 sys-next 尚未上機的驗證（開發題＋G5 重放、S5 十項、4 人同時）。只準備清單與指令，不執行。
7. 相關測試改動前後失敗清單比對，新增 0。

CONSTRAINTS: common.md 全部。CPU 的耗時不能當成 GPU 的耗時；推算要寫算式與假設，並標「推算」。
DELIVER: commit（若有實作）；該 worktree 的 `docs/briefs/2026-12-22/speed-options.md`：第一頁是選項表（做法、類別、省多少、風險、狀態、要不要上機），後面是證據。最後回覆繁中 250 字內。
