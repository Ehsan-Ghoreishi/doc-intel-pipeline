# doc-intel-pipeline

Extracts 10 structured fields from commercial contracts (CUAD) and compares two ways to read them:
**A** plain text to an LLM, **B** page images to a multimodal LLM. Same prompt, same schema, same checks, so only the input differs.
Built to measure, not to demo: hand-labeled gold, a held-out test split, per-field precision/recall, a written error analysis.

## Result (10 test contracts, claude-sonnet-5-5, prompt a_v3)

| | presence F1 | value F1 (strict) | input tokens |
|---|---|---|---|
| A: text | 0.97 | 0.95 | 294,900 |
| B: page images | 0.97 | 0.93 | 482,499 (1.64x) |

- A and B are indistinguishable on this sample; B costs more. No pipeline difference can be claimed from 10 contracts.
- Perfect or near-perfect: parties, effective_date, governing_law, termination_for_convenience. Weak: liability_cap (1 positive, missed and 1 false alarm in both).
- Negative results kept on purpose: a legal-terms glossary and keyword context selection were rejected after they lowered agreement on dev (docs/06-context.md).
- Full numbers: docs/09-results.md. Every error classified: docs/10-error-analysis.md.

## What is in it
- Schema validation (Pydantic): `present/value/quote/note` per field, ISO dates, normalized units, invariants (absent means no value, present needs a quote).
- Grounding check: every quote and every party name must appear in the contract text; retry with the failure message, then drop the field. 0 fabricated quotes in 168 dev fields.
- Prompt work: 5 duration formats, renewal vs extension rules, tested on 20 synthetic snippets (17 -> 19 -> 20 of 20) and on 30 dev contracts.
- Pipeline B: contract text rendered to clean page images (CUAD has no PDFs).
- Evaluation: presence and strict-value P/R/F1 per field, 95% Wilson intervals, error list. The scorer refuses the test split without `--allow-test`.

## Limitations (read before quoting numbers)
- 10 test contracts (of 40 gold-labeled). renewal_term, renewal_notice_period and liability_cap have 1 to 2 positives: not evaluable.
- B reads clean synthetic pages; scans, stamps, tables and skew were not tested. B here is an upper bound.
- Gold labels were drafted with LLM assistance from written guidelines (docs/02) and not double-labeled by an independent person; the extractor is from the same model family, so errors may be correlated. Known gold defects are listed in docs/07 and docs/10.
- One run per contract; sampling variance not measured. The test split has been used once; further prompt changes need new unseen data.

## Setup and run
```bash
uv venv --python 3.12
uv pip install -e . pytest
uv run pytest -q
# data: CUADv1.json from https://github.com/TheAtticusProject/cuad (data.zip)
uv run python scripts/prepare_data.py path/to/CUADv1.json
export ANTHROPIC_API_KEY="..."          # shell only, never in files
uv run python scripts/run_pipeline_a.py --split dev --prompt a_v3 --ground --retries 1 --run a_dev
uv run python scripts/run_pipeline_b.py --split dev --only-shorter 40000 --limit 5 --prompt a_v3 --run b_dev5
# test split, Day 9 only:
uv run python scripts/run_pipeline_a.py --ids-file evals/test_subset10.json --allow-test --prompt a_v3 --ground --retries 1 --run a_test10
uv run python scripts/evaluate.py a_test10 b_test10
```
Cost: about 6 USD in API calls for the whole project (dev runs, long-context and prompt experiments, A and B on 10 test contracts).

## Repository map
`src/docintel/` schema, grounding, pipeline A/B, context selection, renderer, evaluator. `prompts/` a_v1 to a_v4 (a_v3 is final).
`gold/` 40 labeled contracts. `evals/` synthetic duration cases, test subset. `docs/` one note per day.

## Run on your own file
```bash
uv run python scripts/extract_file.py my_contract.pdf              # PDF with text layer, or .txt
uv run python scripts/extract_file.py my_scan.pdf --mode image     # scanned PDF, page images
```
The file is sent to the Anthropic API; do not use confidential documents. The schema and prompt are contract-specific (10 fields); another document type needs its own schema (`src/docintel/schema.py`), prompt (`prompts/`) and gold labels.

## Make test files without hunting for documents
```bash
uv run python scripts/make_sample.py "data/contracts/<id>.txt" inbox/sample.docx   # or .pdf (with text layer)
```

## Try it on messy input
```bash
# 1. messy text: a raw EDGAR contract (page numbers, "-----" lines inside sentences)
uv run python scripts/extract_file.py "data/contracts/<id>.txt"
# 2. messy scan: make a degraded image-only PDF (rotation, blur, noise, uneven light), then read it as images
uv run python scripts/make_messy.py "data/contracts/<id>.txt" messy.pdf --pages 4
uv run python scripts/extract_file.py messy.pdf --mode image
```
The degradation is simulated; real scans were not evaluated.

## Universal mode: any document, any language
```bash
uv run python scripts/ask_doc.py inbox/doc.pdf --lang fa
uv run python scripts/ask_doc.py inbox/doc.pdf --fields "seller, buyer, total, due date"
uv run python scripts/ask_doc.py inbox/scan.jpg --ask "When must I pay?" --ask "Who signs?" --lang de --out out/result.json
```
Takes pdf, docx, txt, png, jpg, webp, gif in any language. Returns clean JSON plus a readable report (summary, fields, answers, "check these" list).
Every quote is checked against the document (normalizing Persian/Arabic digits and letter variants, ZWNJ, Arabic presentation forms); unverifiable items are removed.
Scans, photos and Arabic-script PDFs are read as images, where quotes cannot be checked and the report says so.
Not evaluated: unlike the contract pipeline this mode has no gold labels or precision/recall. Sample files in `samples/` (Persian invoice, German lease, Russian contract).
