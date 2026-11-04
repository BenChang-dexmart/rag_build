# Codex worker: Graph-1 edge extraction for documents: {DOCS}

**Role: implementing developer for this task (same role as the Reason-1 rounds and the other Graph-1 workers), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Data extractor: data extractor. Write ONLY `eval/graph1/parts/<doc_id>.jsonl` for the documents listed above (one file per document; if the file exists, keep its valid edges and extend). Do not edit code or any other file. No git commit. Other workers handle other documents in parallel.**
Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl.

Spec: docs/MILESTONES.md "## Graph-1". Sources: `corpus_v3/<doc_id>.md` (cleaned manual text, tables as Markdown) and `corpus_v3/<doc_id>.md.pagemap.json` (line → PDF page). Table locations per document: `eval/graph1/g0_audit.json` "documents" (alarm / io / protection / protocol pages) — use as a starting map, but read the whole document's relevant chapters.

## What to extract (troubleshooting knowledge, every row of every relevant table)
- Alarm / fault tables: alarm code and/or LED blink pattern → alarm name → cause(s) → remedy / check items. One edge per fact: `indicated_by` (alarm → blink), `caused_by` (alarm → cause), `check` (cause or alarm → check item), `triggers` (protection condition → alarm), `reset` (alarm → reset method) .
- I/O signals: signal name → function, states and their effect (`function`, `state_effect`), e.g. EBRAKE ON = motor not allowed to run; STOP MODE input → stop behaviour.
- Protection conditions: protection → trigger condition with values/times (`triggers`).
- Protocol behaviour: broadcast → no reply, exception codes (01h/02h/03h/04h…) → meaning, response timing, error frames, MIT-mode gains / limits, CANopen EMCY codes → meaning (`means`, `behaviour`).
- Parameter interplay only when the text states it (`related_param`: parameter → parameter or → behaviour). Do NOT copy whole parameter tables: Lookup-2 (index/lookup_v3.jsonl) already holds them.

## Record format (one JSON object per line)
{"src":{"kind":"alarm|blink|signal|protection|protocol|param|cause","key":"<normalized key>","product":"<series lowercase, e.g. m1, dev, ev, bvp, afs, lc1, omx, oms1, oms2, rms1, canopen, cia402>"},
 "rel":"indicated_by|caused_by|check|triggers|reset|function|state_effect|means|behaviour|related_param",
 "dst":{"kind":"blink|cause|check|condition|state|behaviour|meaning|param|alarm","key":"<short normalized key>"},
 "text":"<one sentence in the document's language stating this fact>", "doc_id":"...", "page":<int PDF page>, "quote":"<verbatim text from that page>",
 "aliases":["<other ways a customer names the src: e.g. 閃 5 下, 閃爍5次, flashes five times, AL-05, 5 號>"]}
Key normalization for src.key: `alarm:<int>`, `blink:<int>` (or `blink:<pattern>` e.g. `blink:long2-short3`), `signal:<UPPERCASE, letters+digits only>` (STOP MODE → signal:STOPMODE), `param:<as lookup_v3 writes it, e.g. 03-13>`, `protocol:<short-kebab>` (protocol:broadcast, protocol:exception-02h, protocol:emcy-2310), `protection:<short-kebab>`.

## Quote rules (the build drops any edge that fails)
- `quote` must appear verbatim on that page (whitespace-insensitive). Keep it SHORT: the table row or the one or two sentences that state the fact (normally under 200 characters). Never quote a whole section.
- Page = PDF page from pagemap. If a table row spans pages, use the page holding the quoted row.

## Done when
Every relevant table row in your documents has its edges. Self-check before finishing: run
`DEXRAG_MVP=3 python3 -c "import json,graph1; [print(f, sum(1 for l in open(f) if l.strip()), sum(1 for l in open(f) if l.strip() and not graph1.valid(json.loads(l)))) for f in {FILES}]"`
(prints edges and invalid-quote count per file) and fix invalid quotes until 0.
Final message: per document, edge count by rel, and invalid count (must be 0).
