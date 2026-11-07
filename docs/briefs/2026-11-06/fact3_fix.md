# Codex task: Fact-3 fix round (branch post-demo)

Role: developer. Work only in /data/Dexmart/rag-post. No git commit. Same limits as docs/briefs/2026-11-06/fact3.md.
Inputs: review /data/Dexmart/rag-post/reviews/2026-11-06-Fact3.md; your report gpu_job/fact3/report.md.

Decisions by claude_2 (PM):
1. Remove item 2(b) (identifier must appear whole in quote row/header/heading) entirely. Evidence: on the sealed 206 it dropped 5 claims, all 5 correct per two independent judges (q3h2-012 became an unanswered high-risk reply, q6h3-030 incomplete), and caught 0 errors; dev dropped 0. Spec direction rule applies (keep only (a)). Remove its code and tests; keep 2(a).
2. Fix the FileNotFoundError: when corpus_v3/src/<doc>.md does not exist, the same-table check (item 3) falls back to today's PH-6 behaviour instead of raising. Make eval/fact2/test_count_errors.py pass again.
3. Duplicate decision-25 notice: dev run12 mvp3-089 shows the older-edition notice twice with slightly different wording. Emit at most one notice per (doc pair, older value) per reply.
4. Update gpu_job/fact3/report.md: judging is done (two sealed-judge files /data/hw1-sealed/run1/fact3/judge_A.jsonl, judge_B.jsonl: 10 ids, 0 factual errors; 2(b) losses q3h2-012, q6h3-030).

Then re-run `recheck --full` on the three sets as before (outputs: gpu_job/fact3/ fixround_*, /data/hw1-sealed/run1/fact3/fixround_*). Report per set: answered before → after (vs Fact-2 item 2 baseline), changed ids, claims gained/lost; confirm q3h2-012 and q6h3-030 are back to their baseline replies; confirm every item 1 survivor is the winner; confirm mvp3-089 has one notice. Test counts (eval/fact3, eval/fact2, mvp4 demo). Sealed: counts and ids only.
