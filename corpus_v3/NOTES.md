# corpus_v3 notes

## product registry (draft)

- ASCII aliases match at word boundaries, unchanged from corpus_v2. Bare English words can mis-route a question:
  - `dev` (developer, dev board, dev-board);
  - `ev` (electric vehicle, "ev" as a short form);
  - `M1`: also the name of a digital input terminal (`M0、M1、M2`) in the DEV/EV/AFS documents;
  - `RMS`: also "root mean square" (`Arms`, `rms` current);
  - `SDO`/`PDO`/`NMT` route to the `canopen` protocol docs.
  Aliases are drafts taken from page 1–4 of each spec sheet. They have not been reviewed.
- `canopen` and `cia402` are protocol documents (`"kind": "protocol"`), not products.

## documents

- These PDFs print a confidential/proprietary notice on page 1: CANopen zh and en, CIA402, OMS1, OMS2, OMX MIT, RMS1 spec sheet, RMS1 校正手法, BVP-COM-EN. `corpus.json` marks them `classification: confidential-notice`, `audience: internal` until the operator rules on them.
- `docs.json` language is the CJK/Latin ratio of pages 1–5. It was set by hand to `zh` for canopen-zh and omx-mit, whose many Latin protocol terms tip the ratio.
- ev-um is the same file (sha) as corpus_v2's EV user manual. Its text can be reused from `corpus_v2/src/ev.md`; only fig blocks need adding.
- dev-ss and bvp-ss-zh are newer revisions than corpus_v2's dev and bvp (different sha; dev has 7 pages, not 8), so the v2 text is not reusable as is.

## figure boxes

(Codex: record gate problems here with page and reason; do not edit gates.)
