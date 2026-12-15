# Resume and interview material

Numbers below are from docs/09-results.md and docs/10-error-analysis.md. Do not round them up. Edit the "my role" line to what is true for you.

## Resume bullets (pick 3 to 4)
- Built a contract-extraction pipeline (10 fields: parties, dates, renewal/termination terms, governing law, liability cap, non-compete) on CUAD, comparing text-LLM vs multimodal-LLM input with identical prompt, schema and checks; evaluated per field (precision/recall/F1 with 95% intervals) on a held-out, hand-labeled test split.
- Added a two-layer anti-hallucination design: Pydantic schema invariants plus a grounding check (every quote and party name must appear in the source), with retry-and-drop. 0 fabricated quotes in 168 dev fields; the first checker version raised 6 false alarms from OCR artifacts, which I traced and fixed.
- Ran prompt and context experiments with a measured baseline: duration-format rules raised a 20-case synthetic suite from 17 to 20 and removed all 4 missing-expiration cases on dev; a legal-terms glossary and keyword-based context selection lowered agreement (94 to 85 of 100 on long contracts) and were rejected, with the negative result documented.
- Found that text and page-image input scored the same on 10 test contracts (presence F1 0.97 for both) while images cost 1.64x the input tokens; documented why the comparison is an upper bound (clean rendered pages, n=10).
- Wrote a classified error analysis (7 errors: gold-vs-prompt rule conflicts, missing prompt rules, borderline reading) and listed the limits of the evaluation.

Tools do not have to be listed on a resume. What you may not do is claim you worked without AI, or claim you can explain parts you cannot.
If asked in an interview, a true answer: "I used an AI coding assistant for implementation; I defined the scope and metrics, ran every experiment, and can walk through any part." Say it only after you can do the second half (see docs/12-own-it.md).

## Interview: questions you will get, with honest answers
**Why compare text vs image input?** In production contracts are often scans. Text-LLM needs OCR whose errors propagate; a multimodal model skips OCR but costs more tokens. I measured both on identical prompt and schema. Result: no quality difference on clean pages, 1.64x cost. I did not test real scans, so I cannot say which wins there.

**How do you know the model does not hallucinate?** Two layers. Schema: a present field must carry a quote. Grounding: the quote must occur in the source text after whitespace and artifact normalization, party names must occur too; failures go back to the model once, then the field is dropped. On 168 dev fields none failed. This catches fabricated evidence, not wrong interpretation of real text; interpretation errors are measured by gold evaluation.

**What failed?** Glossary and context selection. The first selector dropped needed clauses because a frequent keyword used up the budget; I found that by checking how many CUAD spans survived the cut, fixed it, and still rejected the technique because agreement fell from 94 to 85 of 100 on the same contracts. Part of the loss came from the glossary alone (unshortened contracts lost 5 of 60), so I did not ship either.

**Why is your test set only 10 contracts?** Cost and time. Three fields have 1 to 2 positives, so I do not report conclusions for them. All figures carry counts and intervals. Running all 40 costs about 7 USD with the same scripts.

**What is wrong with your gold labels?** They were drafted with LLM assistance from written rules and not double-labeled independently, so errors may correlate with the extractor; 4 fields have quotes that are not verbatim, and one rule (open-ended term) conflicts with the prompt (error #1). I report these instead of correcting gold after seeing test results.

**What would you do next?** Add rule 10 (addendum date) and rule 3 (advertising restriction) to the prompt, resolve the open-ended-term conflict, then evaluate on new unseen contracts from the 440 pool after labeling them; test B on real scans; repeat runs to measure variance.

**Cost?** About 6 USD in API calls in total.
