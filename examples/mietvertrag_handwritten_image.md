Command:

```bash
uv run python scripts/ask_doc.py inbox/Mietvertrag_ausgefuellt.pdf --fields "مؤجر, مستأجر, اجاره ماهانه, ودیعه, مدت قرارداد, مهلت فسخ" --lang fa --show-quotes
```

stderr: `NOTE: PDF has annotations/form entries outside its text layer; reading it as images.` `mode: image, 16 page(s)`

Output:

# قرارداد اجاره مسکن (فرم استاندارد GdW، آلمانی)
زبان سند: آلمانی

## خلاصه
این قرارداد اجاره مسکونی را هانس مولر (Hans Müller) به عنوان مؤجر با آنا اشمیت (Anna Schmidt) به عنوان مستأجر برای آپارتمانی در Lindenweg 5، 10715 برلین منعقد کرده است. اجاره از 01.03.2025 آغاز می‌شود و مدت آن نامحدود است. اجاره ماهانه کل 990,00 یورو و ودیعه 2.550,00 یورو است. بخش‌های پروتکل تحویل و امضاها خالی مانده‌اند.

## فیلدها

| فیلد | مقدار | نقل‌قول از سند |
|---|---|---|
| مؤجر | Hans Müller (هانس مولر)، Gartenstraße 12, 80331 München | (Firma und Sitz des Vermieters) – Vermieter – |
| مستأجر | Anna Schmidt (آنا اشمیت)، متولد 14.03.1990 | – Mieter – |
| اجاره ماهانه | اجاره پایه 850,00 یورو + پیش‌پرداخت هزینه‌های جانبی 140,00 یورو = مجموع 990,00 یورو | Monatlich insgesamt zu zahlende Miete |
| ودیعه | 2.550,00 یورو، قابل پرداخت در سه قسط ماهانه مساوی | Der Mieter hat dem Vermieter für die Erfüllung seiner Pflichten eine Sicherheit in Höhe von |
| مدت قرارداد | نامحدود؛ شروع اجاره از 01.03.2025 | Das Mietverhältnis wird für unbestimmte Zeit abgeschlossen. |
| مهلت فسخ | مستأجر می‌تواند تا سومین روز کاری هر ماه تقویمی، به‌صورت کتبی، برای پایان ماه بعدِ ماه بعد فسخ کند. فسخ عادی از سوی مؤجر طبق مقررات قانونی است. | Der Vertrag kann vom Mieter bis zum 3. Werktag eines Kalendermonats für den Ablauf des übernächsten Kalendermonats schriftlich gekündigt werden. |

## اینها را بررسی کنید
- نام‌ها، آدرس‌ها، تاریخ‌ها و مبالغ (شروع اجاره، مساحت، اجاره پایه، پیش‌پرداخت، مجموع، ودیعه) دست‌نویس هستند؛ ارقام را بررسی کنید.
- اجاره پایه دست‌نویس ابتدا مبلغی خط‌خورده (ظاهراً 800,00) بود و با 850,00 جایگزین شد؛ مبلغ 850,00 استفاده شد.
- مجموع 990,00 یورو با جمع 850,00 و 140,00 مطابقت دارد.
- در متن چاپی، مهلت فسخ مؤجر به قانون ارجاع شده و مدت مشخصی ذکر نشده است.
- بسیاری از بندهای انتخابی (علامت *) خط نخورده‌اند و امضاها و تاریخ‌ها خالی‌اند.
- حالت تصویر: نقل‌قول‌ها فقط با متن چاپی سند تطبیق داده شدند. مقدارهای دست‌نوشته یا تایپ‌شده روی فرم بررسی نشده‌اند؛ خودتان با سند مقایسه کنید.

`tokens in/out: 84742/2340  attempts: 2  quotes checked: printed text only  removed: none`

Ground truth (what was written on the form): landlord Hans Müller, tenant Anna Schmidt (born 14.03.1990), base rent 850 EUR (800 crossed out), service-charge advance 140 EUR, total 990 EUR, deposit 2,550 EUR, start 01.03.2025, unlimited term, address Lindenweg 5, **10115** Berlin. The summary says 10715: one digit read wrong, identical in two runs.
