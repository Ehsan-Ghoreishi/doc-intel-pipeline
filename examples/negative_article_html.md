Command (web page saved as HTML; it is an article about service contracts, not a contract):

```bash
uv run python scripts/ask_doc.py inbox/dogovor.html --ask "Какая неустойка за просрочку оплаты предусмотрена в договоре?" --ask "Кто стороны договора?" --lang fa
```

Output (excerpt):

# مقاله اینترنتی (فرم حسابداری) درباره قرارداد ارائه خدمات، همراه با عناصر رابط وب‌سایت
زبان سند: روسی

## پاسخ‌ها
1. **Какая неустойка за просрочку оплаты предусмотрена в договоре?**
   در سند یافت نشد.
2. **Кто стороны договора?**
   در متن، طرف‌های مشخص و نام‌دار ذکر نشده است؛ فقط به‌طور کلی از «مجری» (исполнитель) و «کارفرما» (заказчик) صحبت می‌شود. نمونه قرارداد فقط برای مشترکان قابل مشاهده است.

## اینها را بررسی کنید
- متن واقعی نمونه قرارداد در صفحه موجود نیست (فقط برای مشترکان)؛ بنابراین شرط وجه التزام (неустойка) و طرف‌های مشخص قرارداد قابل تعیین نیست.
- سند یک مقاله عمومی است و نه یک قرارداد امضاشده.

`tokens in/out: 6129/1423  attempts: 1  quotes checked: True  removed: none`

Note: without `--fields` the report also listed irrelevant fields (support e-mail, publisher). Always pass `--fields` or `--ask`.
