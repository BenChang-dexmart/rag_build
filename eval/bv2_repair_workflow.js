export const meta = {
  name: 'bv2-repair',
  description: 'BV2 repair: re-verify restored replacements, holdout top-up, independent audit of every new question, merge',
  phases: [
    { title: 'Repair', detail: 're-verify the 251 restored same-fact replacements' },
    { title: 'Write', detail: 'holdout top-up batches' },
    { title: 'Verify', detail: 'blind verifier, compare, adjudicate' },
    { title: 'SameFact', detail: 'same-fact pass for the top-up batches' },
    { title: 'Audit', detail: 'independent auditor per batch' },
    { title: 'Merge', detail: 'final files, sample, sheets' },
  ],
}

const R = '/data/Dexmart/rag'
const W = '/home/ben/dexmart-rag-sealed/bv2'
const T = 'python3 eval/bv2.py'
const SEALED = 'This batch may be holdout. Your final answer must contain only counts and question ids as the schema asks, never question text, topics, answers or evidence.'
const RUN = { type: 'object', properties: { code: { type: 'integer' }, out: { type: 'string' } }, required: ['code', 'out'] }
const COUNT = { type: 'object', properties: { rows: { type: 'integer' }, shortfall: { type: 'integer' } }, required: ['rows', 'shortfall'] }
const DONE = { type: 'object', properties: { done: { type: 'integer' } }, required: ['done'] }

const run = (cmd, label, phase) => agent(
  `In ${R}, run exactly this shell command once: \`env -u PYTHONPATH ${cmd}\`. Do not run anything else and do not open any file. Return its exit code and its full stdout.`,
  { label, phase, schema: RUN, model: 'haiku', effort: 'low' })

const ROLE = { 'customer new to the product': 'customer', 'system integrator writing CAN code': 'integrator',
  'distributor or sales contact': 'sales', 'maintenance technician': 'technician' }

function writerPrompt(b) {
  const roles = b.roles.map(r => `${r} (notes token role:${ROLE[r]})`).join('; ')
  const quotas = Object.entries(b.quotas).map(([k, v]) => `${k}: ${v}`).join(', ')
  const src = b.kind === 'nonanswerable' || b.kind === 'errata'
    ? `${W}/corpus.txt (the whole external corpus, sections headed "=== doc_id s<section_index> | title ==="; search it with grep / sed, it is large)`
    : `${W}/src/${b.batch}.txt (your assigned sections only, headed "=== doc_id s<section_index> | title ===")`
  const kindRules = {
    product: `All questions are about ${b.doc}, answered from one section of your source. Do not write cross-product comparisons.`,
    canopen: `All questions are answered from the CANopen sections in your source. For technical_identifier: name an object index, sub-index, parameter number, COB-ID, byte string or command code. In at least 5 of your technical_identifier questions write the identifier in a different notation from the document (e.g. document 6040h -> question 0x6040; document 0x706 -> 706h; document 07-23 -> 參數 0723 or P07.23) and add notes token doc_form:<the document's exact string, no spaces>; the doc_form string must appear in the evidence section and must NOT appear in the question.`,
    cross: 'Each question is about one PJI product (pji57, pji78 or pji106) where the other products have a different value for the same item, so retrieving the wrong product gives a wrong answer; or asks to compare two named products. category cross_product_disambiguation. forbidden_products = the PJI products whose values must not be used. Use product_registry.json aliases (drive names like OMJ1 / OMS1 / OMS2, written forms like pji-57, 57 那顆) in some questions.',
    nonanswerable: 'ambiguous (answerability ambiguous, gate CLARIFY): the question names no product or mode but the answer differs by product or mode; relevant = every candidate section (with evidence) across products. unsupported (answerability unanswerable, gate ABSTAIN, relevant []): a plausible customer question the corpus does not answer; grep corpus.txt to confirm it is truly absent, including near-miss sections that mention the topic without the answer. escalation (gate ESCALATE): customization, pricing, lead time, warranty claims, safety-critical use, or use beyond the specification; answerability unanswerable with relevant [] when no section covers it, or answerable with the spec sections when the spec exists but the decision needs a human.',
    errata: `Your assigned entries in ${R}/docs/pdf-issues-for-engineering.md are the "errata" list of batch ${b.batch} in ${W}/plan.json (ids in the "#" column). Read only those rows. For each entry write one question a customer would ask whose answer is the questionable value in the document; category known_errata, answerability answerable, gate ESCALATE, relevant = the document section that holds the questionable text (find it in corpus.txt), answer_key = the document value plus "勘誤 <entry id>: <the issue in a few words>".`,
  }[b.kind]
  return `You write benchmark questions for a customer-support retrieval system for Dexmart motor drives and joint modules (MILESTONES BV2 in ${R}/docs/MILESTONES.md, items 3-6; you need not read more of it).

Batch ${b.batch} (${b.set}). Write exactly these questions: ${quotas}. Read ONLY ${src}${b.kind === 'cross' || b.kind === 'product' ? ` and ${R}/product_registry.json (product names and aliases)` : ''}. Never run the retriever, never open eval/*.jsonl, reviews/ or any other benchmark file, and never look at other batches' files.

${kindRules}

Phrasing: write as a real customer in the role(s) ${roles}, alternating between them. Traditional Chinese first, some English mixed in, colloquial; vary how model names are written (PJI57, pji-57, 57 那顆, the drive name). Never copy a document sentence as the question. Each question tests a different fact; if your sections run out of distinct facts, write fewer and report the shortfall — never a duplicate.

Write one JSON object per line to ${W}/draft/${b.batch}.jsonl with exactly these fields:
- id: "${b.batch}-NN" (01, 02, ...)
- question, category (one of the quota categories above)
- answerability: answerable | ambiguous | unanswerable; expected_gate: PASS (answerable) | CLARIFY (ambiguous) | ABSTAIN (unsupported) | ESCALATE (escalation, known_errata)
- entities: {"identifiers": [identifiers exactly as written in the question: object indices, parameter numbers, CAN ids, byte strings, model or part numbers; never protocol names like MIT, SDO, CANopen], "products": [product ids named or implied: pji57 / pji78 / pji106]}
- relevant: [{"doc_id", "section_index" (int), "section_title" (from the header), "evidence": a verbatim substring of that section's text, at least 8 characters, that contains the answer}] — every section that answers it; [] when nothing does
- relevant_chunk_ids: [] (a program fills it)
- forbidden_products: product ids whose answer would be wrong here (e.g. a PJI57 question forbids pji78 and pji106); [] if none
- forbidden_doc_ids: []
- answer_key: the short correct answer
- notes: space-separated tokens: role:<token> and, where asked, doc_form:<string>

Then run \`cd ${R} && env -u PYTHONPATH ${T} check ${b.batch}\` and fix every reported problem until it reports 0 problems (at most 5 runs; the program checks fields, evidence substrings, evidence length, doc_form and identifiers). ${SEALED} Return rows written and shortfall against the quota.`
}

function verifyPrompt(b, ids) {
  const scope = ids ? `Verify only these ids: ${ids.join(' ')}. Update just those keys in ${W}/verify/${b.batch}.json (create it if missing), keeping other keys unchanged.` : `Verify every question and write ${W}/verify/${b.batch}.json.`
  return `You are a blind verifier for benchmark questions about Dexmart motor-drive documents. Read questions from ${W}/blind/${b.batch}.jsonl (id and question only). Search ${W}/corpus.txt (the whole external corpus; sections are headed "=== doc_id s<section_index> | title ==="; it is large, use grep / sed) for every section that answers each question. Do not run the retriever and do not open any other file (no drafts, no eval/ files, no reviews/).

For each question decide the set of sections that contain its answer: all of them, not just the best one. If the question names no product and the answer differs by product, list the candidate section of every product. If no section answers it (the corpus lacks the information, or it needs a human decision such as pricing or customization with no spec covering it), the set is empty.

${scope} Format: {"<id>": {"sections": [["doc_id", section_index], ...]}, ...}. ${SEALED} Return the number of questions you verified as done.`
}

function adjudicatePrompt(b, round) {
  const actions = round === 1
    ? '"keep" (with the correct full relevant list: each entry {"doc_id", "section_index", "section_title", "evidence": verbatim substring of at least 8 characters containing the answer}), "rewrite" (with "row": a complete corrected question object with all fields, same id, same category; use this when the question is ambiguous in a way it should not be, or its answer is wrong), "drop", or "unsettled" (only if the documents themselves leave it genuinely undecidable; these go to a human)'
    : '"keep" (with the full relevant list as above), "drop", or "unsettled". No rewrites in this round.'
  return `You are an independent adjudicator for benchmark questions about Dexmart motor-drive documents. You took no part in writing or verifying them. A writer and a blind verifier disagree about which sections answer some questions in batch ${b.batch}.

Read ${W}/dispute/${b.batch}.json (ids with the writer's and the verifier's section lists), the full questions in ${W}/draft/${b.batch}.jsonl, and the sections in ${W}/corpus.txt (headers "=== doc_id s<section_index> | title ==="; grep / sed). Do not run the retriever or open eval/ or reviews/ files.

For each disputed id, read the question and every section either side named, and decide one action: ${actions}. A section belongs in relevant only if it really contains the answer (for ambiguous CLARIFY questions: the candidate answer of each product). Write ${W}/adjudicate/${b.batch}.json as {"<id>": {"action": ..., ...}}, then run \`cd ${R} && env -u PYTHONPATH ${T} apply ${b.batch}\` and \`env -u PYTHONPATH ${T} check ${b.batch}\`; if check reports a problem in an id you decided, fix your decision file and run both again. ${SEALED} Return the number of ids you decided as done.`
}

const reverifyIds = out => ((out.match(/re-verify:(.*)/) || [])[1] || '').trim().split(/\s+/).filter(Boolean)

async function verifyBatch(b) {
  const ph = 'Verify'
  await run(`${T} strip ${b.batch}`, `strip ${b.batch}`, ph)
  await agent(verifyPrompt(b, null), { label: `verify ${b.batch}`, phase: ph, schema: DONE, model: 'sonnet', effort: 'high' })
  let c = await run(`${T} compare ${b.batch}`, `compare ${b.batch}`, ph)
  for (let round = 1; round <= 2; round++) {
    if (!/disputes [1-9]/.test(c.out)) break
    await agent(adjudicatePrompt(b, round), { label: `adjudicate ${b.batch} r${round}`, phase: ph, schema: DONE, model: 'sonnet', effort: 'high' })
    const a = await run(`${T} apply ${b.batch}`, `apply ${b.batch}`, ph)  // idempotent; prints ids to re-verify
    const ids = reverifyIds(a.out)
    if (!ids.length) break
    await run(`${T} strip ${b.batch}`, `strip ${b.batch}`, ph)
    await agent(verifyPrompt(b, ids), { label: `re-verify ${b.batch}`, phase: ph, schema: DONE, model: 'sonnet', effort: 'high' })
    c = await run(`${T} compare ${b.batch}`, `compare ${b.batch}`, ph)
  }
  return c.out
}


// Re-verify every question marked rewritten in batch b; disputes go to a fresh adjudicator (round 1 may rewrite once).
async function settlePending(b, ph) {
  let out = 'none'
  for (let round = 1; round <= 2; round++) {
    const p = await run(`${T} pending ${b.batch}`, `pending ${b.batch}`, ph)
    const ids = reverifyIds(p.out)
    if (!ids.length) break
    await run(`${T} strip ${b.batch}`, `strip ${b.batch}`, ph)
    await agent(verifyPrompt(b, ids), { label: `re-verify ${b.batch} r${round}`, phase: ph, schema: DONE, model: 'sonnet', effort: 'high' })
    const c = await run(`${T} compare ${b.batch}`, `compare ${b.batch}`, ph)
    out = c.out
    if (!/disputes [1-9]/.test(c.out)) break
    await agent(adjudicatePrompt(b, round), { label: `adjudicate ${b.batch} r${round}`, phase: ph, schema: DONE, model: 'sonnet', effort: 'high' })
    await run(`${T} apply ${b.batch}`, `apply ${b.batch}`, ph)
  }
  // anything still rewritten after two rounds is dropped by the workflow (item 8: at most 2 attempts)
  return out
}

function auditPrompt(b) {
  return `You are an independent auditor of benchmark questions for a customer-support retrieval system (Dexmart motor drives). You did not write, verify or adjudicate them. Your job is to catch wrong ground truth before a human samples it; default to skepticism.

Batch ${b.batch}: read ${W}/draft/${b.batch}.jsonl and ${W}/status.json (skip ids whose status is "dropped" or "unsettled"). Check every remaining question against ${W}/corpus.txt (sections headed "=== doc_id s<section_index> | title ==="; grep / sed). Do not run the retriever; do not open eval/ or reviews/ files.

A question fails if any of these is true:
1. A listed relevant section does not contain the answer (its evidence string is unrelated to what is asked, or only mentions the term without the answer).
2. answer_key is wrong or not supported by the evidence, or the question cannot be answered as the answer_key says.
3. An obvious answering section is missing (e.g. the same table repeated for another drive family that the question also covers).
4. Category or gate is wrong: ambiguous must truly depend on an unnamed product or mode; unsupported must truly be absent from the corpus (grep for it); escalation must need a human; known_errata must be a document error.
5. The question is unclear, copies a document sentence, or a doc_form token appears in the question or not in the evidence section.

For each failing question either fix it (action "rewrite" with "row": the complete corrected object, same id, same category unless the category itself was the error; prefer correcting relevant / answer_key over changing the question) or "drop" it if it cannot be made correct. Write ${W}/audit/${b.batch}.json as {"<id>": {"action": "rewrite", "row": {...}}} / {"<id>": {"action": "drop"}} ({} if all pass). Then run \`cd ${R} && env -u PYTHONPATH ${T} apply ${b.batch} audit\` and \`env -u PYTHONPATH ${T} check ${b.batch}\`, fixing until check reports 0 problems. ${SEALED} Return counts: checked, rewritten, dropped.`
}
const AUDIT = { type: 'object', properties: { checked: { type: 'integer' }, rewritten: { type: 'integer' }, dropped: { type: 'integer' } }, required: ['checked', 'rewritten', 'dropped'] }

const all = args.batches
const topup = all.filter(b => (args.topup || []).includes(b.batch))

phase('Repair')
const repaired = await pipeline(all.filter(b => !topup.includes(b)), b => settlePending(b, 'Repair'))

const written = await pipeline(topup,
  b => agent(writerPrompt(b), { label: `write ${b.batch}`, phase: 'Write', schema: COUNT, model: 'sonnet', effort: 'high' }),
  async (w, b) => ({ batch: b.batch, written: w, verify: await verifyBatch(b) }))

if (topup.length) {
  phase('SameFact')
  await run(`${T} overlap`, 'overlap', 'SameFact')
  await agent(`You check new holdout benchmark questions for facts already tested elsewhere (MILESTONES BV2 item 8 in ${R}/docs/MILESTONES.md). Your batches: ${topup.map(b => b.batch).join(', ')}.

Read: ${R}/eval/benchmark_v1_dev.jsonl and ${R}/eval/holdout_v1.jsonl (dev now), every draft ${W}/draft/bv2-*.jsonl and ${W}/draft/ho3-*.jsonl, ${W}/status.json (ignore ids with status "dropped") and ${W}/overlap.json. Do not run the retriever.

A question in your batches must be replaced if it tests a fact (the same value of the same item of the same product, or the same procedure step) already tested by any dev question (v1 or bv2-) or any other holdout question, or if overlap.json lists it. Write a replacement (same category, gate, answerability; a fact no question tests; from ${W}/src/<batch>.txt, or ${W}/corpus.txt for ${topup.filter(b => b.kind === 'nonanswerable').map(b => b.batch).join(', ') || 'none'}; all fields as in existing rows, notes keeping the role token) or "drop" if none is left. Write ${W}/samefact/<batch>.json ({} if nothing to replace), then run \`cd ${R} && env -u PYTHONPATH ${T} apply <batch> samefact\` and \`env -u PYTHONPATH ${T} check <batch>\` until 0 problems. ${SEALED} Return the number replaced or dropped as done.`, { label: 'same-fact top-up', phase: 'SameFact', schema: DONE, model: 'sonnet', effort: 'high' })
  await pipeline(topup, b => settlePending(b, 'SameFact'))
}

phase('Audit')
const audited = await pipeline(all,
  b => agent(auditPrompt(b), { label: `audit ${b.batch}`, phase: 'Audit', schema: AUDIT, model: 'sonnet', effort: 'high' }),
  async (a, b) => ({ batch: b.batch, audit: a, settle: await settlePending(b, 'Audit') }))

phase('Merge')
await run(`${T} drop_pending`, 'drop pending', 'Merge')
await run(`${T} drop_overlap`, 'drop overlap', 'Merge')
const merged = await run(`${T} merge`, 'merge', 'Merge')
if (merged.code === 0) {
  await run(`${T} sample`, 'sample', 'Merge')
  await run(`${T} sheet`, 'sheet', 'Merge')
}
return { repaired, written, audited, merged: merged.out }
