"""Universal mode: any document, any language, user-chosen fields and questions -> clean JSON + readable report.

Same safety layers as the contract pipeline: schema validation, quote grounding (language-aware normalization),
retry with the failure message, drop what stays ungrounded. Unlike the contract pipeline this mode has NO gold evaluation.
"""
from __future__ import annotations

import base64
import json
import re
import unicodedata
from dataclasses import dataclass, field

from pydantic import BaseModel, ConfigDict, ValidationError

from .pipeline_a import DEFAULT_MODEL, PROMPT_DIR
from .render import MAX_PAGES, media_type


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    value: str
    quote: str


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str
    answer: str
    found: bool
    quote: str


class DocResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doc_type: str
    language: str
    summary: str
    fields: list[Item]
    answers: list[Answer]
    warnings: list[str]


# ---- grounding with language-aware normalization -------------------------------------------------------------
_DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")} | {ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
_INVISIBLE = re.compile("[​-‏‪-‮⁦-⁩ـً-ٰٟ­]")
_ARTIFACTS = re.compile(r"[-_=.]{4,}|(?<!\w)-\s?\d{1,3}\s?-(?!\w)")


def norm(s: str) -> str:
    """NFKC (also undoes Arabic presentation forms), Persian/Arabic digits -> ASCII, Arabic yeh/kaf -> Persian,
    zero-width joiners/marks/tatweel/diacritics removed, extraction artifacts removed, casefold, whitespace collapsed."""
    s = unicodedata.normalize("NFKC", s).translate(_DIGITS).replace("ي", "ی").replace("ك", "ک").replace("ى", "ی")
    s = _INVISIBLE.sub("", s)
    s = _ARTIFACTS.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip().casefold()


def in_source(quote: str, src_norm: str) -> bool:
    pos = 0
    for frag in re.split(r"\.{3,}|…", quote):
        frag = norm(frag)
        if not frag:
            continue
        i = src_norm.find(frag, pos)
        if i < 0:
            return False
        pos = i + len(frag)
    return True


def check(result: DocResult, source: str) -> dict[str, str]:
    """{key: reason} for every item whose evidence is missing or not in the source."""
    src = norm(source)
    bad: dict[str, str] = {}
    for it in result.fields:
        if it.value and it.value != "NOT FOUND":
            if not it.quote:
                bad[f"field:{it.name}"] = "value without quote"
            elif not in_source(it.quote, src):
                bad[f"field:{it.name}"] = "quote not found in document"
    for i, a in enumerate(result.answers):
        if a.found:
            if not a.quote:
                bad[f"answer:{i}"] = "answer without quote"
            elif not in_source(a.quote, src):
                bad[f"answer:{i}"] = "quote not found in document"
    return bad


def drop(result: DocResult, bad: dict[str, str]) -> DocResult:
    r = result.model_copy(deep=True)
    for it in r.fields:
        if f"field:{it.name}" in bad:
            it.value, it.quote = "NOT VERIFIED", ""
            r.warnings.append(f"Field '{it.name}' removed: its quote was not found in the document.")
    for i, a in enumerate(r.answers):
        if f"answer:{i}" in bad:
            a.found, a.answer, a.quote = False, "", ""
            r.warnings.append(f"Answer {i + 1} removed: its quote was not found in the document.")
    return r


# ---- request building -------------------------------------------------------------------------------------------
def build_request(text: str, pages: list[bytes] | None, fields: list[str], questions: list[str], lang: str | None) -> list[dict]:
    parts = []
    if lang:
        parts.append(f"Output language: {lang}")
    if fields:
        parts.append("Fields to extract (exactly these, in this order):\n" + "\n".join(f"- {f}" for f in fields))
    if questions:
        parts.append("Questions:\n" + "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions)))
    request = "\n\n".join(parts) or "No special request: extract the important data of this document."
    if pages:
        blocks: list[dict] = []
        for i, img in enumerate(pages, 1):
            blocks.append({"type": "text", "text": f"Page {i} of {len(pages)}"})
            blocks.append({"type": "image", "source": {"type": "base64", "media_type": media_type(img),
                                                       "data": base64.b64encode(img).decode()}})
        blocks.append({"type": "text", "text": request})
        return [{"role": "user", "content": blocks}]
    return [{"role": "user", "content": f"<document>\n{text}\n</document>\n\n{request}"}]


@dataclass
class Outcome:
    result: DocResult | None = None
    error: str | None = None
    usage: dict = field(default_factory=dict)
    attempts: int = 1
    dropped: dict = field(default_factory=dict)
    grounded: bool = False          # False when there was no text to check quotes against


def ask(text: str, pages: list[bytes] | None, client, fields: list[str] | None = None,
        questions: list[str] | None = None, lang: str | None = None, model: str = DEFAULT_MODEL,
        retries: int = 1, ground: bool = True) -> Outcome:
    from anthropic import transform_schema

    fields, questions = fields or [], questions or []
    if pages is not None and (not pages or len(pages) > MAX_PAGES):
        return Outcome(error=f"pages:{len(pages)}")
    if pages is None and len(text) > 600_000:
        return Outcome(error=f"too_long:{len(text)}")
    system = (PROMPT_DIR / "u_v1.txt").read_text()
    messages = build_request(text, pages, fields, questions, lang)
    schema = transform_schema(DocResult)
    can_ground = ground and bool(text.strip())
    usage = {"input_tokens": 0, "output_tokens": 0}
    for attempt in range(1, retries + 2):
        last = attempt == retries + 1
        try:
            resp = client.messages.create(model=model, max_tokens=16000, system=system,
                                          output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
                                          messages=messages)
        except Exception as e:
            return Outcome(error=f"api:{type(e).__name__}:{e}", usage=usage, attempts=attempt)
        usage["input_tokens"] += resp.usage.input_tokens
        usage["output_tokens"] += resp.usage.output_tokens
        if getattr(resp, "stop_reason", None) in ("refusal", "max_tokens"):
            return Outcome(error=f"stop:{resp.stop_reason}", usage=usage, attempts=attempt)
        block = next((b for b in resp.content if getattr(b, "type", "") == "text"), None)
        if block is None:
            return Outcome(error="no_text_block", usage=usage, attempts=attempt)
        try:
            result = DocResult.model_validate(json.loads(block.text))
        except (json.JSONDecodeError, ValidationError) as e:
            if last:
                return Outcome(error=f"invalid:{str(e)[:300]}", usage=usage, attempts=attempt)
            messages = messages + [{"role": "assistant", "content": block.text},
                                   {"role": "user", "content": f"The JSON was invalid: {str(e)[:800]}\nReturn the complete corrected JSON."}]
            continue
        bad = check(result, text) if can_ground else {}
        if bad and not last:
            lines = "\n".join(f"- {k}: {why}" for k, why in bad.items())
            messages = messages + [{"role": "assistant", "content": block.text},
                                   {"role": "user", "content": "These items failed the evidence check:\n" + lines +
                                    "\nReturn the complete JSON again. For each, copy the quote exactly (original language and script, "
                                    "no translation, no correction) or mark the field NOT FOUND / the answer found=false."}]
            continue
        if bad:
            result = drop(result, bad)
        return Outcome(result=result, usage=usage, attempts=attempt, dropped=bad, grounded=can_ground)
    raise AssertionError("unreachable")


LABELS = {
    "en": ("Language", "Summary", "Fields", "Field", "Value", "Answers", "Not found in the document.", "Check these",
           "Quotes were NOT checked against the document (no text layer). Verify important values by eye.",
           "Image mode: quotes were matched only against the printed text layer. Handwritten or typed-in values are NOT verified; check them by eye."),
    "fa": ("زبان سند", "خلاصه", "فیلدها", "فیلد", "مقدار", "پاسخ‌ها", "در سند یافت نشد.", "اینها را بررسی کنید",
           "نقل‌قول‌ها با متن سند تطبیق داده نشدند (سند لایه متنی ندارد). مقدارهای مهم را خودتان با سند مقایسه کنید.",
           "حالت تصویر: نقل‌قول‌ها فقط با متن چاپی سند تطبیق داده شدند. مقدارهای دست‌نوشته یا تایپ‌شده روی فرم بررسی نشده‌اند؛ خودتان با سند مقایسه کنید."),
    "de": ("Sprache", "Zusammenfassung", "Felder", "Feld", "Wert", "Antworten", "Im Dokument nicht gefunden.", "Bitte prüfen",
           "Die Zitate wurden NICHT mit dem Dokument abgeglichen (keine Textebene). Wichtige Werte selbst prüfen.",
           "Bildmodus: Zitate wurden nur mit dem gedruckten Text abgeglichen. Handschriftliche oder eingetippte Werte sind NICHT geprüft; selbst kontrollieren."),
    "ru": ("Язык", "Краткое содержание", "Поля", "Поле", "Значение", "Ответы", "В документе не найдено.", "Проверьте",
           "Цитаты НЕ сверены с документом (нет текстового слоя). Важные значения проверьте вручную.",
           "Режим изображений: цитаты сверены только с печатным текстом. Рукописные или вписанные значения НЕ проверены; проверьте вручную."),
}


def report(o: Outcome, lang: str | None = None, quotes: bool = False, partial: bool = False) -> str:
    """Readable markdown for the user, headings in fa/de/ru/en (default en)."""
    L = LABELS.get((lang or "en").lower()[:2], LABELS["en"])
    r = o.result
    lines = [f"# {r.doc_type}", f"{L[0]}: {r.language}", "", f"## {L[1]}", r.summary, ""]
    if r.fields:
        qh = {"fa": "نقل‌قول از سند", "de": "Zitat", "ru": "Цитата"}.get((lang or "en").lower()[:2], "Quote")
        lines += [f"## {L[2]}", "", f"| {L[3]} | {L[4]} |" + (f" {qh} |" if quotes else ""), "|---|---|" + ("---|" if quotes else "")]
        lines += [f"| {i.name} | {i.value.replace('|', '/')} |" + (f" {i.quote.replace('|', '/')} |" if quotes else "") for i in r.fields]
        lines.append("")
    if r.answers:
        lines.append(f"## {L[5]}")
        for n, a in enumerate(r.answers, 1):
            lines.append(f"{n}. **{a.question}**  \n   {a.answer if a.found else L[6]}")
        lines.append("")
    warns = list(r.warnings)
    if not o.grounded:
        warns.append(L[8])
    elif partial:
        warns.append(L[9])
    if warns:
        lines += [f"## {L[7]}"] + [f"- {w}" for w in warns]
    return "\n".join(lines)
