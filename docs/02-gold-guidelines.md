# Gold labeling guidelines (Day 2)

Edit these rules if your reading of the contracts disagrees. Write the final rules
before labeling and do not change them midway.

One file per test contract in `gold/`. For every field:
- `present`: true if the contract contains this information, false if not.
- `value`: normalized value (formats below). null when `present` is false.
- `quote`: exact text from the contract that supports the value. null when absent.

| Field | value format |
|---|---|
| parties | list of full legal names, no aliases ("the Company") |
| agreement_date, effective_date, expiration_date | ISO `YYYY-MM-DD`; null if only relative ("3 years from Effective Date") |
| renewal_term | `{"amount": int, "unit": "days\|months\|years", "auto": bool}` |
| governing_law | jurisdiction only, e.g. "New York", "England and Wales" |
| termination_for_convenience | true / false |
| renewal_notice_period | `{"amount": int, "unit": "days\|months\|years"}` |
| liability_cap | true / false (a cap exists), with the quote |
| non_compete | true / false |

Open decisions to settle before labeling:
1. Expiration given as a duration ("3 years from Effective Date"): store null value
   plus a `relative` note, or compute the date when the effective date is known?
2. Several parties with defined aliases: list legal names only.
3. A field that appears twice with different values: label the first operative clause.

## Decisions
1. Relative expiration ("3 years from Effective Date"): present=true, value=null, quote filled.
2. Parties: full legal names only, no aliases.
3. Duplicate values: use the first operative clause.
4. non_compete: true only for a clause that bars a party from competing directly. Advertising limits on named competitors do not count.
