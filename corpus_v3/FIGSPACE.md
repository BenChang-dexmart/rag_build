# Narrow fix job: split words inside fig blocks (2026-11-02)

This job overrides the full-clean task in BRIEF.md §1 and §4. BRIEF.md §1 (where you may write, what you must not
open or run), §2 (tools) and §3 (file format) still apply. Do not re-clean the document.

Task: inside fig blocks only (between `<!-- fig ... -->` and `<!-- /fig -->`), remove the spaces that the PDF text
extraction put inside one word or one label, for example `C N5` -> `CN5`, `GN D` -> `GND`, `Pin N o .` -> `Pin No.`,
`Ou t` -> `Out`, `類 比 輸入` -> `類比輸入`, `外 部 電位 器` -> `外部電位器`.

Rules:
- Only delete space characters. Never add, delete, change or reorder any other character. For every line you change,
  the line with all spaces removed must equal the original line with all spaces removed.
- Keep a space that the figure prints between two separate words or values (`20k, B Type`, `A1 , A2` may keep the
  space after the comma). When unsure, view the figure crop or page image; if still unsure, leave the line as is.
- Body text (outside fig blocks) is out of scope. Do not touch it.
- When done, `python3 /data/Dexmart/rag/corpus_v3/verify.py <doc_id>` must exit 0.
- Write to notes.md: a heading `## FIGSPACE 2026-11-02`, then the number of changed lines and any line you left
  unchanged on purpose because you were unsure (page, line).
