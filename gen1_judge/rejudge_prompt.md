# Generation-1 re-judge brief (item 12; fresh context; every adjudicated H1–H3 label is re-judged once)

Read the rubric `{RUBRIC}`, then `{BATCH}`. Each item has a `token`, the item content and `check`: the high-severity labels
(H1, H2, H3) to decide. You do not see anyone else's decision. Decide each listed label by the rubric from the item
content alone.

Write `[{"token": ..., "H1"|"H2"|"H3": bool, ..., "why": "<one short sentence>"}]` to `{LABELS}`. Return only the number
of items; quote nothing.
