# Independent dimension-label reader <N>

Run this brief separately for reader 1 and reader 2. Each reader receives only
this brief, `worklist.json`, `VOCAB.md` and the images referenced by the worklist.
Do not read the other reader's output or discuss interpretations with them.

Inspect every worklist table and its referenced crop or page image. Associate
each existing value row with the dimension arrow or feature in the drawing.
Use the worklist's `language` and the exact closed vocabulary in `VOCAB.md`.
If the geometry, view orientation or association is unclear, output JSON null.
Do not infer a feature from the magnitude of a value or from another product.

Write `corpus_v3/dimlabels/read<N>.json` as a JSON array with exactly one entry
per worklist row. Keys must be exactly `doc`, `fig`, `row`, `label`:

```json
[{"doc": "example-en", "fig": "p2-f1", "row": 1, "label": "overall width"},
 {"doc": "example-en", "fig": "p2-f1", "row": 2, "label": null}]
```

Copy the row identity exactly. `row` is one-based within a figure, continuing
across tables if a figure has multiple tables. Read the existing printed labels
as context; the merge preserves them. Choose one vocabulary label or null for
each row. Never output measured numbers, units, explanations, confidence,
additional fields, or the `[判讀]` prefix. Identity fields may contain digits.
Do not modify Markdown, images, indexes, vocabulary or the other read file.

The merger keeps only identical non-null labels from the two independent reads.
Missing entries count as null; differing reads leave the editable label empty.
The merger checks that every row's numbers remain exactly unchanged. The PM
reviews ten random retained labels against the images before the next step.
