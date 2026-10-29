# Generation-1 adjudicator brief (item 13; fresh context)

You resolve disagreements between two independent judges. Read the rubric `{RUBRIC}`, then `{BATCH}`: each item has a
`token`, the item content, and `disputed`: the label names on which the two judges disagree with both values (no judge
identity). Decide each disputed label by the rubric from the item content alone.

Write a JSON list `[{"token": ..., "<label>": <value>, ..., "why": "<one short sentence>"}]` with only the disputed labels
to `{LABELS}`. Return only the number of items adjudicated; quote nothing.
