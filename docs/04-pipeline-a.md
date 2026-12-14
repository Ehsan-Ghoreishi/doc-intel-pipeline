# Day 4: pipeline A (text -> LLM -> validated JSON)

Flow: `data/contracts/<id>.txt` -> `prompts/a_v1.txt` as system prompt -> forced tool call
`record_extraction` whose input schema is generated from `ContractExtraction` -> Pydantic validation.

- Baseline prompt only (`a_v1`): field definitions, no labeling guidelines, no examples. Day 5 and 6 improve it,
  and the delta against this baseline is the result worth reporting.
- Output uses structured outputs (`output_config.format`). Forced `tool_choice` is rejected by this model (400), so tool-call extraction is not used.
- Whole contract goes in one request (max 600k chars guard). Chunking is Day 6.
- Validation errors are stored, not raised. Retry-on-error is Day 7.
- Runs are cached per contract under `runs/<run>/`; re-running skips finished contracts.
- Dev split only for now. The test split stays untouched until Day 9.
