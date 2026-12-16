# Universal mode: design, tests, defects

Goal: any document in any language (messy, photographed, handwritten on a form) in, clean JSON and a readable answer in the user's language out. No fixed schema: the user lists fields or asks questions.

## Design
- `DocResult{doc_type, language, summary, fields[name,value,quote], answers[question,answer,found,quote], warnings[]}`, structured output with a JSON schema.
- Same safety layers as the contract pipeline: schema validation, quote check against the document text, one retry with the failure message, then drop what stays unverifiable.
- Language-aware quote normalization (`norm`): NFKC (undoes Arabic presentation forms), Persian/Arabic digits to ASCII, Arabic yeh/kaf to Persian, ZWNJ/diacritics/tatweel removed, extraction artifacts removed, casefold.
- Values are written in the output language; quotes stay in the original language and script. Names keep their original spelling plus a transliteration.
- Input loaders: pdf (text layer or page images), docx, html, txt, images. `--mode auto` chooses images for photos, scans, Arabic-script PDFs and PDFs whose entries are not in the text layer.
- No gold labels or precision/recall in this mode; this note records manual tests.

## Tests (all by hand, claude-sonnet-5-5, output language Persian)
| document | result |
|---|---|
| invented Persian invoice | amounts, VAT and total correct; Jalali due date computed correctly (1403/08/20 + 10 days = 1403/08/30) |
| invented German lease, Russian contract | values and quotes correct |
| Russian web article about service contracts (HTML) | not found for penalty and parties, no invention |
| Persian web article about invoices (HTML) | seller, buyer, total, date not found; VAT 9% correct with a verified quote; flagged a price/discount inconsistency (by arithmetic a 19% discount on 732,000 does not give 659,000, a 10% one does; the page itself was not re-read to confirm the stated percentage) |
| blank German lease form (PDF, text) | correct: fields empty, deposit rule from the footnote |
| same form filled by hand (PDF, images) | 6 of 6 requested fields correct, crossed-out value handled, sum checked; one probable misread digit (postcode 10715 vs 10115, identical in two runs) |

## Defects found by real runs, and fixes
1. Report headings were English above Persian content: localized (fa, de, ru, en).
2. Speculative warnings ("text may be scanned", "IBAN may be invalid"): prompt changed to warn only about things pointable in the document; an empty list is normal.
3. Values stayed in the source language with `--lang fa`: prompt now translates descriptive values and keeps identifiers, numbers, amounts, dates in the document's calendar.
4. Inconsistent name handling across scripts: original spelling plus transliteration, everywhere.
5. Silent failure on a PDF with handwriting: pasted images are not in the text layer, text mode answered "form is empty" without a warning. Fix: detect annotations, filled form fields, large images and four or more small images; `auto` then reads images; forced text mode warns.
6. Image mode printed `quotes checked: True` although only the printed text layer could be checked. Now `printed text only`, and the report warns that handwritten or typed-in values are unverified.
7. Prompt: handwritten or typed-in values and crossed-out replacements must be named in the warnings.
8. Grounding checks the quote, not that the translated value follows from it (one value contained a word not in its quote). Not fixed; `--show-quotes` exists so the reader can compare.

## Limits
- Handful of documents, no precision/recall, one handwritten sample.
- Not tested: Persian scans or photos, Persian handwriting, complex tables, languages other than fa/de/ru/en.
- Digits in handwriting are the likeliest error; a postcode digit was misread twice in the same way.
- Image mode sends every page: about 0.2 USD for 16 pages.
