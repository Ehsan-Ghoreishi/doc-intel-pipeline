# Day 5: prompting for duration formats

Problem: contracts state term, renewal and notice in many forms. Baseline a_v1 only says "date" and misses
"indefinite / until terminated" and cannot compute "five years from the Effective Date" reliably.

`prompts/a_v2.txt` adds explicit duration rules:
1. absolute date; 2. duration from a written date (compute); 3. duration from a blank date (present, null);
4. no end date / event-based (present, null); 5. no term (absent). Plus renewal_term (auto vs agreement, options),
"extension by agreement is not a renewal", and renewal notice (only notice to stop a renewal).

Measurement without touching the test split: `evals/duration_cases.json` holds 20 synthetic snippets with known
answers, one per format. They are cheap (a few cents) and isolate the duration behaviour.

```bash
uv run python scripts/run_duration_cases.py a_v1
uv run python scripts/run_duration_cases.py a_v2
```

Then re-run a_v2 on dev and compare with a_v1 using `scripts/quick_check.py`.
Caveat: the 20 cases were written by the same person who wrote the rules, so passing them shows the rules are
followed, not that real contracts are handled. Real-contract accuracy is measured on the gold test split on Day 9.

## Results on the 20 synthetic cases (claude-sonnet-5-5)

| prompt | correct |
|---|---|
| a_v1 | 17/20 |
| a_v2 | 19/20 |

- a_v1 failed e7 (indefinite), e8 (until terminated) and r4. a_v2 fixed e7 and e8: the rule "no end date -> present=true, value=null" works.
- r4 ("may be extended for an additional two year period with the written consent of both parties") failed in both. My a_v2 wording ("no defined length or no commitment") let the model treat a named length as a renewal.
- a_v3 changes only that rule: an "extended by consent" sentence is never a renewal, even with a length; renewal needs renewal wording ("renews", or named renewal terms).
- The line between this and "shall renew only upon mutual written agreement for up to three one-year terms" (labeled as renewal) is the wording. This is a real ambiguity; keep it in the error analysis (Day 10).

## a_v3 on dev (30 contracts, quick_check vs CUAD presence)

Tokens: 610,777 in / 19,672 out; 30/30 parsed.

| field | a_v1 both/model_only/cuad_only/neither | a_v3 |
|---|---|---|
| expiration_date | 21/0/4/5 | 25/0/0/5 |
| renewal_term | 5/2/0/23 | 5/1/0/24 |
| all other fields | unchanged | unchanged |

- expiration_date cuad_only 4 -> 0: the "indefinite / until terminated" gap is closed.
- renewal_term model_only 2 -> 1: one false renewal removed (the Exact Sciences case remains; check manually).
- No regression in any other field.
- Open: liability_cap cuad_only 11 (labeling-rule difference, consequential-damages exclusion is not a cap); termination_for_convenience model_only 3 (Arca, Hydron, VariableSeparateAccount): manual check pending.
