# Code review only: DEMO page redesign (commit 4469064 in /data/Dexmart/rag-post)

You are reviewing, not developing. Do not edit, create or delete any file. Reply with findings only.

Repository: `/data/Dexmart/rag-post` (branch `post-demo`). Look at `git -C /data/Dexmart/rag-post show 4469064`.
Changed: `demo/static/index.html` (single-file page, vanilla JS, no build) and one assertion in `demo/test_demo.py`.

Context: the page is served by `demo/server.py` (`GET /`, `GET /questions`, `POST /ask`). The page goes into a manager demo
tomorrow, projected at 1920x1080. The redesign must change presentation only. Request flow, `state` / pending follow-up
logic, abort on 新對話, and error handling must behave exactly as before (compare with `4469064^:demo/static/index.html`).

Real responses to test your reading against: `/data/Dexmart/rag-post/gpu_job/demo_2997be4/answers.jsonl` (general, think and
clarify replies with `reply`, `claims`). The reply text carries citations as `（文件標題，第 N 頁）` or `（title，p. N）`; think
replies prefix lines with `[k]` and reference `[k]` inline.

Check, in this order:
1. Any behaviour change outside presentation (request body, pending state, conversation reset, abort, error paths).
2. Content loss: can any part of `reply` text, any claim, or any quote fail to appear somewhere on the page (answer body or
   evidence panel)? Walk every row of answers.jsonl through `parseAnswer` mentally or with node if available.
3. Wrong citation mapping: a marker that opens the wrong document/page/quote.
4. XSS: any server text reaching innerHTML. (Only constant SVG strings should use innerHTML.)
5. Runtime errors in any browser path (old Chrome/Edge on Windows laptops included: no syntax newer than ES2019 without need).
6. Accessibility basics: keyboard reach of markers, panel focus, Escape.

Output: one line per finding, `path:line: severity (must-fix / should-fix / nit): problem. fix.` Then one line verdict:
`VERDICT: PASS` or `VERDICT: FAIL`. Must-fix only for real defects that would show in tomorrow's demo or lose content.
