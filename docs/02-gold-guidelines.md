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

## Amendments (after labeling contracts 1-2)

1. expiration_date, relative durations: if the reference date is an explicit date in
   the contract (e.g. "two years after the Effective Date" and the Effective Date is
   October 31, 2019), compute the value (2021-10-31). If the reference is not a fixed
   date (e.g. "three years from the Launch Date"), value is null. In both cases
   present is true and quote holds the sentence.
2. liability_cap: true only for a limit on amount (a sum or formula) or on the time
   to bring a claim. An exclusion of indirect or consequential damages alone is not a
   cap. This differs from CUAD, which labels such exclusions as caps.
3. non_compete: true for a clause that bars a party from competing directly, or from
   working in a defined technology field with third parties during the term.
   Advertising limits on named competitors do not count. Borderline cases are noted
   in the contract's gold file.
4. renewal_notice_period: true only for notice required to prevent or terminate a
   renewal (non-renewal notice, as in CUAD's "Notice Period To Terminate Renewal").
   Notice required to exercise a renewal option is not labeled here; noted in
   renewal_term instead.
5. Template contracts with blank dates: agreement_date and effective_date are
   present=false when no full date can be read. A duration anchored to a blank
   date has present=true and value=null.
6. renewal_term with several options of different lengths: present=true, value=null,
   options listed in the note. A single {amount, unit, auto} is used only when there
   is one renewal pattern.
7. non_compete boundary: true when a party is barred from its own activity in a
   business or technology field (alone or with third parties). false when the
   restriction only stops a party from dealing with the counterparty's competitors
   (e.g. sponsorship, advertising or supply exclusivity in favor of the counterparty).
   This differs from CUAD, which labels many exclusivity clauses as non-compete.
8. expiration_date with different terms per licensed asset or work stream: present=true,
   value=null, components listed in the note. A single date or computed date is used only
   when the whole agreement ends on one date.
9. renewal_term: a sentence that only says the term "may be extended by written agreement"
   is not a renewal term. renewal_term is true only for an option, an automatic renewal,
   or a stated renewal period.
10. Amendments and other documents that reference a base agreement: label only what the
    text itself states. Terms that live in the referenced base agreement are
    present=false. The date of the amendment is used for agreement_date and
    effective_date; the base agreement's date goes in the note.
11. Quotes in gold files are stored with whitespace collapsed and scan artifacts (lines
    of dashes, stray spacing) removed. The grounding check (Day 7) normalizes the
    source text the same way before matching.
12. Parties written as "person X, director of company Y": use the company as the party and
    mention the person in the note. If the person contracts in their own name, use the person.
