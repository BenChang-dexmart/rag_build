# sys-next 合進 master 的審查（2026-12-22，reviewer）

對象：sys-ship 77f8bdc（sys-base 627a1ce ＋ master f389692）。**判定：PASS。**

- 合併 tree 與重算的 merge-tree 相同（fc12606），兩邊都改的檔 0，無衝突標記；產品程式與 a895b40 相同，docs、reviews 之外只差 master 的 4 個規則檔與 run_tests.py。
- 主目錄可 `merge --ff-only`；337 個新增路徑沒有同名未追蹤檔；兩本勘誤表不會被動到。
- 沒有密鑰、PDF；新進題組都是開發題。與封存題是否重疊沒有查（不讀封存資料夾）。
- 應修（不擋）：run_tests.py 比對時看不到整檔消失；docs/testing/README.md 不存在。已交回修正。

移動 master 時要同時換的索引（來源 /data/tmp/dx/cand3，逐檔換，舊檔改名保留，不可整個資料夾替換）：
- index_mvp3：chunks.jsonl、blocks.jsonl、report.json、cleaned/
- index：lookup_v3.jsonl、spec_v3.jsonl、graph1.jsonl、graph_r.jsonl、graph_r2.jsonl、graph_r_report.json、graph_r2_report.json、graph_r_export/、graph_r2_export/
- index_mvp3 的 embeddings、rerank、gpu 是 11 月的舊衍生資料，deploy/release.py 會整包帶走，要先移開。
- /data/tmp/dx 底下有 16 個舊工作樹的連結指向主目錄索引，換檔後它們會讀到新版；data1_index.json 釘舊版的腳本會拒絕執行。
- 基準本身有 46 failed、8 error：「沒有新增失敗」不等於全部通過。
