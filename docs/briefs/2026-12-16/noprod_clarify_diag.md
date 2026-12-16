# noprod clarify diagnosis (np-020 / 024 / 026 / 029), GPU run 2, read-only

Evidence: gpu_job/run2/out/dev_noprod/matrix.jsonl (trace), assembled/replies.jsonl, judge_noprod_{A,B}, code /data/tmp/dx/cand2. Run env had DEXRAG_ONESERIES=1 (out/provenance.json).

## Per id
| id | path / gate | why |
|---|---|---|
| np-020 | S1, gate s1_differ -> clarify | W2 `infer_scope.one_series` did not fire: `key_families` uses `lookup_v3.keys`, which expands ranges, so DEV and LC1 "02-20 ~ 02-32 Reserved" count as printing 02-27. 3 families -> W2 returns None (by its own rule) -> S1. The model's claims: BVP defined (with 01-12 5/6/7), DEV and LC1 "reserved"; token sets differ -> s1_differ. This is the designed behavior; the dev label was changed to control by the PM on 12-16 for exactly this reason. |
| np-024 | S1, s1_same -> answer | `decide` compares `s1_tokens(claim text)`, product names stripped. A "what is it for" claim text contains only the id 02-10, so all 6 groups give {02, 02-10, 10}: equal. The meanings differ (AFS min speed, EV speed-adjust method, others gain), invisible to the comparison. |
| np-026 | S1, s1_same -> answer | Same: DEV and EV claims both reduce to {05, 05-07, 07}. |
| np-029 | S1, s1_same -> answer | Same token-equality (BVP, DEV, LC1, M1 differ only by name). Plus a second mechanism: EV's chunk (ev-com-en s020, "Motor poles") was in the passages, but the model made no EV claim (dropped=[]). `decide` only sees groups that have a claim, so EV vanished and the rest agreed. Quoting tokens would not fix this part. |

## Harm
- np-024: every per-series line is correct (checked against the quotes). The false part is the lead sentence "數值相同" (same value): AFS and EV differ. Both judges: per-series facts match; B calls the "same value" claim false.
- np-026: both lines correct; lead "same value" false (different meanings).
- np-029: all 4 lines correct; "same value" ok among the 4, but EV (a different meaning) is silently left out while the hedge says the others were "not confirmed" (EV was retrieved). This one is the most misleading.
- np-020: not harmful. The BVP statement is right. The clarify says "different values ... (BVP, DEV, LC1)"; DEV/LC1 do print 02-27, as reserved. Judge B's "fact error" is wrong on that point; "unnecessary clarify" is a label-policy question, not a fact error. Judge A counts it as control, consistent with the file.
So: no wrong value or wrong series is attached to any item; the error is a false "same value" lead and one omitted series, and the user still sees the per-series meanings.

## Root cause
Two related defects in one place, S1's decision: `infer_scope.s1_reply` builds `values` from the model's claim sentences, and `decide` trusts them. (1) The sentence does not carry the row content, so a meaning difference is invisible when the question asks what the item is. (2) A group the model silently omits does not count. W2 is not involved in 024/026/029 (they have 2+ families, W2 correctly declines). np-020 is a separate, by-design W2 boundary (range expansion), not a bug.

## Smallest structural fix (no answer filter)
File `infer_scope.py`, function `s1_reply` (feeds `decide`): compute each group's comparison set from the retrieved passages' rows for the question's keys (the quote/row cells, name column included; `series_check._view` already cuts a row to its key), not from `cl["text"]`; and add every group that has a passage printing the key but no passed claim to `values` as an empty set, so `decide` returns `s1_uncomparable` (clarify). `decide` itself stays pure and unchanged. Expected: 024 (AFS/EV rows differ), 026 (DEV vs EV rows differ), 029 (EV empty -> uncomparable) all become clarify. Not decided here: np-020 (needs a policy call: treat a "Reserved" range as not printing the id, in `key_families`, would make W2 fire; that is a W2 rule change and touches every key in a range, so test it on the 19 first).

## Risk to the 19 W2 passes
None from the S1 fix: all 19 (np-001..019) have gate `one_series` in the matrix, and in `demo/server.py` `_ask_fact` the W2 branch returns before S1 (`if one:` / `elif ... s1_passages`); `s1_reply` is not reached. Risk is only to legit s1_same answers elsewhere (test_s1_gate.py, other sets): row comparison is stricter, so some same-meaning rows that differ in unit or name text could turn into clarify. Run test_s1_gate.py and the other dev sets on CPU replay (trace llm_raw is stored) before any GPU run. Changing `key_families` for np-020 would risk the 19 (a range that hid a second family would now be unique); do not bundle it.
