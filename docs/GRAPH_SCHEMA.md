# Graph schema (Graph-1, Graph-R, Graph-R2)

Written by claude_2 on 2026-11-05 for MILESTONES "## Graph-R" item 4. It describes the graph files as built at commit d8540c1. The graph is a reusable store of manual facts for the reasoning route and a future data platform. It is not a graph database: it is a set of JSONL files with CSV exports.

## Files

| Graph | Builder | Output (gitignored) | Source data (in git) | Edges at d8540c1 |
|---|---|---|---|---|
| Graph-1 | `graph1.py` | `index/graph1.jsonl` | `eval/graph1/parts/<doc_id>.jsonl` (Codex/agy extraction, audited) | 2,417 |
| Graph-R | `graph_r.py` | `index/graph_r.jsonl`, `index/graph_r_report.json`, `index/graph_r_export/{nodes,edges}.csv` | derived by program from `index/lookup_v3.jsonl` and spec_v3 tables, plus manual pages | 2,389 |
| Graph-R2 | `graph_r2.py` | `index/graph_r2.jsonl`, `index/graph_r2_report.json`, `index/graph_r2_export/{nodes,edges}.csv` | `eval/graph1/parts_r2/<doc_id>.jsonl`, reproducible with `graph_r2.py --regenerate` | 817 |

Each build is reproducible from git. The version of a graph is the git hash plus the build date in its report.

Rebuild commands (run from `rag/`):
- `DEXRAG_MVP=3 python3 graph_r.py --build`
- `DEXRAG_MVP=3 python3 graph_r2.py --build`

Offline checks:
- `graph_r.py --offline --combined`
- `graph_r2.py --offline`

## Edge record (one JSON object per line)

| Field | Required | Meaning |
|---|---|---|
| `src`, `dst` | yes | Node objects, each `{kind, key, product?, id?}` |
| `rel` | yes | Relation type (see below) |
| `text` | yes | One English sentence stating the fact. It names only the source and target of this edge. The answer model reads this sentence as a premise. |
| `doc_id` | yes | Corpus document id (`corpus_v3/docs.json`) |
| `page` | yes | 1-based PDF page |
| `quote` | yes | Verbatim text from that page. A program checks that the quote appears on the page; edges that fail are not written. |
| `aliases` | yes (may be empty) | Other spellings used for linking a question to the node, e.g. `AL-01`, `P01-12`, `6040h` |
| `type` | Graph-R2 only | `A` = troubleshooting relation, `B` = parameter interplay |

## Node id rules

- `key` is `<kind-prefix>:<normalised name>`. Examples:
  - `alarm:5`, `blink:7`
  - `param:01-12`, `object:4605h` (hex is lower case, with an `h` suffix)
  - `bit:4605h.bit13`, `signal:net-x3`, `family:DEV`
- `product` is the product family in lower case (`dev`, `bvp`, `ev`, `lc1`, `m1`, `afs`, `omx`, `oms1`, `oms2`, `rms1`).
- Scope keys for protocol manuals:
  - `canopen` and `cia402` are protocol scopes, not products.
  - In `canopen-en` and `canopen-zh`, the product comes from the chapter that contains the page (DEV OD, M0X OD, BVP OD, OMSX OD). General chapters keep the `canopen` scope.
- A node is the pair (`product`, `key`). Merges never cross product families. The only exception is a family-wide manual, whose edges are copied into the protocol scope.
- `id` reuses the `lookup_v3` row id (`L00243`) or the spec_v3 model or family name. Range, default and unit stay in `lookup_v3`; they are linked by id, not copied.
- Bit nodes carry the parameter or object they belong to, so `Reserved` bits do not fan out across parameters.

## Node kinds

| Kind | Example key | Comes from |
|---|---|---|
| `alarm` | `alarm:7` | Graph-1, Graph-R2 |
| `blink` | `blink:3` | Graph-1, Graph-R2 |
| `cause` | full cause sentence or slug | Graph-1, Graph-R2 |
| `check` | full check or remedy sentence | Graph-1, Graph-R2 |
| `condition`, `state`, `behaviour`, `meaning` | sentence slugs | Graph-1 |
| `protection` | `protection:overcurrent` | Graph-1 |
| `signal` | `signal:busy-out`, `signal:net-x3` | Graph-1, Graph-R |
| `protocol` | `object:1400h` | Graph-1, Graph-R, Graph-R2 |
| `param` | `param:09-16` | Graph-R, Graph-R2 |
| `symptom` | `symptom:motor-not-rotating` | Graph-R2 |
| `family`, `model` | `family:DEV`, model name | Graph-R |

## Relation types

Graph-1 (2,417 edges):

| `rel` | Pattern | Edges |
|---|---|---|
| `indicated_by` | alarm → blink | 256 |
| `caused_by` | alarm → cause | 402 |
| `triggers` | protection / alarm / signal → alarm or condition | 208 |
| `function` | signal → meaning / behaviour | 506 |
| `state_effect` | signal / state → state / behaviour | 150 |
| `behaviour` | protocol / protection → behaviour / state / condition | 366 |
| `means` | protocol / alarm → meaning / state / condition | 267 |
| `reset` | alarm → behaviour / check | 150 |
| `check` | alarm / cause / signal → check | 95 |
| `related_param` | protocol / param → param | 16 |
| `supports` | — | 1 |

Graph-R (program-derived, 2,389 edges):

| `rel` | Pattern | Rule | Edges |
|---|---|---|---|
| `maps_to` | protocol object → param | The object is the parameter's own address (Modbus EEP/RAM or CANopen index) printed in that parameter's row. Hex values inside editorial notes `[…]` are ignored. | 2,057 |
| `depends_on` | param / protocol → param | The description refers to another parameter: "set by", "format set by", "power-on default set by". A parameter's own registers never depend on itself. | 167 |
| `assigned_by` | signal → param | Only parameters inside the clause that states the assignment. A parameter's own name is never treated as a signal. `NET-Xn` rows keep `signal:net-xn`. | 89 |
| `mentions` | param → param | The description names another parameter without an assignment or dependency. | 48 |
| `has_model` | family → model | From spec_v3 tables | 28 |

Graph-R2 (manual-table extraction, 817 edges):

| `rel` | Pattern | Edges |
|---|---|---|
| `bit_meaning` | param / protocol → bit meaning; text taken from that bit's own `BitN=` cell | 479 |
| `may_indicate` | blink / symptom → alarm / cause / condition (worded as a possibility) | 184 |
| `effective_when` | param → param / condition ("only effective when 01-12 is 0, 2 or 3") | 129 |
| `combined_with` | param → param ("must be used together with 05-15") | 15 |
| `check` | symptom → check (condition and action kept as one sentence) | 10 |

## Invariants (checked by tests over the full build)

- Each edge's quote is on its cited page: 100 % for all three graphs.
- No self-reference: a parameter, or one of its own address objects, never `depends_on` or `mentions` itself.
- `assigned_by` targets come only from the assignment clause.
- No `maps_to` hex is taken only from an editorial note.
- `bit_meaning` text names no bit number other than its own and contains no corpus note.
- `cause:`, `check:` and `condition:` names, or their aliases, appear in the quote after case folding.
- Merges never cross product families.

## Known limits

- One Graph-R node has an upper-case product: `family:DEV`, `product: DEV`, from `dev-ss` `has_model`. Other `has_model` families are lower case. This is harmless for linking, which folds case, but should be normalised when the data platform imports the graph.
- CANopen `1400h` (RPDO1) and Modbus `1400h` (NET-IN) share one node key per product. There is a `ponytail:` note in `graph_r.py`. Add a protocol prefix to the key before any multi-step graph walk.
- A range such as `09-01 ~ 09-15` in one row yields edges to the two endpoints only. The parameters between them get their edges from their own `NET-Xn` rows.
- Graph-R2 coverage is narrow:
  - `effective_when` targets only `01-12` / `01-28`.
  - Troubleshooting relations come from 2 EV tables and the Modbus "no response" sections.
  - Symptom aliases are whole table cells, so casual wording, for example 「EV 馬達短暫運轉後停止怎麼辦」, does not link yet.
  - 8 manuals have no Graph-R2 edges: afs-ss-en, bvp-ss-en, canopen-zh, cia402, oms1-ss, oms2-ss, rms1-cal, rms1-ss-en.
- Graph-R and Graph-R2 are not used by the answer path. Reasoning-route use comes after the DEMO, behind a new flag.
