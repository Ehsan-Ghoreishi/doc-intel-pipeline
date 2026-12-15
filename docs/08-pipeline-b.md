# Day 8: pipeline B (multimodal)

Flow: `data/contracts/<id>.txt` -> `src/docintel/render.py` (clean monospace US-Letter pages, PNG, 140 dpi, about 2,400 tokens
per page) -> same system prompt (`a_v3`), same schema, same grounding check as A -> Pydantic validation.
Only the input modality differs between A and B; prompt, model, schema and checks are identical.

## Limits to state wherever B is reported
- CUAD has no PDFs, so the pages are drawn from text: clean, no scan noise, skew, stamps or tables. B here is an upper bound
  for real scans, and the A-vs-B gap measures reading pages vs reading text under ideal conditions only.
- Non-ASCII characters are mapped to ASCII (base-14 Courier). Artifacts of the original text (page numbers, "-----" lines) are drawn as they are.
- Max 100 pages per request (API limit); longer contracts return `error: pages:N`.
- Quotes are read from images, so a reading error shows up as an ungrounded quote: the grounding check (and retry) now measures
  OCR-like errors of the model, which A cannot have.

## Test subset for Day 9
`evals/test_subset10.json`: 10 of the 40 test contracts, systematic sample over the size-sorted test split (3,474 to 249,562 chars,
182 pages in total), fixed before any B result existed. Both pipelines are evaluated on exactly these 10, with the same settings.
Estimated cost: B about 445k input tokens (about 1.0 USD), A about 315k (about 0.75 USD). 10 contracts is a small sample:
per-field precision/recall will have wide uncertainty and must be reported with counts, not only percentages.
The scripts refuse `--split test` without `--allow-test`, so the test split cannot be used by accident before Day 9.

## Day 8 check on dev (no tuning on test)
    uv run python scripts/run_pipeline_b.py --split dev --only-shorter 40000 --limit 5 --prompt a_v3 --ground --retries 1 --run b_dev5
    uv run python scripts/compare_runs.py a_v3_dev b_dev5
    uv run python scripts/check_grounding.py b_dev5 --show

(Results: to be filled in.)
