# 審核：GPU --upd1 --gpu1 --final1 啟動器（reviewer，Opus medium；commits 4e786aa、835af4f；計畫 docs/briefs/2026-11-26/gpu_final1.plan.md）— 2026-11-25

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | flow1s2_launch.sh:157-158（及 :153-154、:317） | sha256 釘選值可被 FLOW1_FACT_SHA／FLOW1_SCENARIO_SHA 覆寫，路徑可被 FLOW1_FACT／FLOW1_SCENARIO 覆寫；basename 檢查只看檔名；兩個 *_SHA 不在第 69 行「CPU tests only」清單，啟動輸出不印實際 path=sha。「只放行這兩個檔」靠環境變數維持，程式本身不保證。 | 本機有其他同名封存檔（/data/flow1-sealed/scenario/a/questions.jsonl、/data/mvp10-sealed/jobs/h14/questions.jsonl、/data/mvp9-sealed/jobs/h12/questions.jsonl…）。設 FLOW1_SCENARIO＝其一、FLOW1_SCENARIO_SHA＝其 sha 加 --final1 可通過 basename、GATE_RX、hash 三關，別的封存題上傳並混進 old_off；或釘選檔被改後改設環境變數重跑，形同靜默重釘。gate2／gate3 仍被路徑名稱擋下，故非 🔴。 | --final1 在無測試標記（如 FLOW1_TMP）時，四個變數與內建預設不同就拒絕；或把 pin 寫死在 upload_check.py。啟動輸出印出實際 path=sha。 |
| 🟢 可選 | flow1s2_launch.sh:160、eval/flow1/data1_index_check.py:27 | FLOW1_INDEX_PROOF 可以是未追蹤檔；--write 不驗 COMMIT==HEAD；pack manifest 只記 chunks_sha256。 | 舊 index 上 --write 到 /tmp/p.json 再以 FLOW1_INDEX_PROOF 啟動：自己比自己必過，最終回歸跑在未經證明的 index 上卻標 FREEZE。 | --final1 要求 proof 為 HEAD 追蹤且無改動；--write 在 COMMIT 不是 HEAD 時拒絕。 |

逐項確認（離線，不是 GPU 主機驗證）：
1. 白名單（未設環境變數時）：實際路徑＋釘選 sha256；實際路徑與原始參數都檢查 gate2/gate3（symlink、../ 也擋）；其他 /data/*-sealed 拒絕；sets 檔只能指向 $HOST/engine/eval/ 或白名單 $HOST/sealed/<name>；--sealed、--gate2、--dev2、TRUTH1_SEALED 與 --final1 併用皆連線前 rc 2 拒絕。本機兩檔 sha 與 pin 一致（886351…d5d38a3，110375 B，400；c9b777…5364738，66274 B，400）。
2. 白名單檔跳過的只有追蹤／sets 格式檢查，內容由 hash 鎖住；除 🟡 外無其他濫用途徑。
3. `${FINAL1:+--sealed-ok "$OK1" …}`：含空格保持單一參數；FINAL1 空時展開為空；值空時 argparse rc 2 加 trap 關機（fail-closed）；rpartition("=") 處理路徑含 =。
4. 結果取回 /data/final1-sealed/run（700）；data1_report.py ROWS 無 old_off，封存內容不進 gpu_job/final1。
5. data1 安全機制照舊；FINAL1 空時舊模式路徑相同；eval/flow1 unittest 101 OK（pytest 下 test_flow1.py::TestSealedSets 1 失敗為既有 sys.modules 殘留，非本次）；fake-clock dry-run 00:30 rc 0（872 題、151 分、2 allowed sealed files）、23:50 rc 1 無 ssh／scp；封存內容未讀。

需上機確認：估時——matrix.py sets 估舊封存組 120 分＋dev 五組 75 分≈195 分，超過 cap 180，啟動器以每題 9 秒估 151 分；old_off 排第二，較慢時後面 dev 列會被硬停切掉。主機上封存檔 mv 進 sealed/（700／600）；scp 後、PUT 前若因 job lock 被拒，封存檔會留在 /home/ubuntu/。

未檢查：GPU 主機實際行為與時間；gpu_flow1.sh、flow1_watch.sh 只看相關片段；gate2_inputs.py 與 sealed-judge 流程。
