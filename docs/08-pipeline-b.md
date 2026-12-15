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

### Result (5 dev contracts, all <= 40k chars; B vs the a_v3 text run)
- 5/5 parsed, 0 retries, 0 dropped fields, 0 ungrounded quotes in 25 present fields (no reading errors on clean pages).
- Input tokens 47,844 (A) vs 73,604 (B): B costs about 1.5x on these contracts.
- Fields that differ: 3 of 50. effective_date (Prolong): A present with null value, B present=false. parties (Prolong): same names, different capitalization
  ("SABCO RACING, INC." as printed vs "Sabco Racing, Inc."); parties (Glu Mobile): A lists Twentieth Century Fox Film Corporation as a party, B does not.
  The sentence says Fox Mobile acts "as Administrator for Twentieth Century Fox Film Corporation (Trademark Licensor)": whether the principal is a party is a rule question,
  not an error of either pipeline; both answers are defensible. Kept for Day 10.
- Rough agreement with CUAD presence: A 45/50, B 46/50. 5 small contracts: no evidence of a difference between the pipelines, in either direction.
- Cost of this check: about 0.2 USD.

Day 8 conclusion: B works end to end with the same prompt, schema and checks. The real comparison is Day 9 on the 10 test contracts.

## Day 9 evaluation setup
`src/docintel/evaluate.py`, `scripts/evaluate.py`. Presence P/R/F1 and strict value P/R/F1 per field, micro-average, 95% Wilson
interval on recall, error list for Day 10. Party names: lowercase, punctuation and company suffixes removed, "f/k/a ..." dropped,
set equality, plus an optional alias table `evals/aliases.json`. governing_law: normalized, containment allowed ("New York" = "State of New York").
Test subset positives (gold): parties 10, agreement_date 10, effective_date 10, governing_law 9, expiration_date 7, termination_for_convenience 6,
non_compete 4, renewal_term 2, renewal_notice_period 2, liability_cap 1. Fields with 1 to 2 positives cannot be judged on 10 contracts.
