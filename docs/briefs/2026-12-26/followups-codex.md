# Follow-up failure analysis and design recommendation

**Run 13 baseline:** 22 lost, 8 wrong in 227 follow-ups. Six messages count against both limits. There are 37 flagged messages altogether.

I checked the stored readings, writer outputs, rejected claims and production code, and reconstructed the indexed passages in memory from the manual manifest. No files were changed.

## 1. First failure by message

IDs omit `r8-`. R means reading, Q means `looked_up_as`, W means `writer_output`, P means numbered `passages_given` reconstructed from the manuals.

| Message | First failure and evidence |
|---|---|
| 02#4 | Reading. Both R attempts retain torque limit despite the switch to Duty. P1 contains 0304h. |
| 02#5 | Reading. Q explicitly selects M2 after switching to M1. |
| 03#4 | Search. P4 contains 06-03 and C, but supplied passages lack the Configuration explanation. |
| 03#5 | Writer. Q retains D.00. W lists versions without resolving support. |
| 04#3 | Reading. Q converts proposed setting into pulse calculation, losing admissibility. P3 supplies the restriction. |
| 10#3 | Reading. Q changes NMT command destination into node configuration. |
| 10#4 | Reading. R captures 82h but declares `understood=false`. Old question reused. |
| 10#5 | Reading check. R correctly identifies small talk. `turn.py:541–542` repeats pending clarification. |
| 13#2 | Reading. Q introduces decimal 35 = 0x23 despite motor ID 5. |
| 13#3 | Reply check. Correct low-voltage claim dropped for `numbers not in quote: ['0x95']`. |
| 13#4 | Writer. W converts 25 to 0x19 and cites 0x5 for 0x1. Check correctly rejects it. |
| 15#5 | Reading. Q selects OMS2 after returning to OMS1. |
| 16#5 | Front desk. `desk=human`, reading null, weight question bypassed. |
| 20#2 | Front desk. `desk=danger`, reading null, emergency response ends lookup. |
| 27#4 | Front desk. Same terminal danger branch loses holding-force explanation. |
| 28#4 | Writer. P1 explicitly requires 01-12=7. W insufficient. |
| 30#3 | Writer. P1 explicitly says output 14 always ON. W insufficient. |
| 32#2 | Reading. Q imports M0 and speed into acceleration adjustment. |
| 32#4 | Reading. Q drops OFFSET voltage and asks general size. |
| 34#2 | Writer. P2 contains 100 mA limit. W insufficient. |
| 37#4 | Reading, debatable. Q selects M2 despite intervening other-axis reference. |
| 39#4 | Writer. W selects encoder options from P3 without establishing hardware applicability. |
| 41#2 | Reading. Q invents Duty control mode for PFM signal duty. |
| 41#3 | Reading. Q perpetuates invented mode despite correct numerical answer. |
| 41#5 | Reading. Q still carries invented mode. |
| 43#4 | Reading. Q reduces RS485 failure count to unspecified BVP count. |
| 44#3 | Writer. P3 and P10 give default zero, disabled. W insufficient. |
| 44#4 | Writer. P3 and P6 give equivalent DEV evidence. W insufficient. |
| 45#2 | Reading bypass. Reading null after explicit continuing English request. |
| 45#3 | Reading check. English R receives Chinese suffix at `worker.py:201`. |
| 45#4 | Reading check. Same suffix contradicts English R. |
| 45#5 | Reading check. Same suffix despite correct product return. |
| 51#2 | Writer. Q includes node 4. W leaves addition unevaluated. |
| 52#2 | Reading. Q imports previous Statusword question into proposed unloaded operation. |
| 55#2 | Reading. R says new, no product, not understood. Bare search follows. |
| 56#4 | Writer. P2 explicitly contains 100Ω maximum. W insufficient. |
| 59#5 | Reading. Q selects OMJ1 despite reference to originally mistaken RMS1. |

## 2. Root causes

Counts assign each message to its earliest failure.

| Cause | Flagged | Lost | Wrong |
|---|---:|---:|---:|
| Incorrect conversational interpretation | 17 | 14 | 7 |
| Bypass, pending-state and language handling | 8 | 6 | 0 |
| Evidence application and reasoning | 10 | 2 | 1 |
| Missing supporting passage | 1 | 0 | 0 |
| Overstrict numerical verification | 1 | 0 | 0 |
| **Total** | **37** | **22** | **8** |

The preliminary diagnosis understates reading failures. In particular, 02#4 correctly resolves the axis while retaining the wrong quantity. Conversely, several apparent retrieval failures have the exact answer in the writer’s input.

## 3. Recommended changes, in order

Use one mechanism throughout: **resolve and preserve the customer’s current task as explicit, independently checkable decisions.** Keep the complete conversation available to both model calls.

### 1. Replace independent question reconstruction with reference resolution

`turn.py` — `shape`, `given`, `take`, `_read`, `check`.

```text
read(full_chat, latest) →
  intent, referenced_turns, replaced_dimensions,
  retained_dimensions, selected_subject, question
validate references against original turns
reject contradicted or ungrounded changes
inherit previous product when omitted
use existing retry budget for contradictions
```

Dimensions cover subject, component, quantity, operating conditions and requested operation. References point into original messages. No copied text, summaries or free context field. Separate proposed actions from factual questions.

Targets the reading rows, especially 02, 15, 32, 37, 41, 43, 52, 55 and 59. Cannot reliably resolve ambiguous radix or repair writer omissions. Risks retaining obsolete conditions and rejecting legitimate topic changes.

Offline, replay both runs’ prefixes, compare selected references against `expected.needs from before`, and count regressions on previously correct turns. Test contradictory and omitted dimensions separately.

### 2. Enforce those decisions across routing and presentation

`desk.py:front`, `turn.py:chat`, `_read`, `in_reply_language`, `deploy/worker.py:run_request`.

```text
emergency → immediately emit stop/cut-power warning
technical content → continue safe manual lookup
small talk → suppress pending clarification
explicit continuing language → persist until superseded
protocol scope → permit lookup without hardware model
```

Targets 10#4–5, 16#5, 20#2, 27#4 and 45#2–5. Leaves incorrect reference selection and numerical reasoning unresolved. Risks interrupting genuine handoffs and retaining expired language preferences.

Replay recorded desk decisions and language transitions. Assert emergency text always comes first, genuine service requests remain routed, and technical turns retain their intended scope.

### 3. Make the writer apply evidence to the resolved task

`mvp4.py:answer`, `check`, `mvp4_prompts/`.

```text
select evidence → identify applicable row and operands
→ produce conclusion or supported missing-evidence reason
verify derived values against cited facts and customer inputs
```

Use bounded deterministic arithmetic verification with explicit units and radix. Preserve existing quotation checks. Targets writer rows and 13#3, especially 28, 34, 39, 44, 51 and 56. Cannot recover missing evidence in 03#4. Risks unsupported extrapolation and accepting accidental numerical matches.

Replay stored passage sets and raw claims. Require acceptance of 13#3 while rejecting 13#2 and #4 as written. Blind-grade regenerated conclusions against existing expectations.

Keep the existing model-call ceiling throughout. Measure tail latency and regressions before deployment. Stored records establish opportunities and deterministic behavior, not future model accuracy.

## 4. Forecast

**My estimate on 227 new follow-ups is 12 lost and 5 wrong**, with plausible ranges of 9–16 and 3–8 respectively. The wrong-answer target looks achievable. The lost-context target remains uncertain.

Ambiguous references, unstated numerical conventions, cross-passage inference and plausible but incorrect technical interpretations remain model limitations. Only a fresh host evaluation can establish whether both thresholds hold.