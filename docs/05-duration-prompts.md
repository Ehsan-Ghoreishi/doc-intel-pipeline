# Day 5: prompting for duration formats

Problem: contracts state term, renewal and notice in many forms. Baseline a_v1 only says "date" and misses
"indefinite / until terminated" and cannot compute "five years from the Effective Date" reliably.

`prompts/a_v2.txt` adds explicit duration rules:
1. absolute date; 2. duration from a written date (compute); 3. duration from a blank date (present, null);
4. no end date / event-based (present, null); 5. no term (absent). Plus renewal_term (auto vs agreement, options),
"extension by agreement is not a renewal", and renewal notice (only notice to stop a renewal).

Measurement without touching the test split: `evals/duration_cases.json` holds 20 synthetic snippets with known
answers, one per format. They are cheap (a few cents) and isolate the duration behaviour.

```bash
uv run python scripts/run_duration_cases.py a_v1
uv run python scripts/run_duration_cases.py a_v2
```

Then re-run a_v2 on dev and compare with a_v1 using `scripts/quick_check.py`.
Caveat: the 20 cases were written by the same person who wrote the rules, so passing them shows the rules are
followed, not that real contracts are handled. Real-contract accuracy is measured on the gold test split on Day 9.
