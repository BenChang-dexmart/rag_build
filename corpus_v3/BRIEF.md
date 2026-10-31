# corpus_v3 cleaning brief (Codex, one document per job)

You clean ONE PDF manual into one Markdown source file for Dexmart's drive customer-support RAG. Values must stay
verbatim; an answer bot will quote them to customers. A mechanical checker (`verify.py`) decides when you are done.

## 1. Your job

The job prompt names `<doc_id>`. Your working directory is `/data/Dexmart/rag/corpus_v3/jobs/<doc_id>/`.

- Write `src.md` in that directory (the cleaned document). It is visible to the checker as
  `/data/Dexmart/rag/corpus_v3/src/<doc_id>.md` (a symlink). If `src.md` already has content, continue from it; do not
  start over.
- Write `notes.md` in that directory: every `[待確認：…]` item, every place where the PDF looks wrong but was kept
  verbatim (page, verbatim text, why), every gate entry you think is wrong (page, reason), and every place where
  `verify.py` demands something you believe is wrong (page, the FAIL line, reason).
- Scratch files (page images, text dumps) go under `/tmp/v3_<doc_id>/`.
- Do not write anywhere else. Do not edit `verify.py`, `gen_gates.py`, `build.py`, `gates/`, `waivers/`, `figs/`,
  `docs.json`, `corpus.json`, `product_registry.json`, `test/`, or other jobs' directories. No git commands.
- Never open `/home/ben/dexmart-rag-sealed` or anything matching `/data/Dexmart/rag/eval/holdout*`.
- Never create or edit any `*.read2.json` file and never read one. Another job reads raster figures independently.
- Do not run docling, `gen_gates.py` or `build.py`. No network. No pip installs.

The PDF path, page count and language are in `/data/Dexmart/rag/corpus_v3/docs.json` (path relative to `corpus_v3/`).
Read `/data/Dexmart/rag/corpus_v3/README.md` once: it defines the gate files and the fig block format.

## 2. Tools

- `pdftotext` (`-raw`, `-layout`, `-bbox`, `-f/-l`), `pdftoppm -r 120 -f N -l N -png` (page image; view it),
  `pdfinfo`, `python3` (stdlib).
- `python3 /data/Dexmart/rag/corpus_v3/verify.py --show <doc_id> <N>`: page N's body text (write it), its figure text
  (not body; goes only into fig blocks), and its figures (id, bbox, raster, crop PNG path).
- `python3 /data/Dexmart/rag/corpus_v3/verify.py <doc_id>`: the checker. Exit 0 = done.
- Figure crops: `/data/Dexmart/rag/corpus_v3/figs/<doc_id>/<id>.png`. View them.

## 3. File format (`src.md`)

- UTF-8, LF, no tabs, NFC.
- Every PDF page starts with its own line `<!-- page N -->`, N = 1..last, every page present, ascending. Nothing but
  blank lines before `<!-- page 1 -->`. Content goes under the page where it is printed. A paragraph, list or table
  that continues onto the next page is cut at the break and continued after the next marker.
- Headings: `## ` level 1, `### ` level 2, `#### ` level 3, `##### ` level 4. No `# `. No other line starts with `#`.
- Page 1 starts with the cover / title lines as printed (one line each, verbatim, no heading), then the content.
- Tables: GitHub pipe tables; header row, separator row `|---|---|…|`, data rows, same cell count in every row; blank
  line before and after; `|` inside a cell is `\|`; the printed table title is a paragraph line directly above it
  (unless it is a heading).
- `[待確認：<short reason>]` goes directly after the uncertain text, never instead of it.
- No code fences, no HTML except `<br>` in table cells, page markers and fig block markers.

## 4. Cleaning rules (apply literally)

**R1 Text layer decides characters; the page image decides layout.** Every character you write in the body comes from
the PDF text layer of the same page (exceptions: Markdown syntax, `<br>`, `[待確認：…]`, the glyph table, fig block
markers and `[圖]`). Use the page image for reading order, which cell a value belongs to, row and column structure,
and what a glyph is. If image and text layer disagree on a value, write the text-layer value plus
`[待確認：image shows …]`.

**R2 Never rewrite.** No summarising, translating, paraphrasing or correcting: keep typos, wrong values, odd units
(`mm2`, `℃`, `Ω`, `us`, `+/-`), full/half-width punctuation, date formats, spaces as printed, version tags inline.
English documents stay English; Chinese stay Chinese. Never translate between the two language versions.
A value that contradicts another value on the page (binary vs hex, sum vs parts) stays as printed plus
`[待確認：…]`; never fix it (spot check 2026-11-01: dev-com-en p44 binary was silently corrected).

**R3 Drop exactly these:** (a) running header/footer (outside `gates/<doc_id>/layout.json` `crop`; the checker flags
leftovers), (b) the table of contents pages (TOC lines and the word 目次/目錄/Contents; content after the TOC on the
same page is kept), (c) dot leaders: a run of 3+ `.` used as a leader becomes one space, (d) bullet glyphs (item
becomes `- `), (e) a decorative ■ before a heading. Nothing else. Text printed twice stays twice.

**R4 Glyph table** (Private Use Area characters; confirm against the image). Bullets U+F03C/F09F/F097/F0B7 → `- `
item; U+F06E decorative ■ → removed; U+F081–F086 → ①–⑥ in model-code legends; U+F081 → ○ and U+F0CE → × in validity
tables with a `○: 有效` / `×: 無效` legend; U+F0A3 → □ and U+F0AF → ◇ as placeholders in model numbers. Any other
U+E000–U+F8FF → `[待確認：glyph U+XXXX]`. The checker rejects PUA characters.

**R5 Headings.** If `gates/<doc_id>/headings.json` has entries, your headings must match them: same order, level and
page; title text as printed in the body (`<number as printed> <title as printed>`, e.g. `### 2.1. 產品確認`). Level =
number depth. Unnumbered bold stand-alone sub-titles and bold table titles directly above a table may be headings one
level deeper than the numbered heading above (max `#####`). Run-in labels (`NOTE`, `相關參數`, `例:`, `Example:`) are
paragraph text. `NOTE … body … vs TOC` lines from the checker are information only. If `source` is `none`, use the
printed section titles as `##`/`###`.

**R6 Tables.**
- (a) Merged cells: write the merged value into every cell it spans, row-wise and column-wise, also across a page
  break. A cell empty in the PDF stays empty; `-` stays `-`. After writing a table, look at every empty cell in it
  again on the page image: if the PDF cell is part of a merged region (e.g. one range printed across two register
  rows), fill it. A merged value left in only one row loses data (pilot 2026-11-01: lc1-com 4604h range). Typical
  merged cells: a condition / use-condition column shared by several command rows (ISTOP and JG), a description with
  the option list shared by a run of parameters (09-01 … 09-15, also across a page break). (Spot checks 2026-11-01:
  lc1-com p24, dev-com-en p28–29 and p41.)
- (b) Multi-line cells: deliberate breaks (list items, `0: …`/`1: …` options, separate sentences) join with `<br>`;
  breaks caused by column width join with nothing between CJK characters and one space between Latin words/numbers;
  a hyphenated token split at a line end is rejoined without a space.
- (c) Two-level headers: flatten to one row, cells `upper / lower`.
- (d) A nested table in a cell: nested rows joined by `<br>`, nested cells separated by one space, nested header first.
- (e) Two halves of one table side by side with identical headers: one table, rows ordered by the first column.
  Different tables side by side: separate tables, left before right, top before bottom.
- (f) A table continued on the next page: repeat the header row after the next page marker (once). A row split by
  the break: the part printed on each page is its own row on that page; copy every identifying cell (index,
  register, ID, setting/mode, parameter no., field/parameter name: all cells that tell which row this is) to the
  second part, not only the first column; merged cells spanning the break are copied to both pages. Text that
  continues a cell of the split row stays in that row's second part, before the next row (pilot 2026-11-01:
  dev-com-en p12–p14 second parts had only the register).
- (g) Rebuild every table from the page image, cell by cell. `pdftotext` order is often scrambled in multi-column
  tables. `gates/<doc_id>/tables.json` lists the tables each page must have (C8 counts them).
- (h) Register / object-dictionary tables (Index, Sub-index, Name, Type, Access, PDO, Default, Range, Unit …): every
  row keeps its own index and sub-index, even when the PDF prints the index only once for a group (R6a).

**R7 Figures (decision 22: figures become text).** Every figure in `gates/<doc_id>/figures.json` gets exactly one fig
block on its page, at its place in reading order:

```
<!-- fig doc_id=<doc_id> page=<N> id=<id> kind=dimension|wiring|waveform|other -->
[圖] <caption printed on the page, or the heading text above the figure>
<extracted content>
<!-- /fig -->
```

- `kind`: `dimension` = mechanical / outline drawing with sizes; `wiring` = connector pinout, wiring or circuit
  diagram; `waveform` = timing chart, waveform, curve; `other` = photo, block diagram, frame layout, logo, anything else.
- Extracted content, by kind:
  - `dimension`: a pipe table `| 尺寸 | 值 |` (English docs: `| Dimension | Value |`) with one row per printed
    dimension. First cell = the label printed next to the value if any (e.g. `Ø`, `M3`, `4-Ø3.4`), else empty; second
    cell = the value exactly as printed (`75.0`, `23.46`, `Ø32.62`). Add every printed note line (material,
    tolerance, units) as plain lines after the table.
  - `wiring`: a pipe table of connections, one row per pin / terminal / wire, columns using the labels printed in the
    figure (e.g. `| Pin | Signal |`, `| 端子 | 線色 | 訊號 |`), values exactly as printed. Circuit / connection
    diagrams: one row per pin or terminal, with a column for the parts and ratings drawn on that pin's line (resistor,
    fuse, voltage, current, `*120R …` notes), so every value stays tied to its pin. Every printed label goes in,
    including block names (`EtherCAT HOST`, `CANBUS Host`) and labels printed more than once: each occurrence gets
    its own row (pilot 2026-11-01: m1-ss p4-f1 dropped the second `120R` terminator and listed ratings unattached).
  - `waveform` and `other`: every printed label and value in the figure as plain lines, in reading order (axis names,
    signal names, times, levels, frame field names and bit widths). A figure with no printed text (photo, logo):
    the `[圖]` line alone.
- Vector figures (raster=false): every number, every ASCII token of 2+ characters and every CJK run you write in the
  block must be printed inside that figure's box (C11). Words of a table header row are free (only their numbers are
  checked). So write only what is printed; no descriptions of your own.
- Raster figures (raster=true; no text layer): read the crop PNG carefully, zoom if needed, and write the values you
  see. `verify.py` will report `C11 … read2.json is missing` for raster blocks that carry values: that FAIL is
  expected and is resolved by another job; ignore it. Write values exactly as printed (`75.0` stays `75.0`).
- Never write a bag or sorted list of numbers or words to satisfy C11. A block must read as the figure: rows tied to
  pins, terminals, dimensions or signals. If C11 still disagrees with the second read after a careful reread, keep
  your faithful transcription and record the figure in notes.md gate issues (2026-11-01: dev-um-en p10-f1).
- Figure text never appears in the body. Body text never goes into a block. `verify.py --show` tells which is which.
- Formulas that are body text: one paragraph line each, in visual order, with text-layer characters; a stacked
  fraction becomes `numerator/denominator`, adding only `/` and parentheses.

**R8 Spaces.** Never remove spaces in body text or tables. Real spaces such as `± 0.5 %` stay.

**R9 Notes and cross-references.** `NOTE`, `WARNING`, `CAUTION`, `注意` stay as the first word of their paragraph.
Cross-reference text stays as printed, including unbalanced quotes and dangling `請參閱` / `refer to`.

**R10 When in doubt:** write what the text layer says, add `[待確認：<reason>]`, record it in notes.md. Do not guess.
Do not leave content out.

## 5. Work order

1. `python3 /data/Dexmart/rag/corpus_v3/verify.py <doc_id>` once to see the starting state.
2. Page by page: `pdftotext -raw` and `-layout` for page N, view the page image, `verify.py --show <doc_id> N`, view
   each figure crop, write the page.
3. After every ~10 pages and at the end, run `verify.py <doc_id>` and fix every FAIL in `src.md`:
   `C1` page markers; `C2` forbidden content, header/footer, table shape; `C3` characters missing or not on the page;
   `C4` number wrong or missing; `C5` heading order/level/page; `C7` fig block shape or caption; `C8` a listed table is
   missing; `C9` a word not printed on that page; `C10` a cell under the wrong column; `C11` figure content not
   printed in that figure; `C12` a figure without a block.
4. If a FAIL cannot be fixed without breaking R1/R2 (the gate is wrong: e.g. body text inside a figure box, a table
   docling counted that is not a table), do not work around it: leave the content correct, and record page, FAIL line
   and reason in notes.md under `gate issues`. Claude adds waivers.
5. Done = `verify.py <doc_id>` prints only the expected raster `read2.json is missing` FAILs and the FAILs listed in
   notes.md `gate issues`.

## 6. Final message (counts only, no document content)

pages; headings; tables; fig blocks by kind; raster blocks with values; dimension/wiring blocks holding only the `[圖]` line; `[待確認]` count; remaining FAIL lines by check
(C-code: count); notes.md `gate issues` count; anything that blocked you.
