# Day 10: error analysis (10 test contracts, a_v3, A text vs B images)

Scores after the scorer fix (see 09-results.md). 61 gold positives in the 10 contracts.

| | presence P / R / F1 | value (strict) P / R / F1 | input tokens |
|---|---|---|---|
| A (text) | 0.95 / 0.98 / 0.97 (TP 60, FP 3, FN 1) | 0.94 / 0.97 / 0.95 (59, 4, 2) | 294,900 |
| B (page images) | 0.97 / 0.97 / 0.97 (TP 59, FP 2, FN 2) | 0.93 / 0.93 / 0.93 (57, 4, 4) | 482,499 |

A has 5 errors, B has 6; 4 of them are identical in both. With 10 contracts this is not a difference between pipelines.
No prompt, gold label or run was changed after the test results were seen; the fixes below are proposals, untested.

## Errors, classified

| # | contract / field | A | B | class | what happened | proposed fix (not applied) |
|---|---|---|---|---|---|---|
| 1 | Bicycle / expiration_date | FP | FP | gold-vs-prompt conflict | Sentence "shall continue unless and until either party gives notice". Prompt rule 4 (added on Day 5 after dev showed CUAD marks such sentences) says present=true, value=null. My gold labels it absent. Both follow the prompt; the gold follows a different rule. | Decide one rule for open-ended terms and make gold and prompt agree. Needs a re-check of all open-ended contracts in gold. |
| 2 | FibroGen / liability_cap | FN | FN | ambiguous rule | Gold: borderline "sole remedy limited to replacement/reimbursement" labeled as a cap (matches CUAD). Both models answer no cap. Gold note already marked it borderline. | Either drop the borderline from gold or add the rule to the prompt. As gold is stricter than the model's reading, the model is arguably right. |
| 3 | Fuelcell / liability_cap | FP | FP | model error (different quotes) | A quotes "total amount paid FCE ... will not exceed the maximum authorized charge" (cap on payments, arguably not liability). B quotes "cumulative Research Costs ... will not exceed $45,000,000" (a budget, not liability). Prompt says "limit on the amount of liability". | Prompt: a cap on payments or budget is not a liability cap. |
| 4 | Gridiron / agreement_date | wrong | wrong | prompt gap | Contract is an addendum: "made and effective November 7, 2017", signed Nov 22. Gold follows rule 10 (the date the document states for itself). Both pipelines chose the signature date. Rule 10 is in the gold guidelines but not in prompt a_v3. | Add rule 10 to the prompt. |
| 5 | TubeMedia / non_compete | FP | ok | rule gap (A only) | "Affiliate agrees not to sell commercial time to direct competitors of the Service": an advertising restriction. Gold rule 3 says that is not a non-compete. A says true, B says false. | Add rule 3 to the prompt. The a_v4 glossary contained exactly this and was rejected because it lowered agreement elsewhere on dev. |
| 6 | Gridiron / parties | ok | wrong | probably reading error (B only) | B's list differs from gold in at least one name (printed output was truncated, not checked in detail). | Inspect `runs/b_test10` quote; not diagnosed. |
| 7 | Reeds / agreement_date | ok | FN | reading error (B only) | Gold quote: "effective as of October 11, 2019 (the "Effective Date")". B returned present=false, A found it. Not diagnosed further; one retry occurred in B (which contract is not recorded in the summary). | Log which contract was retried and why. |

Summary by cause: gold or rule inconsistency 2 of 7 (#1, #2), missing prompt rules 2 (#4, #5), borderline model reading 1 (#3), B-only reading errors 2 (#6, #7).
The pipelines share their errors because both use the same prompt and model; they differ only where the image path adds mistakes (#6, #7) or removes one (#5).

## What the experiments say
- Prompt engineering (Day 5): duration rules moved expiration_date from CUAD-only 4 to 0 on dev and fixed an extension-vs-renewal case (17 -> 19 -> 20 of 20 synthetic cases). The synthetic cases were written by the author of the rules; they show rule-following, not real accuracy.
- Context engineering (Day 6): neither the glossary nor keyword-based context selection improved results; together they lowered agreement with CUAD on 10 long dev contracts (94 -> 85 of 100). First selector had a design bug (frequent keyword consumed the budget), found offline from coverage of CUAD spans and fixed; the rejection stands on the corrected selector.
- Grounding (Day 7): 0 of 168 present fields on dev had a quote missing from the text once source artifacts ("-17-" page markers, "-----" lines) were ignored; a first version flagged 6 false alarms from exactly those artifacts. Retry never triggered on the 10 test contracts in A, once in B.
- A vs B (Day 8-9): same quality on 10 clean contracts, B costs 1.64x more input tokens. Pages are rendered from text, so scans, stamps, tables and skew were not tested.

## Hypotheses from Day 1 vs what was seen
Hardest expected: expiration_date, renewal_notice_period, liability_cap. Seen: expiration_date 1 FP (rule conflict, not reading), renewal_notice_period perfect on 2 positives (no evidence either way), liability_cap 0 of 1 (evidence of difficulty, n=1).
Easiest expected: governing_law, agreement_date. Seen: governing_law perfect (9 of 9), agreement_date 1 wrong in A and B for a prompt-gap reason.

## Limits of this evaluation
- 10 contracts, size-stratified; renewal_term 2, renewal_notice_period 2, liability_cap 1 positives: no per-field conclusion for these.
- Gold labels were drafted with LLM assistance, following docs/02-gold-guidelines.md, and were not double-labeled by an independent person. The extraction model is from the same family, so shared blind spots are possible and would make scores look better than a fully independent labeling. Gold also contains known defects: 4 fields with quotes that are not verbatim (docs/07-grounding.md), and the conflicts #1 and #2 above.
- One model, one prompt, one run per contract. Variance was probed once, outside the evaluation: the same 3-page PDF (Prolong sponsorship agreement, event-based start "first race of the 1998 season") run 3 times gave effective_date present = false, true, false, while non_compete was true 3 of 3. So ambiguous fields can flip between runs; a 1 to 2 field gap between pipelines (as between A and B here) is inside that noise. Repeated runs per contract with majority vote would measure and reduce it (3x cost).
- Everything in the test split was seen once: the numbers are final for a_v3; any later prompt change needs a new unseen set (the 440-contract pool has no gold).
