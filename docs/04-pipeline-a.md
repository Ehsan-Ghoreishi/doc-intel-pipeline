# Day 4: pipeline A (text -> LLM -> validated JSON)

Flow: `data/contracts/<id>.txt` -> `prompts/a_v1.txt` as system prompt -> forced tool call
`record_extraction` whose input schema is generated from `ContractExtraction` -> Pydantic validation.

- Baseline prompt only (`a_v1`): field definitions, no labeling guidelines, no examples. Day 5 and 6 improve it,
  and the delta against this baseline is the result worth reporting.
- Output uses structured outputs (`output_config.format`). Forced `tool_choice` is rejected by this model (400), so tool-call extraction is not used.
- Whole contract goes in one request (max 600k chars guard). Day 6 adds optional context selection (`--context-chars`).
- Validation errors are stored, not raised. Retry-on-error is Day 7.
- Runs are cached per contract under `runs/<run>/`; re-running skips finished contracts.
- Dev split only for now. The test split stays untouched until Day 9.

## Baseline result (a_v1, dev split, 30 contracts)

- 30/30 parsed and validated. Tokens: 589,687 in / 19,470 out (about 1.4 USD with claude-sonnet-5-5).
- Rough agreement with CUAD span presence (not the evaluation; dev has no gold):

| field | both | model only | CUAD only | neither |
|---|---|---|---|---|
| parties | 30 | 0 | 0 | 0 |
| agreement_date | 26 | 1 | 2 | 1 |
| effective_date | 24 | 0 | 1 | 5 |
| expiration_date | 21 | 0 | 4 | 5 |
| renewal_term | 5 | 2 | 0 | 23 |
| governing_law | 26 | 0 | 0 | 4 |
| termination_for_convenience | 11 | 3 | 0 | 16 |
| renewal_notice_period | 2 | 0 | 1 | 27 |
| liability_cap | 5 | 0 | 11 | 14 |
| non_compete | 7 | 1 | 1 | 21 |

Reading of the disagreements:
- liability_cap (11 CUAD-only): inspected spans are mostly consequential-damages exclusions, which our rule 2 does not count. The model follows our rule; this is a labeling difference, not a miss. One case (Exact Sciences, "EXCEPT FOR ... indemnification") needs a manual look.
- expiration_date (4 CUAD-only): "continues indefinitely", "until termination", "remain in force for the term of ..." . Our gold rule says present=true with value=null. The baseline prompt does not teach this. Fix in Day 5.
- termination_for_convenience / renewal_term (model-only 3 and 2): CUAD has no span; needs a manual check of whether the model is right or over-eager.

First prompt bug found: the "null value" rule applied to every field and contradicted the schema (Ingevity governing_law). Fixed in a_v1.
