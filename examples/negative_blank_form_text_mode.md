Command (before the fix, `--mode auto` chose text mode):

```bash
uv run python scripts/ask_doc.py inbox/Mietvertrag_ausgefuellt.pdf --fields "مؤجر, مستأجر, اجاره ماهانه, ودیعه, مدت قرارداد, مهلت فسخ" --lang fa --show-quotes
```

Result (excerpt): `mode: text, 30,135 chars`; summary "فرم نمونه و تکمیل‌نشده"; landlord, tenant and monthly rent `NOT FOUND`; deposit taken from the printed footnote ("at most three times the monthly rent") instead of the handwritten 2,550 EUR; `quotes checked: True`.

Why: the handwritten values were small images pasted onto the page, not in the text layer. The blank form and the filled form have identical text (same character count per page). The model described what it saw correctly; the pipeline gave no warning. Fixed in commit 9505cf6 and 20f6fa7 (see docs/13-universal-mode.md).
