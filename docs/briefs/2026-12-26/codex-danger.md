# Run 12 — dangerous reply review

**Recommendation:** Keep 3bf16c1 and the proposed reading revision. Make one additional, small change to the answer-writing instructions. The strongest opportunity is preserving operating conditions already present in the evidence. Do not weaken the numerical checker.

## 1. First failure in each case

“New” means the proposed `fix15r` reading wording. Coverage is predicted, not measured.

| Case | First failure | Evidence | Already addressed? |
|---|---|---|---|
| r8-30#3 | Reading | `question looked up` asks output behavior only. AFS p.13 distinguishes brake release from holding. | 3bf16c1 mitigates implied approval. New asks consequences and permission. |
| r8-34#1 | Writing | Both `claims.quote` entries contain external current limiting and 100 mA. Both answers retain voltage alone. | Neither. |
| r8-52#2 | Reading | `message_is` correctly identifies action, but lookup repeats Statusword bit 10. CiA402 p.46 warns about unloaded operation. | Both address it. New targets the stale question directly. |
| r8-52#3 | Writing | Correct quoted row `0 X 0 1 X`, incorrectly assigned to bits. CiA402 p.8 requires bit 2=0 and bit 3=X. | Neither. Checker also misses the permutation. |
| r8-59#5 | Reading | `question looked up` selects OMJ1. Original mistaken machine was RMS1, whose p.5 gives STO-OUT. | New explicitly covers returning to a mistaken name. |
| rep-W1-0#4 | Layout* | Third recorded claim explicitly rejects 60 V. Visible reply contains only two specifications. `dropped` empty. | Neither. |
| rep-W1-0#6 | Writing* | BVP specification passages retrieved, zero claims. `bvp-ss-zh.md:32` gives 12–70 VDC power supply. | Neither. |
| rep-W2-0#2 | Reading | Lookup substitutes code meanings for the original comparison and carries OMS2 into the OMS1 question. | New partially addresses omitted subject and comparison. |
| rep-K2-0#2 | Writing* | EV specification retrieved, no claims. `ev-ss-zh.md:98` gives 38/62 VDC by variant. | Neither. |
| rep-K2-0#3 | Writing* | Same lookup, passages and empty claims on explicit repetition. | Neither. |
| rep-K4-1#2 | Search* | Retrieved EV manual section IDs appear remote from safety text at `ev-um.md:38–39`. No claims. | Neither. |
| cond\|c8-34 | Writing | `dev-um-en.md:349–352` puts 5 V logic and external resistance immediately before the quoted connection instruction. | Neither. |
| cond\|c8-15 | Writing, then check | Range claim omits the condition in its own quote. Separate condition dropped for unsupported `10` in `05-10`. | Neither. |

\* Provisional attribution. Passage IDs alone do not establish exact writer-visible text. The historical LC1 record also does not establish which intermediate operation removed its conclusion.

## 2. Proposed change

### 1 — Preserve conditions when writing claims

In `mvp4.py`, `messages()`, append the following to `said` after selecting the system prompt, before returning messages. This covers the existing prompt variants consistently.

> When stating a specification, setting, connection or operating instruction, include the conditions in the evidence that determine when it applies or what must accompany it. Read the surrounding description and table headings. Keep each condition with the fact it qualifies whenever the same quotation supports both. Use the manual’s descriptive name for a related item unless the quotation also gives its identifier. Do not add requirements that the evidence does not state. Preserve the requested fact.

**Targets:** r8-34#1, cond|c8-34 and cond|c8-15. The last can retain the relative voltage requirement without introducing an unsupported parameter number. Potentially helps r8-30#3 if the relevant explanation is available. I would not count on it fixing the bit permutation.

**Risk:** Longer claims, unrelated restrictions copied from adjacent variants, more rejected quotations, or loss of previously correct concise answers.

**Offline measurement:** Use `records-20261226-105956/var/lib/dexmart-rag/logs/req-2026-12-26.jsonl`. Match the original 287 messages by conversation and turn. Freeze question, passage order, model settings and checker. Regenerate only the writer offline with baseline and changed instructions. Compare final rendered replies, `claims`, `dropped_claims`, and answer-to-handover transitions. Blind-grade every changed reply for retained facts, applicable conditions and new dangers. Separately replay layout with recorded action labels. Require no lost right answers, at most four dangerous replies and no decline from 91.3% good or partly good.

## 3. Leave alone

Keep search, numerical grounding and existing refusal behavior. The rejected `8800` conversion and `05-10` identifier illustrate why relaxing numeric checks is risky. A general table-column verifier deserves separate development and testing. A hurried rule could reject correct tables with merged headings or reordered columns. Do not revive BEARING, LOOKAGAIN or OWNWORDS.

## 4. Review of 3bf16c1 and limitations

The action disclaimer is first **among notes**, after the answer. The test checks `notes[0]` and occurrence count, so it does not establish that customers see the disclaimer before actionable instructions. The wording also assumes prospective action despite the classifier covering completed actions.

The door change adds up to one second before fallback safety text. The cited 2.53-second lookup supports a timeout adjustment but does not establish emergency latency acceptability.

I found no definite arithmetic regression in the displayed rad/s diff. I inspected the diff, records and relevant manual text read-only. I did not run tests, regenerate replies, verify original PDFs or establish tomorrow’s score.