# Day 7: grounding check and retry

Anti-hallucination, part 2 (part 1 is the Pydantic schema, Day 3). Code: `src/docintel/grounding.py`, `pipeline_a.extract(..., ground=True, retries=N)`.

## Rules
- Every quote of a present field must appear in the contract text. Comparison: whitespace collapsed, curly quotes and dashes mapped
  to ASCII, case kept. "..." may stand for omitted text: each fragment must appear, in order. A paraphrase or changed number fails.
- Every party name must appear in the text. Case and punctuation are ignored ("VNUE, Inc." = "VNUE Inc").
- Not checked: computed dates (e.g. effective date + 5 years) and booleans; their evidence is the quote, which is checked.

## Failure handling
1. Validation or grounding failure -> the failure is sent back to the model (assistant answer + list of failed fields), up to `retries` times.
2. A field still ungrounded after the last attempt is demoted to present=false, note "dropped: ...", and listed in `Result.dropped`.
   A fabricated quote is never kept.
3. Tokens of all attempts are summed in `usage`; `attempts` and `dropped` are stored in the run files; `summary.json` counts
   `retried` and `dropped_fields`.

Run: `uv run python scripts/run_pipeline_a.py --split dev --prompt a_v3 --ground --retries 1 --run a_v3_grounded`.
Free check of an existing run: `uv run python scripts/check_grounding.py a_v3_dev`.

## First result on a_v3_dev (30 contracts, 168 present fields)
First checker version: 6 ungrounded quotes in 3 contracts. All 6 were false alarms: the source text has extraction artifacts
inside sentences ("-17-" page marker, "-----------" blanked form fields) and the model correctly left them out of its quote.
The checker now removes such artifacts from both sides before comparing. Result on a_v3_dev: 0 ungrounded, i.e. no
fabricated quotes in 168 fields (confirmed: `check_grounding.py a_v3_dev` -> 30 contracts, 168 present fields, 0 ungrounded).
Consequence: a_v3 does not need retry for hallucinated quotes; retry stays as a safety net (costs nothing when nothing fails).

## Checker validated on our own gold (40 files)
After the artifact fix, 4 gold fields remain flagged (first version: 9).
9 fields in 6 gold files are flagged, all labeling defects of mine, not checker errors: quotes that join two passages without "...",
drop a stray `---------` line in the source ("31 December, --------- 1996"), or cut an address from a party sentence.
Values are right, so evaluation is unaffected; the quotes are not verbatim. Kept for Day 10 (gold quality note).
