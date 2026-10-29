# Deliberation 1 · Round 1 · Codex critique of Claude Round 0

stage/issue: direction after LLM-1 · role: Codex (Architecture and Evaluation Adviser) · review type: critique · model: gpt-6-astra · reasoning effort: xhigh · read-only sandbox · fresh session · date 2026-10-29 · checkout ecc4e8c at run time (Codex was told to read files 00-02 only) · raw final answer below, unedited.

---

I found eight issues in Claude’s proposal. **BLOCKER** means the named progression step should stop until corrected. It does not block unrelated development. Benchmark labels remain **未經人工核對 — not human-verified**.

1. **BLOCKER for Gate-2 adoption: the proposed error allowance does not resolve the existing no-loss condition.**

   **Claude’s statement:** Allow up to two lost clarifications among 40 cases. The operator decides the numbers. [Claude:25](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:25), [Claude:66](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:66).

   **Why risky:** Claude correctly labels this a proposal. But the current acceptance condition says the 21 correct dev clarifications must not be lost. The candidate already loses one. Approving a future blind-set allowance does not automatically resolve that failed dev condition.

   **Failure scenario:** The candidate passes the proposed blind rules and is promoted while the recorded no-loss requirement remains unmet.

   **Evidence:** The requirement is explicit in [MILESTONES:857](/data/Dexmart/rag/docs/MILESTONES.md:857). The observed loss is recorded in [handoff:23](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/00-handoff-neutral.md:23).

   **Smallest correction:** State that the current dev condition fails. Ask the operator to explicitly retain or replace it before promotion.

2. **BLOCKER before generation evaluation: the package contract does not explicitly bind Gate approval to the generator’s exact evidence.**

   **Claude’s statement:** Package-1 defines context selection. The package carries the Gate decision and becomes the only input to generation and validation. [Claude:48](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:48), [Claude:50](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:50).

   **Why risky:** A versioned container can still carry a stale PASS decision. The proposal does not explicitly require the Gate to assess the same selected and truncated evidence that generation receives.

   **Failure scenario:** LLM-ANS approves six chunks containing a value and its operating condition. Context selection removes the condition. Generation receives the value and the earlier PASS. A citation-membership check still succeeds.

   **Evidence:** The current design separates the Gate’s top-six input from the still-undecided generation selection and truncation rules. [PIPELINE:26](/data/Dexmart/rag/docs/PIPELINE.md:26).

   **Smallest correction:** Bind the decision to the exact evidence view. Any later selection or truncation must invalidate that approval or receive a new sufficiency check.

3. **RISK: the proposed blind-test timing may validate a path that lookup later changes.**

   **Claude’s statement:** Run the Gate behavioral blind set after Package-1. Add structured lookup after Package-1 and before generation. [Claude:48](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:48).

   **Why risky:** Lookup may change what LLM-ANS sees, which questions receive sufficient evidence, and how conflicts are handled. The proposal does not settle whether lookup participates in the Gate decision.

   **Failure scenario:** Gate-2 passes the behavioral test on document chunks. Lookup later adds authoritative rows. LLM-ANS verdicts change, but the earlier blind result is cited as validation of the combined path. Reusing that spent set cannot supply fresh independent evidence for changes informed by its results.

   **Evidence:** The approved pipeline sends lookup and retrieval evidence separately into the package. Their Gate integration is not implemented. [PIPELINE:19](/data/Dexmart/rag/docs/PIPELINE.md:19).

   **Smallest correction:** Freeze lookup’s effect on Gate inputs before the final behavioral test. Alternatively, explicitly limit the early result to the document-only path.

4. **RISK: preserving actual PASS outputs does not protect all PASS-labelled questions. The proposed regression comparator also misses existing failures.**

   **Claude’s statement:** Gate-2 cannot introduce PASS → ABSTAIN. G4 should compare PASS → ABSTAIN/CLARIFY against the dev base rate of 10/469. [Claude:19](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:19), [Claude:68](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:68).

   **Why risky:** The invariant protects actual Gate PASS outputs. A question whose correct label is PASS may already receive CLARIFY. Gate-2 can then turn it into ABSTAIN.

   **Failure scenario:** A protocol question needs no product clarification. Retrieval nevertheless returns two products, and LLM-ANS says `no`. The baseline incorrectly clarifies. Gate-2 incorrectly abstains. The final PASS set remains identical, so Claude’s invariant passes.

   **Evidence:** The code permits this combination. [retrieve.py:1885](/data/Dexmart/rag/retrieve.py:1885). Across dev, PASS-labelled failures comprise **10 ABSTAIN plus 7 CLARIFY**, so the combined comparator is **17/469**, not 10/469. The counts come from [LLM1.json:1007](/data/Dexmart/rag/eval/results/LLM1.json:1007), [1238](/data/Dexmart/rag/eval/results/LLM1.json:1238), and [1520](/data/Dexmart/rag/eval/results/LLM1.json:1520).

   **Smallest correction:** Report transitions by expected label and prior outcome. Compare both policies on the same G4 questions. Keep the historical dev rate descriptive.

5. **RISK: the proposed adoption rules allow unclear trade-offs and overstate some statistical conclusions.**

   **Claude’s statement:** G2 must improve. Up to two clarification losses are allowed. Forty G2 cases support roughly 90% success if “almost” all are correct. [Claude:25](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:25), [Claude:64](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:64).

   **Why risky:** The rules do not define the minimum useful benefit or its exchange rate against lost clarification. They also leave the relationship to the existing answered target unclear.

   **Failure scenario:** G2 improves from 39/40 to 40/40. Correct clarification falls from 40/40 to 38/40. G3 and G4 remain perfect. The listed rules permit this result, although correct classifications fall from **149/150 to 148/150**. The operator might accept that trade-off, but it must be explicit.

   **Computation:** Under two-sided 95% Wilson:
   - **40/40:** lower bound **91.2%**.
   - **39/40:** lower bound **87.1%**. One miss already prevents a 90% claim.
   - **37/40:** lower bound **80.1%**, sufficient for an 80% target.
   - With 40 PASS and 40 CLARIFY cases, **78/80** has a lower bound of **91.3%**. Even **79/80** reaches only **93.3%**.

   Thus, the proposed clarification allowance cannot simultaneously establish the existing 95% answered target at that sample size. That target’s denominator is defined in [MILESTONES:811](/data/Dexmart/rag/docs/MILESTONES.md:811); D2 specifies the interval rule. [PIPELINE:105](/data/Dexmart/rag/docs/PIPELINE.md:105).

   **Smallest correction:** Predeclare the benefit–harm rule and the exact claims being judged. Separate count-based feature adoption from proof of absolute system targets.

6. **RISK: the sample design lacks language quotas and controls for related scenarios.**

   **Claude’s statement:** Use about 150 cases across G1–G4, with Wilson bounds supporting the stated conclusions. [Claude:56](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:56).

   **Why risky:** Case counts alone do not ensure bilingual coverage or independent observations. Reusing facts for behavioral testing is allowed. Counting many paraphrases of one scenario as independent evidence is a separate problem.

   **Failure scenario:** G2 is mostly Chinese, while the weak English behavior receives few cases. Separately, 30 G3 questions are minor variants of one product-confusion scenario. Zero observed errors then appears more informative than the scenario diversity supports.

   **Evidence:** Baseline dev ABSTAIN recall is **1/4 English versus 27/28 Chinese**. [LLM1.json:41](/data/Dexmart/rag/eval/results/LLM1.json:41). Language coverage is therefore consequential, not cosmetic.

   **Smallest correction:** Freeze language quotas and scenario-family limits. Report family counts. Use a family-level sensitivity analysis when variants share the same failure mechanism.

7. **RISK: the claimed customer-experience gain is an untested hypothesis.**

   **Claude’s statement:** After the customer names a product, the next turn would abstain anyway. Gate-2 therefore removes a useless round trip and “tells the truth one turn earlier.” [Claude:13](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:13).

   **Why risky:** Single-turn `no` verdicts do not measure what happens after clarification. They also do not measure customer abandonment or whether the hint remains useful. Claude acknowledges part of this problem in the following paragraph, but still presents the benefit as established.

   **Failure scenario:** Naming the product changes filtering and retrieves sufficient evidence. The baseline’s clarification would unlock an answer. The candidate’s abstention causes the customer to stop.

   **Evidence:** LLM-ANS assesses the current question and routed top six chunks. [MILESTONES:825](/data/Dexmart/rag/docs/MILESTONES.md:825). Multi-turn work remains deferred. [PIPELINE:110](/data/Dexmart/rag/docs/PIPELINE.md:110).

   **Smallest correction:** Describe avoided round trips as an expected benefit. Keep classification improvement, recoverability, and measured customer benefit separate. No new multi-turn milestone is necessary for that correction.

8. **OPTIONAL: editing the threshold sweep adds unnecessary scope to this fixed-threshold experiment.**

   **Claude’s statement:** Implement one branch in `decide` and another in the threshold sweep, while freezing Gate thresholds. [Claude:21](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:21), [Claude:78](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/01-claude-round0-independent.md:78).

   **Why risky:** The experiment only needs a conditional transformation of frozen baseline outcomes. Extending fitting logic creates another implementation of the rule without being necessary to measure it.

   **Failure scenario:** Scoring and the sweep disagree about which CLARIFY rows become ABSTAIN. A later refit silently changes the comparison or breaks the claimed PASS invariant.

   **Evidence:** `_sweep` independently calculates outcome counts instead of calling `decide` for every candidate. [retrieve.py:1927](/data/Dexmart/rag/retrieve.py:1927).

   **Smallest correction:** Initially evaluate a post-decision transformation. Extend fitting support only when a separately specified experiment needs it.

After reading Claude, I would change these parts of my own Round 0:

- **I over-prescribed 240 cases.** My Wilson examples justified possible absolute-rate claims. They did not establish the sample size needed for this particular treatment effect. Claude’s narrower behavioral design is a better starting point. I withdraw 240 as the preferred default until the desired claim and accepted harm are fixed. [Codex:169](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/02-codex-round0-independent.md:169).

- **I made statistical significance too rigid an adoption hurdle.** Requiring six favorable ABSTAIN transitions could reject five gains with no harm while allowing six gains with two clarification losses. That is not a justified service trade-off. I would retain paired reporting but replace mandatory significance with an operator-approved benefit–harm rule and honest uncertainty. [Codex:205](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/02-codex-round0-independent.md:205).

- **I made lookup-before-blind too categorical.** An early document-only Gate test can be valid if its scope remains explicit. The necessary condition is frozen Gate inputs, not completion of every planned evidence producer. I still reject transferring that result automatically to a changed lookup-integrated path. [Codex:278](/data/Dexmart/rag/reviews/deliberation-2026-10-29-direction/02-codex-round0-independent.md:278).

The remaining substantive disagreements are:

- Claude schedules the Gate blind test before resolving lookup’s effect on Gate inputs; I require that dependency to be settled or the result explicitly limited.
- Claude treats unchanged PASS outputs as broader regression protection than they provide.
- Claude’s adoption criteria allow gains and clarification losses without an explicit benefit–harm rule.
- Claude presents avoided customer round trips as a demonstrated benefit; I regard it as an untested hypothesis.
- Claude’s package description needs an explicit guarantee that Gate approval covers the generator’s exact evidence view.
- Claude’s benchmark counts need language and scenario-independence constraints before their confidence bounds are credible.
