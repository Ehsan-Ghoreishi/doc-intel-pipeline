# Day 3: schema and validation

`src/docintel/schema.py` defines the output contract for every pipeline.

Each of the 10 fields is `{present, value, quote, note}`.

Rejected at parse time (these are the first anti-hallucination layer):
- `present=false` with a value or quote
- `present=true` without a quote
- dates not in `YYYY-MM-DD` or not real calendar dates
- units other than day/week/month/year (plurals are normalized), amounts <= 0
- boolean clause fields with `value=false` (absence is `present=false`)
- empty or duplicate party names

Not covered here: whether the quote really occurs in the contract (Day 7, `grounding.py`).

Run: `pytest -q`. All 40 gold files validate; the gold set doubles as a test fixture.
