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

### Result of experiment 2 (a_v4 + selector 80000 vs a_v3, 10 dev contracts)

Input tokens 392,017 -> 293,956 (-25%).

Six contracts are unshortened at 80000, so differences there are caused by the a_v4 glossary alone:
- Senmiao: effective_date, liability_cap, non_compete true -> false; expiration_date value -> null.
- Ingevity: termination_for_convenience true -> false. Nls: effective_date true -> false.
- Kalo, Profound: only string normalization ("Ontario, Canada" vs "Ontario").

So the glossary changes behavior on text it never touched, mostly toward present=false. The four long contracts also lose
fields (Exact: expiration, renewal_term, termination_for_convenience; Aimmune and Immunomedics: governing_law;
Hospitality: agreement_date, expiration_date) although the offline coverage check says the clause text was kept.
Cause not yet isolated: the glossary, the closing paragraph about omitted text, or the markers.

Status: a_v3 stays the default prompt. a_v4 and the selector are not adopted until a differences-vs-CUAD comparison
(`compare_runs.py` now prints it, free) shows they do not lose fields.

Agreement with CUAD presence on the same 10 contracts (rough; CUAD rules differ from ours): a_v3 94/100, a_v4 + selector 85/100.
Largest drops: termination_for_convenience 10 -> 7, effective_date, expiration_date and governing_law 10 -> 8.
Decision: a_v4 and the selector are rejected for now; a_v3 stays the default.

Split by size (agreement with CUAD presence, a_v3 -> a_v4+selector):
- 6 contracts <= 80000 chars (unshortened, glossary effect only): 59/60 -> 54/60 (-5).
- 4 contracts > 80000 chars (shortened, glossary + selector): 35/40 -> 31/40 (-4).

Reading: the glossary alone costs about as much as the selector (5 of the 9 lost agreements are on text that was never cut).
Sample is 10 contracts and the reference (CUAD) uses different rules, so this is a direction, not a measurement.

## Day 6 conclusion

- Neither technique is adopted. a_v3 remains the prompt for pipeline A. Pipeline B (Day 8) uses the a_v3 rules too.
- Kept in the repo as documented negative results: `prompts/a_v4.txt`, `src/docintel/context.py`, `scripts/check_context_coverage.py`.
- Open question for Day 10: why the glossary reduces recall (candidate: negative examples such as "exclusivity is not non-compete" make the model stricter than the gold rules).
- Cost of Day 6: about 1.2 USD.
