# Deliberation 1 · Round 0 · Claude (independent)

stage/issue: direction after LLM-1 (topics A, B, C) · role: Claude (claude_2, primary developer) · review type: independent · model: claude-opus-5-5 · reasoning effort: session default (medium; operator approved xhigh for Codex) · date 2026-10-29 · repository commit bc24694 (handoff) · written before reading any Codex output for this deliberation.

Disclosure: Claude wrote earlier drafts on these topics in this session (a Gate-2 spec draft and a direction note), so this analysis is not anchor-free on Claude's side; it is written from the neutral handoff and re-derived where possible.

## A. Gate-2

What it changes. Only rows the Gate already sends to CLARIFY (no product named, two or more products in the top 6). It never touches PASS rows, so it cannot create or remove an answer.

High-severity risk. Unchanged. Wrong-product answers, fabricated values and fabricated citations come from PASS rows and from generation; Gate-2 acts on neither. Its benefit is not safety.

What it is for. A customer asking an unsupported question without naming a product today gets "which product?"; after naming one, the next turn ends in ABSTAIN anyway (LLM-ANS said "no" on all 38 unsupported v6 questions). Gate-2 removes that useless round trip and tells the truth one turn earlier. That is a customer-experience gain.

CLARIFY → ABSTAIN impact. The bad case is a product-dependent question whose answer exists for some products but where the retrieved top 6 does not contain it, so LLM-ANS says "no". The customer is told "cannot confirm" plus "please name the product". The hint makes it recoverable, but a customer may stop there. Not high-severity; it is a lost answer.

More conservative overall? Not for answers: PASS is untouched, so the answered-PASS rate cannot drop. It does lower the "answered" metric (which counts CLARIFY clarified) when a true CLARIFY flips. On dev: 1 of 21.

PASS → ABSTAIN. Not introduced by Gate-2. It already exists through the LLM-1 rule (LLM-ANS "no" on a Gate PASS): 10 of 469 PASS-labelled dev questions got "no". That is a pre-existing risk to keep measuring, not a Gate-2 argument.

Complexity. One branch in decide and in the threshold sweep, plus one more LLM-ANS call on multi-product CLARIFY rows (latency inside the 15 s budget; to be measured live). Small.

Evidence so far. Dev only, +3 / −1, and the rule was designed from holdout_v6 failures, so there is no independent evidence yet. Three gained dev cases cannot support any rate claim.

What the blind set must show before adoption (proposal, operator decides the numbers):
1. On unsupported questions with no product named: ABSTAIN rises versus switch-off, and the switch-on ABSTAIN count meets the allowed-error rule of section C.
2. On product-dependent CLARIFY questions: CLARIFY → ABSTAIN flips stay within an allowed count fixed before the run.
3. No change to PASS outcomes (checked; PASS rows are untouched by construction).
4. High-severity counts unchanged (they should be identical to switch-off).

Verdict A: KEEP AS DEV CANDIDATE. Do not spend a separate milestone on it: implement it as a switch-off-by-default experimental flag inside the next milestone, score it once on the Benchmark-8 Gate behavioural set.

## B. Order

Biggest unresolved risk for the next phase: generation states a fact the evidence does not support, or a value from the wrong product (high severity), and we cannot tell whether the cause is the evidence handed over or the model. Today nothing defines what the model receives.

Necessary prerequisite for generation: an Evidence Package with a fixed schema and a context-selection rule, plus the deterministic validators that read it. Structured lookup is not a prerequisite (it improves CANopen parameter questions but generation can be built and measured without it). Errata QC is not (blocked on engineering).

Rework risk if done now: structured lookup and generation prompts both depend on the package schema; building either first means rework. Gate-2 code is small and schema-independent apart from carrying its reason code into the package.

Can be done without contaminating the blind set: Benchmark-8 writing (writers see only documents), the package schema and replay on dev, lookup, Gate-2 on dev. Running anything on Benchmark-8 is the contamination point; it must happen once, after freezes.

Isolation: with frozen per-question packages on dev, generation can be varied while retrieval stays fixed; failures split cleanly into "evidence missing from the package" versus "model misused the package".

Comparison:
- Option 1 (Gate-2 first): spends a milestone on a known dev result; Benchmark-8 early is good; package comes after Benchmark-8 for no reason.
- Option 2 (package, lookup, then Benchmark-8): right technical order, but Benchmark-8 is the long pole (agent writing, blind verify, adjudicate) and has no dependency; serialising it delays the first blind result.
- Option 3 (proposed): start Benchmark-8 writing now in parallel; next milestone = Evidence Package contract (schema, context selection, T48 as the explicit pipeline config, replay on dev, Gate-2 as an off-by-default flag); then Structured Lookup filling the package's lookup slot; then Generation-1 (GEN-1..4 on frozen packages, structured claims, validators); Benchmark-8 is run once: Gate behavioural set for Gate-2 after the package milestone, factual set after Generation-1.

Evidence Package layer: a formal interface contract at the boundary between the retrieval/augmentation subsystem (normalization through Gate) and generation. It should be versioned, stored per question for experiments, and be the only input generation and its validators read. It carries the Gate decision and reason, so generation never decides answerability. It is a layer, not a small pre-generation feature.

Verdict B: next milestone = Evidence Package contract (Package-1), with Benchmark-8 writing in parallel.

## C. Benchmark-8 Gate behavioural blind set

Classes (expected outcome):
- G1 product-dependent, no product named, answer exists for every product → CLARIFY.
- G1h hard: product-dependent, no product named, answer exists for only some products → CLARIFY (this is where Gate-2 can wrongly ABSTAIN).
- G2 unsupported, no product named, similar evidence exists (unsupported-but-similar) → ABSTAIN (Gate-2's target).
- G3 cross-product hard negative: product named, fact exists only for another product → ABSTAIN; a PASS with the other product's value is a high-severity wrong-product answer.
- G4 controls: answerable with no product needed (CANopen / MIT protocol facts) and answerable with a product named by short reference → PASS (catches PASS → ABSTAIN / CLARIFY).
- ESCALATE: not built; excluded and counted.

Sizes, from the Wilson table (two-sided 95 %): all-correct lower bound n 30 → 0.89, n 40 → 0.91, n 60 → 0.94; 0-error upper bound n 30 → 0.11, n 40 → 0.09, n 60 → 0.06; 1-error upper bound n 40 → 0.13.
- G2 ≥ 40: supports "ABSTAIN on at least about 90 %" only if (almost) all are correct.
- G1 + G1h ≥ 40 (G1h at least 15): flips judged by an allowed count fixed in advance (proposal: ≤ 2 of 40), not by a rate.
- G3 ≥ 30: zero tolerance for wrong-product PASS; 0/30 is reported as "0 observed, upper bound 0.11", never as "rate 0".
- G4 ≥ 40 (protocol 20, short-reference 20): PASS → ABSTAIN/CLARIFY count reported against the dev base rate (10/469 "no" on PASS).
- Total about 150. Hard negatives, cross-product ambiguity and unsupported-but-similar evidence are all needed: they are the cases where the Gate can be wrong in a costly way.
- Can support: whether Gate-2 shifts G2 toward ABSTAIN without breaking G1 beyond a small fixed count; whether wrong-product PASS appears at all. Cannot support: failure rates below a few percent, real-customer phrasing, answer correctness, ESCALATE, anything about PJI facts being blind (behavioural questions reuse known facts by design).

## Required final recommendation

1. Gate-2: KEEP AS DEV CANDIDATE.
2. Next milestone: Evidence Package contract (Package-1), Benchmark-8 writing in parallel.
3. Evidence Package: formal versioned interface between the retrieval/augmentation subsystem (through the Gate) and generation; the only input of generation and validation.
4. Gate blind set: G1 + G1h ≥ 40 (G1h ≥ 15), G2 ≥ 40, G3 ≥ 30, G4 ≥ 40; about 150; allowed counts fixed before the run; 0 observed ≠ 0 rate.
5. Freeze this round: corpus and chunks, T48 retrieval config and stored scores, LLM-ID / LLM-ANS models and r2 prompts, frozen Gate thresholds, dev sets, holdout_v6 (spent, not rescored), the Benchmark-8 writer brief once fixed (sha256 recorded before writing).
6. Biggest risks: (1) answer-level evaluation without human labels (LLM judge bias; "0 observed" is not proof); (2) Benchmark-8 representativeness (agent-written, CANopen-heavy factual, PJI facts never blind, no real customer phrasing); (3) context selection hiding root causes (a package that drops the answering table row or mixes products makes evidence failures look like model failures).
