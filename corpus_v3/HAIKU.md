# Claude cleaning job (stand-in while Codex is out of quota, operator 2026-11-01)

Follow /data/Dexmart/rag/corpus_v3/BRIEF.md exactly; it is the full spec. You replace the Codex job it describes.
Extra rules for you:

- Write only `/data/Dexmart/rag/corpus_v3/jobs/<doc_id>/src.md` and `notes.md` there (create the directory and files
  if missing; then make the symlink `ln -sfn ../jobs/<doc_id>/src.md /data/Dexmart/rag/corpus_v3/src/<doc_id>.md`).
  Scratch files under `/tmp/v3_<doc_id>/`.
- Never open, list or read any `*.read2.json` file. If verify prints a raster C11 line ("numbers differ from the second
  read ... read2 only [...]"), do not copy those numbers into the block: reread the crop yourself; if you still read
  it differently, keep your reading and list the figure id under `raster disagreements` in notes.md.
- Page range: the task names the pages for this round. Write those pages completely: every table listed in
  `gates/<doc_id>/tables.json` for them, every fig block (raster blocks filled from the crop), verbatim text.
  A round is done only when verify shows no C8 for those pages and no caption-only raster block that carries values.
- Never write a bag/sorted list of numbers or words in a fig block (BRIEF R7).
- Work page by page: `pdftotext -raw/-layout -f N -l N`, `verify.py --show <doc_id> N`, view the page image
  (`pdftoppm -r 120 -f N -l N -png`) and every figure crop. Do not skip viewing images for tables.
- Confidential documents: content goes only into src.md / notes.md. Your final reply carries counts only.
- Final reply (≤ 6 lines): pages written, tables, fig blocks, `[待確認]` count, remaining FAIL lines by check for
  your pages, notes.md gate issues count.
