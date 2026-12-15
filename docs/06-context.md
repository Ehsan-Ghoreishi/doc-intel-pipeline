# Day 6: context engineering

Two changes, both measured against a_v3 on the same contracts.

1. Glossary (`prompts/a_v4.txt` = a_v3 + a short list of how contracts phrase each field, plus what is NOT the field:
   consequential-damages exclusion is not a cap, exclusivity is not non-compete, survival is not the term, ...).
   Cost: about 600 extra input tokens per call.
2. Context selection (`src/docintel/context.py`, flag `--context-chars N`): contracts longer than N chars are cut to
   the first 8k chars, the last 6k chars and windows around keywords of the 10 fields. Cuts are marked
   `[... N characters omitted ...]`. Quotes stay verbatim because the kept text is unchanged.
   On dev with N=60000: 10 of 30 contracts are shortened, total 1.44M -> 0.95M chars (-34%).

Risk: a clause sits outside every keyword window -> model says present=false. Measured below, not assumed.

## Experiment 1: first selector (60k, keyword priority order) vs a_v3, same 10 dev contracts

Input tokens 392,017 -> 232,685 (-41%), but present=true flipped to false in 17 places:
agreement_date 2, effective_date 3, expiration_date 3, renewal_term 1, governing_law 3,
termination_for_convenience 2, liability_cap 2, non_compete 1, parties 1 (second party lost).
Conclusion: the selector was not usable as built.

Offline diagnosis (free, `scripts/check_context_coverage.py`): 22 of 123 CUAD spans in the shortened
contracts were no longer in the text the model saw. Cause: the keywords "term" and "terminat" match hundreds
of times per contract and, taken in file order, used the whole budget before governing law (usually late in the
file) was reached. Dates lost in Kalo/Hospitality are the same cause.

Fix: one keyword group per topic with specific phrases (no bare "term"), and round-robin over groups so no group
starves the others. Coverage afterwards (CUAD spans of dev lost / chars saved on dev):

| max_chars | spans lost | chars saved |
|---|---|---|
| 60000 | 11 | 35% |
| 70000 | 7 | 28% |
| 80000 | 4 (3 liability_cap under CUAD rules, 1 expiration_date) | 22% |
| 100000 | 1 | 16% |

Decision: use 80000. Saving is modest (22%); the safe gain is on contracts above 100k chars.
Coverage of CUAD spans only says the clause is in the text; whether the model still extracts it is measured below.

## Experiment 2 (to run): a_v4 + new selector at 80000

At 80000 the six dev contracts between 60k and 80k are NOT shortened, so any change there vs a_v3 is caused by the
glossary alone. The four contracts above 100k measure the selector. About 0.7 USD.

    uv run python scripts/run_pipeline_a.py --split dev --only-longer 60000 --prompt a_v4 --context-chars 80000 --run a_v4_ctx80_long
    uv run python scripts/compare_runs.py a_v3_dev a_v4_ctx80_long

(Results: to be filled in.)
