# 舊階段紀錄

2026-11-09 依操作員核准，將早期 root 工具與測試以 `git mv` 按階段封存。42 個搬移檔案內容不變；完整對照見 [整理報告](../docs/briefs/2026-11-09/tidy_report.md)，現行入口見 [FILEMAP](../docs/FILEMAP.md)。原有 `ADVISER-2026-10-29.md` 保留。

這些檔案仍記錄原 root、相對路徑、freeze／hash、舊主機與歷史資料的假設，不保證在 archive 直接執行。完整重現請使用相應歷史版本的獨立工作目錄與資料；勿把封存目錄加入現行服務的 import path。

可從專案根目錄便宜地重跑的合成測試：

```bash
python3 -m pytest -q archive/GPU-1/test_gpu1.py archive/Filter-2/test_filter2.py archive/eval/test_bv5.py
```

其他封存測試列為「archived, not run」；本次保留其內容，不修正舊 root／freeze 假設，也不讀取封存題。題目、語料與歷史結果仍在原來位置，依各自的存取限制管理。
