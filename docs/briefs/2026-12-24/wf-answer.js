export const meta = {
  name: 'answer-when-in-manual',
  description: '手冊有答案就直接答：改寫與審查；另量放行後會不會答錯、還有哪些手冊有寫卻沒答',
  phases: [{ title: 'Measure' }, { title: 'Build' }, { title: 'Review' }],
}
const R = 'C:/data/Dexmart/rag', B = `${R}/docs/briefs/2026-12-24/answer-when-in-manual.md`
const COMMON = `Read first ${B} (the operator's new standard and the brief), ${R}/docs/briefs/2026-12-24/three-pms.md (rules for everybody; the lock tool C:/data/tmp/dx/sys1/pm/one.py) and ${R}/CLAUDE.md. Write everything you report in Traditional Chinese. Never read /data/*-sealed, never send CAN traffic, never push, never touch the GPU host or AWS, never edit manuals, the index or hr_registry.json. Offline results are never "verified on the host". While C:/data/tmp/dx/sys1/pm/PRIO exists the lock lets only tonight's tests through: exit 98 means run the same command again; do reading and writing meanwhile. `
const REPORT = { type: 'object', additionalProperties: false, required: ['summary', 'numbers', 'items', 'commands', 'not_checked'], properties: {
  summary: { type: 'string' }, numbers: { type: 'array', items: { type: 'string' } },
  items: { type: 'array', items: { type: 'object', additionalProperties: false, required: ['id', 'question', 'manual', 'got', 'verdict', 'cause'], properties: {
    id: { type: 'string' }, question: { type: 'string' }, manual: { type: 'string', description: 'what the manual prints, with document and page' }, got: { type: 'string' },
    verdict: { type: 'string', enum: ['right', 'partial', 'wrong', 'answer_in_manual_not_given', 'not_in_manual', 'needs_model', 'unclear'] }, cause: { type: 'string' } } } },
  commands: { type: 'array', items: { type: 'string' } }, not_checked: { type: 'array', items: { type: 'string' } } } }
const BUILT = { type: 'object', additionalProperties: false, required: ['commit', 'built', 'commands', 'open'], properties: { commit: { type: 'string' }, built: { type: 'string' }, commands: { type: 'array', items: { type: 'string' } }, open: { type: 'array', items: { type: 'string' } } } }
const CHECK = { type: 'object', additionalProperties: false, required: ['verdict', 'blocking', 'other', 'commands'], properties: { verdict: { type: 'string', enum: ['PASS', 'FAIL'] },
  blocking: { type: 'array', items: { type: 'object', additionalProperties: false, required: ['where', 'input', 'result', 'why_new'], properties: { where: { type: 'string' }, input: { type: 'string' }, result: { type: 'string' }, why_new: { type: 'string' } } } },
  other: { type: 'array', items: { type: 'string' } }, commands: { type: 'array', items: { type: 'string' } } } }

const measureHr = () => agent(COMMON + `Read-only measurement, no engine load. Question: if the table classes of hr.py (switches and node IDs, PDO mapping, table notes) are answered instead of handed over, how often is the model's checked answer right, and is any wrong? Find every stored reply that was handed over by hr.py or whose checked claims cite a registered table: the real-host records under ${R}/gpu_job/sys1/demo (accept-*, records-*; the request logs hold trace.llm_raw, the model's own output) and the stored development runs (see docs/briefs/2026-12-17/h1/result.md, docs/briefs/2026-12-20/model-value-verdict.md, docs/briefs/2026-12-20/release-int4.md for where they are; the serving model is Qwen3.8-27B-INT4). Prefer replies of that model; say which model each number is from. For every distinct question compare what the model's claims that pass the check said with what the manual prints (${R}/index_mvp3/chunks.jsonl, or corpus_v3/src). A stored llm_raw claim that the check dropped does not count as an answer; say how many are like that. Count right / partial / wrong; every wrong or partial one is listed with the row it misread. State what this sample cannot show. Scratch files go to C:/data/tmp/dx/sys1/tmp-hranswer/measure/.`,
  { label: '量:放行後會不會答錯', phase: 'Measure', schema: REPORT })

const measureMiss = () => agent(COMMON + `Read-only measurement, no engine load. Question: which customer questions do the manuals answer that the service did not answer? Take every distinct question of the real-host records of 2026-12-21 to 2026-12-24 (${R}/gpu_job/sys1/demo/accept-*, records-*, the newest reply per question) whose reply is no answer (not found, ask for the model, hand-over), and look the item up in ${R}/index_mvp3/chunks.jsonl under the words the manual would use, Chinese and English (also synonyms; for weight and ingress rating look in the PDFs' text of corpus_v3/src too). Leave out deliberately unclear test sentences, greetings, prices and orders, accidents, fault diagnosis, sizing and calculation, and typo tests, but say how many you left out per kind. For each question the manual answers: the page, and the cause, from the stored trace: search did not bring the passage; passage was there and the model did not use it; the model answered and the check dropped it (which rule); routed away before the search; asked for the model although all products print the same or the question names one; table rule of hr.py. Group the causes and rank them by number of questions; for the two largest say what general change could fix them, without special cases for a question and without loosening the check blindly. Scratch files go to C:/data/tmp/dx/sys1/tmp-hranswer/miss/.`,
  { label: '量:手冊有寫卻沒答', phase: 'Measure', schema: REPORT })

const build = () => agent(COMMON + `You build the change of the brief in the prepared worktree C:/data/tmp/dx/sys1/hranswer (branch sys-hranswer, on top of sys-detail2; index copies are in place). Read hr.py, desk.py (_layout, hr_handoff), flow.py, demo/server.py and deploy/worker.py, deploy/tickets.py, demo/static/index.html where they look at route "hr_handoff" before you edit, and the tests of hr. Smallest coherent change; keep the display of the table itself as it is. Commit on that branch with explicit paths, git -c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw, English message ending with these two lines:\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_012dYQRPtDcK6J1SUspjaFHq`,
  { label: '做:直接答並附原表', phase: 'Build', schema: BUILT })

const review = (b, again) => agent(COMMON + `You did not write this change; review it independently and read-only (your scripts go to C:/data/tmp/dx/sys1/tmp-hranswer/review${again ? '-2' : ''}/). Worktree C:/data/tmp/dx/sys1/hranswer, branch sys-hranswer, compared with sys-detail2; read the code and the brief yourself. Check: (1) switch off: replies, model requests and page text byte-identical to sys-detail2; (2) switch on: a checked answer keeps every word and citation and carries the right original table; no value appears that the check had dropped; (3) an unchecked one states no value, says plainly that the table is what the manual prints, and can still go to a person; (4) accidents, business, selection, sizing, diagnosis unchanged; follow-up turns keep their question; Chinese and English; (5) page, ticket and mail show it properly. Block only what this change causes and a customer would meet.${again ? ' This is the check after a repair of: ' + JSON.stringify(again) : ''} The builder's report, to be checked and not believed: ${JSON.stringify(b)}`,
  { label: again ? '複審:直接答' : '審:直接答', phase: 'Review', schema: CHECK, agentType: 'reviewer' })

const line = async () => {
  let b = await build(); if (!b) return { built: null }
  let c = await review(b)
  if (c && c.verdict === 'FAIL') {
    const fixed = await agent(COMMON + `Repair the blocking findings below in C:/data/tmp/dx/sys1/hranswer (branch sys-hranswer), each reproduced first, smallest change, new commit in the same form as the last one there (git log). Findings: ${JSON.stringify(c.blocking)}`, { label: '修:直接答', phase: 'Build', schema: BUILT })
    if (fixed) return { built: fixed, first: c, check: await review(fixed, c.blocking) }
  }
  return { built: b, check: c }
}
const [hr, miss, change] = await parallel([measureHr, measureMiss, line])
return { hr, miss, change }
