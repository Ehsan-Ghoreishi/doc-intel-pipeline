## Fields (10 chosen in src/docintel/fields.py)

**Why these 10 of 41.** The set covers every extraction type a contract pipeline
has to handle, instead of ten variants of one type:
- entities: Parties
- absolute dates: Agreement Date, Effective Date
- durations and derived dates: Expiration Date, Renewal Term, Notice Period To Terminate Renewal
- categorical or boolean clauses: Governing Law, Termination For Convenience, Non-Compete
- money and formulas: Cap On Liability

Each has at least 110 positive examples in CUAD, so a 40-contract test set still
contains positives for every field. Expected positives in test: about 9 for
Non-Compete and Notice Period, 14 for Renewal Term and Termination For Convenience,
22 for Cap On Liability, 31-40 for the rest. Per-field recall on about 9 positives
is noisy, and the final report states this.

**Expected hardest fields (hypotheses, to be checked on Day 9).**
1. Expiration Date: often not written as a date ("three years from the Effective
   Date", "until terminated"), so the model must compute or return null.
2. Notice Period To Terminate Renewal: easily confused with the termination notice
   period and the renewal term; the clause is separate from the renewal clause.
3. Cap On Liability: formulas ("fees paid in the prior 12 months"), several caps
   per contract, and carve-outs.
Parties is a fourth risk: aliases ("Distributor", "the Company") and multiple
entities.

**Expected easiest.** Governing Law and Agreement Date: short, usually in a
predictable location.

## Split (scripts/prepare_data.py, seed 42)
- dev 30 contracts: prompt and context iteration.
- test 40 contracts: not opened until Day 9. Tuning prompts on the test set would
  inflate precision and recall and the numbers would not predict real performance.
- pool 440: unused, reserved for few-shot example selection and extra checks.
- Fixed seed so the split is reproducible. The split is random, not stratified, so
  rare fields have few positives in dev; this is a known limitation.

## Known limitation
CUAD labels are text spans, not normalized values. Gold values for the test set are
written by hand on Day 2 (gold/*.json). The data.zip release contains plain text only,
no PDFs, so the multimodal pipeline runs on rendered pages, which understates real
scan noise.
