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

## Experiment

The 10 dev contracts longer than 60k chars are 72% of dev cost. Baseline = the existing `a_v3_dev` run (no new cost).

Step 1, glossary + context selection together (about 0.55 USD):

    uv run python scripts/run_pipeline_a.py --split dev --only-longer 60000 --prompt a_v4 --context-chars 60000 --run a_v4_ctx_long
    uv run python scripts/compare_runs.py a_v3_dev a_v4_ctx_long

Step 2, only if step 1 shows differences, to separate the two effects (about 1.0 USD):

    uv run python scripts/run_pipeline_a.py --split dev --only-longer 60000 --prompt a_v4 --run a_v4_long
    uv run python scripts/compare_runs.py a_v3_dev a_v4_long
    uv run python scripts/compare_runs.py a_v4_long a_v4_ctx_long

(Results: to be filled in.)
