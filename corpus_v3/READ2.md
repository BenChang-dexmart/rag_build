# Raster figure second read (Codex, one document per job)

You read raster figure images and list the values printed in them. Your list is compared mechanically with another
reader's list, so read independently and exactly.

- The job prompt names `<doc_id>` and your working directory `/data/Dexmart/rag/corpus_v3/jobs/<doc_id>-read2/`.
- The figures to read are in `todo.txt` there: one figure id per line. The image is
  `/data/Dexmart/rag/corpus_v3/figs/<doc_id>/<id>.png`. View it carefully; small digits matter.
- For each id write `<id>.json` in your working directory: a JSON list of strings, one string per printed number or
  value-with-label, in reading order, exactly as printed (`"75.0"`, `"Ø32.62"`, `"4-M3"`, `"24V"`). Include every
  printed number: dimensions, pin numbers, voltages, times, bit widths, axis ticks. A figure with no printed numbers:
  `[]`.
- Also list every other printed text label (connector and signal names, block names, Chinese labels) as its own
  string, each occurrence separately.
- Do not open, list or read anything under `corpus_v3/src/`, `corpus_v3/jobs/<doc_id>/`, any `*.md` cleaned file,
  `gates/`, or any other `*.read2.json`. Do not read the PDF. Only the PNGs.
- Never open `/home/ben/dexmart-rag-sealed` or `/data/Dexmart/rag/eval/holdout*`. No network. No git.
- Final message: count of figures read, count with no numbers, any figure you could not read (id, reason).
