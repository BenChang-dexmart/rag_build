export const meta = {
  name: 'rag-ask-series-shrink-and-detail',
  description: '先問系列縮小版；反問細節與「您是指 X 嗎」：各一人實作、另一人審查',
  phases: [{ title: 'Build' }, { title: 'Review' }, { title: 'Repair' }],
}
const R = 'C:/data/Dexmart/rag', B = `${R}/docs/briefs/2026-12-24`
const RULES = `Python ${R}/.venv/Scripts/python.exe with PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 (engine: DEXRAG_MVP=3 DEXRAG_ROUTE=rule). Only the test files the change touches, never the whole suite; the laptop has little memory: one test process of yours at a time, stop under 1.2 GB free RAM. No git stash, never open /data/*-sealed, no host, AWS, network or push, no merge, no change to manuals, index, thresholds or existing prompts, no special case for one question, nothing about Simplified Chinese, no robot or CAN commands. Do not spawn agents. Report in Traditional Chinese.`
const COMMIT = `Commit on the branch with explicit paths, git -c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw, English message ending with these two lines:
Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012dYQRPtDcK6J1SUspjaFHq`
const BUILT = { type: 'object', required: ['commit', 'built', 'commands', 'open'], properties: { commit: { type: 'string' }, built: { type: 'string' }, commands: { type: 'array', items: { type: 'string' }, description: 'command and the last line it printed' }, open: { type: 'array', items: { type: 'string' } } } }
const VERDICT = { type: 'object', required: ['verdict', 'blocking', 'other', 'commands'], properties: { verdict: { enum: ['PASS', 'FAIL'] },
  blocking: { type: 'array', items: { type: 'object', required: ['where', 'input', 'result', 'why_new'], properties: { where: { type: 'string' }, input: { type: 'string' }, result: { type: 'string' }, why_new: { type: 'string' } } } },
  other: { type: 'array', items: { type: 'string' } }, commands: { type: 'array', items: { type: 'string' }, description: 'command and the last line it printed' } } }
const BAR = `Only a fault this change adds, that a customer could plausibly meet, blocks: a lost question, a wrong answer, a loop, a dead end, a missing safety line, a clear question asked back, an error. Wording and rare phrases go to "other". When the listed checks are done, stop; add none outside them. You did not write the change; the worktree is read-only for you, scratch only in the folder named.`
const series = async () => {
  const W = 'C:/data/tmp/dx/sys1/askseries', S = 'C:/data/tmp/dx/sys1/tmp-askseries'
  const built = await agent(`Work only in the git worktree ${W} (branch sys-askseries, now a05d9af). The brief is ${B}/askseries-shrink.md; follow it as written, it is the last attempt at this feature, so make it smaller and simpler, not longer. Work within 25 minutes. ${RULES} ${COMMIT}`, { label: 'build:series', phase: 'Build', schema: BUILT })
  if (!built) return { built, check: null }
  const check = await agent(`Review of the smaller version of "ask for the series first" of the Dexmart customer-service look-up, worktree ${W} (git diff master...HEAD; the last commit is the shrink). Brief with the property it must hold: ${B}/askseries-shrink.md. Scratch: ${S}/review-3/. Finish within 20 minutes. Run, do not only read; reuse ${S}/review-2 (talk.py, s.json, s2.json, lost.py, cmpall.py) and ${S}/review-same (drive.py).
Check: (1) the waiting question is never lost: the sentences of the second review and at least 60 replies of your own (a series, a model, all series, unclear, a counter-question, a remark, 好 / OK, thanks, asking for a person, an accident report, English), each followed by "DEV" and by 全部系列 / All series; a reply that is really a question of its own must be answered as such; no loop: at most two ask-backs before the hand-over; (2) a wrong reading of "all series" only ever answers the waiting question; (3) the safety line stays on every turn of a question that may report an accident; (4) DEXRAG_S1ASK=0 equals master, and questions that name a model or protocol are the same (first and edge sets are enough); (5) after a series was picked no value of another series appears; (6) the tests named in the brief pass. ${BAR} ${RULES}`, { label: 'review:series', phase: 'Review', schema: VERDICT })
  return { built, check }
}
const detail = async () => {
  const W = 'C:/data/tmp/dx/sys1/detail', S = 'C:/data/tmp/dx/sys1/tmp-detail'
  const ask = `Work only in the git worktree ${W} (branch sys-detail, from sys-askseries a05d9af). The specification is ${B}/ask-detail-spec.md with ${B}/ask-typo-addendum.md, which goes first where they differ; prototypes in ${S}/judge/. The operator waits for this: customers write typing errors and vague questions and today only read "not found". Build both parts, the smallest code that does it, two commits. Work within 50 minutes; if the second part cannot be finished in that time, commit the first and say so. ${RULES} ${COMMIT}`
  const look = extra => `Review of "ask back when nothing was found" (one concrete detail; 您是指 X 嗎) of the Dexmart customer-service look-up, worktree ${W} (git diff a05d9af...HEAD). Specification: ${B}/ask-detail-spec.md with ${B}/ask-typo-addendum.md. Scratch: ${S}/review/. Finish within 25 minutes. Run, do not only read, with a stand-in for the model that you control. Check: (1) DEXRAG_DETAIL off: replies, model requests and layout are byte-identical to a05d9af; on: every question that gets an answer, a table, a series or model ask-back or a safety reply is identical too; (2) at most two ask-backs for one question on every path, then a person; the question and its model are never lost; (3) the acceptance numbers of both papers, recomputed by you from ${S}/judge/v.txt, c.txt and C:/data/tmp/dx/sys1/tmp-pm24/und-out.jsonl; (4) the check on words with at least 40 correct questions and 30 typing errors of your own, not taken from those files: which correct words would be asked back if the model named them; a word the manuals print is never asked back; (5) yes / no / something else / a new question / thanks / a person / an accident report after each kind of ask-back, on the page's server and on the worker; (6) a failing, slow or garbled model call changes nothing; (7) the tests touched pass. ${extra} ${BAR} ${RULES}`
  let built = await agent(ask, { label: 'build:detail', phase: 'Build', schema: BUILT })
  if (!built) return { built, check: null }
  let check = await agent(look(''), { label: 'review:detail', phase: 'Review', schema: VERDICT })
  if (check && check.verdict === 'FAIL') {
    const first = check
    built = await agent(`${ask}\nThe branch already has the work; a review found these faults. Repair only them, by making the condition narrower rather than by adding words: ${JSON.stringify(first.blocking)}`, { label: 'repair:detail', phase: 'Repair', schema: BUILT })
    check = built && await agent(look(`A first review found: ${JSON.stringify(first.blocking)}; look at these first.`), { label: 'review2:detail', phase: 'Repair', schema: VERDICT })
    return { built, first, check }
  }
  return { built, check }
}
const [s, d] = await parallel([series, detail])
return { series: s, detail: d }
