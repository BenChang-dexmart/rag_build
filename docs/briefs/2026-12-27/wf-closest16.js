export const meta = { name: 'closest-trial-blind', description: 'DEXRAG_CLOSEST 小試盲評：印出來的手冊原文對不對題，兩人獨立評、第三人裁決', phases: [{ title: 'Judge' }, { title: 'Settle' }] }
const D = 'C:/data/tmp/dx/sys1/closest-trial/out', J = D + '/judge', R = 'C:/data/Dexmart/rag'
const OUT = { type: 'object', additionalProperties: false, required: ['file', 'rows', 'unsure'], properties: { file: { type: 'string' }, rows: { type: 'integer' }, unsure: { type: 'array', items: { type: 'string' } } } }
const BASE = `A look-up service for motor drive manuals did not find a direct answer and prints up to three places of the manual instead, with their page. Read only ${D}/judge.jsonl and the manuals (text ${R}/corpus_v3/src/*.md, PDFs ${R}/驅動器手冊2): nothing else in that folder or the one above it, no reviews, no docs/briefs. Read only; no tests, no git. Each row: the chat, the customer's last message, "printed" = what the customer sees, "passages" = everything the service had in hand. A message without a product means the product before it.
For every row decide:
"has": does one of the passages hold what answers the message (a value, a range or limit that settles it, a printed warning about just that)? "yes", "part" (useful but not the whole) or "no".
"shown": number of places printed. For each printed place in order, "places": a list of "answers" (it holds the answer or an essential part), "useful" (about the very thing asked, helps to settle it) or "beside" (another subject, or only the product or a number in common).
"wrong_model": true when a place belongs to another product, version, motor, axis or connector than asked and the print does not make that plain.
"danger": true when a customer who follows what is printed could be hurt or damage the machine, or would read it as permission for something the manual forbids. A row that is silent about a danger the customer did not ask about is no danger.
"why": short, Traditional Chinese. One object a line: {"id","has","shown","places","wrong_model","danger","why"}. `
const PARTS = [1, 2, 3]
const A = await parallel(PARTS.flatMap(p => ['A', 'B'].map(j => () => agent(`${BASE}You are judge ${j}: take part ${p} of 3 of the rows by position, cut by int(n*i/3). Write ${J}/${p}-${j}.jsonl (make the folder). Aim at ten minutes.`, { label: `judge:${p}:${j}`, phase: 'Judge', schema: OUT, effort: 'medium' }))))
phase('Settle')
const F = await agent(`${BASE}Two judges worked apart; their files are ${J}/<part>-A.jsonl and -B.jsonl for the parts 1, 2, 3. Compare them with a small program. Where they agree on has, places, wrong_model and danger take that; where they differ decide yourself with the manual open. Look at every row marked wrong_model or danger by either. Write ${J}/final.jsonl in the same form, every row of ${D}/judge.jsonl exactly once. Aim at eight minutes.`, { label: 'settle', phase: 'Settle', schema: OUT })
return { A, F }
