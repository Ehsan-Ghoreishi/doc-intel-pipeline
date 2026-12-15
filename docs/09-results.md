# Day 9: results on 10 test contracts (A text vs B page images)

Runs: `a_test10`, `b_test10` (prompt a_v3, `--ground --retries 1`, claude-sonnet-5-5), contracts in `evals/test_subset10.json`.
Tokens in/out: A 294,900 / 6,772; B 482,499 / 7,130 (B uses 1.64x the input). Retries: A 0, B 1. Dropped (ungrounded) fields: 0 in both.

## First evaluation (as run, before any change to the scorer)

| | presence P / R / F1 | value (strict) P / R / F1 |
|---|---|---|
| A micro-average | 0.95 / 0.98 / 0.97 (TP 60, FP 3, FN 1) | 0.92 / 0.95 / 0.94 (58, 5, 3) |
| B micro-average | 0.97 / 0.97 / 0.97 (TP 59, FP 2, FN 2) | 0.92 / 0.92 / 0.92 (56, 5, 5) |

Per field: parties, effective_date, governing_law, renewal_term, termination_for_convenience, renewal_notice_period are perfect in both on presence.
Differences A vs B: agreement_date presence (B missed Reeds), non_compete (A has one false positive, TubeMedia), parties value (B one more error: Gridiron).
liability_cap: 1 gold positive in the subset; both pipelines miss it (FibroGen) and both add a false positive (Fuelcell): P = R = 0, unusable at n=1.
Wilson 95% intervals on recall are wide (for example 0.72-1.00 for a perfect field with 10 positives).

## Scorer change made AFTER seeing these results (disclosed)
The first scorer counted `"B C Marketing Concepts Inc., dba Full Sail Brewing Company"` as different from gold `"B C Marketing Concepts Inc."`
because it handled "d/b/a" but not "dba". This is a scoring-rule bug, not a model error; it is fixed in `src/docintel/evaluate.py` and applies to
both runs equally (+1 parties TP each). No prompt, gold label or run was changed. The numbers above are from before the fix.
