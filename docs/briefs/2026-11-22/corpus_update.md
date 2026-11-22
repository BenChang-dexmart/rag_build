# Corpus-Update-1：用工程部更新版手冊重建 corpus_v3（2026-11-22）

你是開發者（Opus）。工作目錄 `/data/Dexmart/rag`。先讀 `CLAUDE.md`、`corpus_v3/README.md`、`corpus_v3/BRIEF.md`（清理規則，原本給 Codex，現在由你照做）、`docs/manual-update-2026-11-22.md`（改了什麼、哪幾頁）。

## 背景

工程部發了更新版手冊，放在 `驅動器手冊2/驅動器手冊/`，共 28 份：
- 舊的 27 份裡有 17 份 sha 沒變。
- 9 份有改：bvp-com-en、bvp-ss-en、bvp-ss-zh、cia402、dev-ss、dev-com-zh、canopen-zh、lc1-ss、lc1-com。
- 新增 1 份：`OMJ1E-SpecSheet-20260414.pdf`。

依決定 22.11，這個資料夾全部可以自由使用，OMJ1E 同樣適用。

## 步驟（照順序；每步結束在 `corpus_v3/UPDATE-2026-11-22.md` 記一行：做了什麼、結果）

1. **docs.json**：28 份的 `source_pdf` 全部改指 `../驅動器手冊2/驅動器手冊/…`。9 份改版的 `pdf_sha256` 和 `pages` 更新，lc1-com 改成 35 頁。新增 `omj1e-ss`：language 照實寫，product_id 用 `omj1e`。`product_registry.json` 照 oms1 的格式補上 omj1e（型號從 PDF p1 抄）。舊資料夾 `驅動器手冊/` 不刪。
2. **備份**：`cp -a corpus_v3/gates/<doc> corpus_v3/gates_bak_2026-11-22/<doc>`，9 份都做；`src/<doc>.md`、`figs/<doc>/`、`waivers/<doc>.json` 也備份到同一個目錄。
3. **gates**：只對這 10 份跑 `.venv/bin/python corpus_v3/gen_gates.py <doc_id>`，一次一份，前一份跑完才跑下一份。本機可用記憶體只有約 2 GB，docling 要約 2 GB，同時不要跑任何其他重的程序。其他 18 份不要重跑，圖 id 會變。跑完比對新舊 `figures.json` 的圖 id 和 bbox，記下哪些圖是新的、哪些變了。
4. **清理**（照 BRIEF.md 的格式與規則）：
   - (a) 只改頁首或版面、內容相同（cia402，其他幾份大多也是）：src 內文不動，只對齊新 gates，例如頁碼、圖 id、頁首頁尾。
   - (b) 少數頁內容改（canopen-zh p54/p108/p143、dev-ss p1–p3/p6、bvp-ss-en、bvp-ss-zh p4、bvp-com-en p18）：只重寫那幾頁。
   - (c) 重新分頁（dev-com-zh、lc1-ss、lc1-com）：逐頁對新 PDF 重排頁界，內容改的地方照新版寫。
   - (d) omj1e-ss：從頭清。
   - 圖裡的字要看圖讀，不能只靠文字層。bvp-ss-zh p4 接線圖現在是點陣圖；lc1-ss p4 新增了煞車接線。帶數值的點陣圖要補 `figs/<doc>/<id>.read2.json`，由另一個獨立的讀圖步驟完成：開一個 Claude 子 agent 只看圖，不給它你的讀值。
5. **不一致註記**：`docs/manual-update-2026-11-22.md` 第 1 節判「已修正」的 14 列，在 `corpus_v3/CONFIRM.md`、`ai_rulings.json`、src 裡的 `[待確認]`／「手冊前後不一致」註記要拿掉或改成新版的值。「改了但仍不一致」和「未修正」的保留，內容改成新版的寫法。新版新出現的不一致要加上註記，例如 dev-com-zh p20 減速時間位址和 p21 緩加速時間重疊。只改這次確認的項目，其他註記不動。
6. **檢查**：每份 `python3 corpus_v3/verify.py <doc>` 都要 PASS；`python3 corpus_v3/figcheck.py <10 份>` 要 0 行；`python3 corpus_v3/build.py`；`cd corpus_v3 && python3 -m pytest -q test_verify_v3.py`；最後跑一次不帶參數的 `python3 corpus_v3/verify.py`，檢查全部。verify 誤判時改 verify.py 或寫 waiver，每條附頁碼和原因，不要為了過閘門改內容。
7. **抽查**：dev-com-zh、lc1-com、lc1-ss、omj1e-ss 各開一個子 agent，對照新版頁面圖抽查，結果存 `reviews/2026-11-22-update-spot-<doc>.md`。有 🔴 就修，修完 verify 重跑。
8. **commit**：只 stage 明確路徑，用 `git -c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw commit`，不 push。如果 src 是 symlink，commit 前先跑 `corpus_v3/unlink_src.sh`。gates_bak 不要 commit，先看 .gitignore，需要的話加進去。

## 不做

- 不重建檢索索引，不碰 GPU／AWS，不開 `/data/*-sealed` 和 holdout_*，不改題組和答案鍵（另一個工作在處理），不改 `docs/MILESTONES.md` 和 `docs/engineering-confirm-v2/` 的 xlsx，不用 Codex。

## 回報（繁體中文）

依序寫：
1. 10 份 verify PASS 數、waiver 新增數、figcheck 行數、pytest 結果。
2. 每份屬於 a/b/c/d 哪一類，改了幾頁。
3. 新增或改變的圖數、read2 數。
4. 拿掉、保留、新增的不一致註記數。
5. 抽查 🔴 數和修正情況。
6. commit hash。
7. 沒做完或卡住的事。
