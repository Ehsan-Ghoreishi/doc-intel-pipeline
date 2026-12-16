# Own it: what to do so the project is yours

An interviewer will test understanding, not authorship. Do these before you use the project in an application. About 3 to 4 hours.

1. (Optional, not done in this project; the blind-labeling scripts were removed.) Label 10 test contracts yourself, blind (do not open gold/ first). Use docs/02-gold-guidelines.md. Then compute agreement with gold per field
   (a short script comparing your JSON to gold/). Result: a real number for gold quality, and "I labeled and cross-checked 10 contracts" becomes true.
2. Explain each file in one sentence without looking: schema.py, grounding.py, pipeline_a.extract (the retry loop), context.py, evaluate.py.
3. Re-derive three numbers by hand from runs/ and gold/: one precision, one recall, one strict-value error.
4. Change one thing and observe it: add rule 10 (addendum date) to a copy of prompt a_v3 as a_v5 and run the 3 Gridiron-like dev cases or the synthetic suite.
   Do not run it on the test split; report it as an untested proposal.
5. Answer the interview questions in docs/11 aloud, in your own words, in English.
