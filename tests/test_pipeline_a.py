import json
from types import SimpleNamespace as NS

from docintel.pipeline_a import extract, output_schema

ABSENT = {"present": False, "value": None, "quote": None}


def fake_client(payload, stop_reason="end_turn", text=None):
    def create(**kw):
        assert kw["output_config"]["format"]["type"] == "json_schema"
        assert "tool_choice" not in kw
        assert "<contract>" in kw["messages"][0]["content"]
        body = text if text is not None else json.dumps(payload)
        return NS(usage=NS(input_tokens=10, output_tokens=5), stop_reason=stop_reason,
                  content=[NS(type="thinking", thinking=""), NS(type="text", text=body)])
    return NS(messages=NS(create=create))


def good():
    d = {k: dict(ABSENT) for k in ["parties", "agreement_date", "effective_date", "expiration_date",
         "renewal_term", "governing_law", "termination_for_convenience", "renewal_notice_period",
         "liability_cap", "non_compete"]}
    d["parties"] = {"present": True, "value": ["A", "B"], "quote": "A and B"}
    return d


def test_schema_has_all_fields_and_no_unsupported_bounds():
    s = output_schema()
    assert "contract_id" not in s["properties"] and "non_compete" in s["properties"]
    dumped = json.dumps(s)
    for bad in ("exclusiveMinimum", "minimum", "maximum", "minLength", "maxLength"):
        assert bad not in dumped


def test_success_path():
    r = extract("c1", "text", fake_client(good()))
    assert r.error is None and r.parsed["contract_id"] == "c1" and r.usage["input_tokens"] == 10


def test_validation_error_is_captured_not_raised():
    bad = good()
    bad["agreement_date"] = {"present": True, "value": "01/02/2020", "quote": "x"}
    r = extract("c1", "text", fake_client(bad))
    assert r.parsed is None and r.error.startswith("validation:") and r.raw is not None


def test_bad_json_and_stop_reasons():
    assert extract("c1", "t", fake_client(None, text="not json")).error.startswith("json:")
    assert extract("c1", "t", fake_client(good(), stop_reason="max_tokens")).error == "stop:max_tokens"
    assert extract("c1", "t", fake_client(good(), stop_reason="refusal")).error == "stop:refusal"


def test_api_error_is_captured():
    def boom(**kw):
        raise RuntimeError("rate limited")
    r = extract("c1", "text", NS(messages=NS(create=boom)))
    assert r.error.startswith("api:RuntimeError")


def test_too_long_skipped():
    r = extract("c1", "x" * 10, fake_client(good()), max_chars=5)
    assert r.error.startswith("too_long")


def test_context_selection_short_text_unchanged():
    from docintel.context import select_context
    t = "short contract text"
    out, info = select_context(t, max_chars=1000)
    assert out == t and info["selected"] is False


def test_context_selection_long_text_keeps_head_tail_and_keywords():
    from docintel.context import select_context
    filler = "lorem ipsum dolor sit amet " * 4000
    t = ("START parties here. " + filler + "This Agreement shall renew for one year terms. "
         + filler + "Governed by the laws of the State of Ohio. END")
    out, info = select_context(t, max_chars=30_000)
    assert info["selected"] and len(out) < len(t)
    assert "START parties" in out and "END" in out
    assert "shall renew for one year" in out and "State of Ohio" in out
    assert "characters omitted" in out
    assert info["kept_chars"] <= 30_000


def test_extract_with_context_records_chars():
    big = "x " * 100_000
    r = extract("c1", big, fake_client(good()), context_chars=20_000)
    assert r.error is None and r.usage["selected"] is True and r.usage["kept_chars"] <= 20_000


# ---- Day 7: grounding and retry ----
from docintel.grounding import check_grounding, normalize  # noqa: E402

SRC = "This Agreement is between Alpha Corp.  and Beta\nInc. governed by the laws of New York."


def with_party(q="Alpha Corp. and Beta Inc.", names=("Alpha Corp.", "Beta Inc.")):
    d = good()
    d["parties"] = {"present": True, "value": list(names), "quote": q}
    return d


def seq_client(payloads):
    calls = []

    def create(**kw):
        calls.append(kw["messages"])
        p = payloads[min(len(calls) - 1, len(payloads) - 1)]
        return NS(usage=NS(input_tokens=10, output_tokens=5), stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps(p))])
    return NS(messages=NS(create=create)), calls


def test_normalize_whitespace_and_curly_quotes():
    assert normalize("a \n  b\u2019s \u201cx\u201d") == "a b's \"x\""


def test_grounding_passes_for_verbatim_quote_across_whitespace():
    assert check_grounding(with_party(), SRC) == {}


def test_grounding_flags_paraphrase_and_unknown_party():
    bad = check_grounding(with_party(q="Alpha and Beta sign this", names=("Alpha Corp.", "Gamma LLC")), SRC)
    assert list(bad) == ["parties"]
    bad = check_grounding(with_party(names=("Alpha Corp.", "Gamma LLC")), SRC)
    assert "Gamma LLC" in bad["parties"]


def test_ground_off_by_default_keeps_old_behavior():
    r = extract("c1", SRC, fake_client(with_party(q="invented quote")))
    assert r.error is None and r.dropped == {} and r.attempts == 1


def test_retry_fixes_ungrounded_quote():
    client, calls = seq_client([with_party(q="invented quote"), with_party()])
    r = extract("c1", SRC, client, ground=True, retries=1)
    assert r.error is None and r.attempts == 2 and r.dropped == {}
    assert r.parsed["parties"]["quote"] == "Alpha Corp. and Beta Inc."
    assert r.usage["input_tokens"] == 20
    assert "parties" in calls[1][-1]["content"] and calls[1][-2]["role"] == "assistant"


def test_still_ungrounded_after_retries_is_dropped_not_kept():
    client, _ = seq_client([with_party(q="invented quote")])
    r = extract("c1", SRC, client, ground=True, retries=1)
    assert r.attempts == 2 and "parties" in r.dropped
    assert r.parsed["parties"]["present"] is False and r.parsed["parties"]["value"] is None
    assert r.parsed["parties"]["note"].startswith("dropped:")


def test_retry_after_validation_error():
    bad = with_party()
    bad["agreement_date"] = {"present": True, "value": "01/02/2020", "quote": "x"}
    client, calls = seq_client([bad, with_party()])
    r = extract("c1", SRC, client, ground=True, retries=1)
    assert r.error is None and r.attempts == 2 and "failed schema validation" in calls[1][-1]["content"]


def test_ellipsis_fragments_in_order_and_party_punctuation():
    from docintel.grounding import quote_in_source
    src = normalize("The cap is $50,000 for all claims arising in any year.  Other text follows.")
    assert quote_in_source("The cap is $50,000 ... any year.", src)
    assert not quote_in_source("any year. ... The cap is", src)       # order matters
    assert not quote_in_source("The cap is $60,000 ... any year.", src)
    d = with_party(q="Alpha Corp.", names=("ALPHA CORP", "Beta, Inc"))
    assert check_grounding(d, SRC) == {}


def test_source_artifacts_inside_sentences_are_ignored():
    src = ("Parent, in its sole discretion, without the approval or consent of -17- any other Person. "
           "This Agreement shall be ------------------------------------- governed by the laws of North Carolina. "
           "NETTAXI may terminate at any time for ----------- its convenience.")
    d = good()
    d["parties"] = {"present": False, "value": None, "quote": None}
    d["governing_law"] = {"present": True, "value": "North Carolina", "quote": "This Agreement shall be governed by the laws of North Carolina."}
    d["termination_for_convenience"] = {"present": True, "value": True, "quote": "NETTAXI may terminate at any time for its convenience."}
    d["liability_cap"] = {"present": True, "value": True, "quote": "without the approval or consent of any other Person."}
    assert check_grounding(d, src) == {}
    d["liability_cap"]["quote"] = "without the approval or consent of any third Person."
    assert list(check_grounding(d, src)) == ["liability_cap"]


# ---- Day 8: pipeline B (page images) ----
def test_pages_sent_as_image_blocks_and_grounding_uses_text():
    seen = {}

    def create(**kw):
        seen["content"] = kw["messages"][0]["content"]
        return NS(usage=NS(input_tokens=10, output_tokens=5), stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps(with_party()))])
    r = extract("c1", SRC, NS(messages=NS(create=create)), ground=True, pages=[b"\x89PNG\r\n\x1a\nfake1", b"\x89PNG\r\n\x1a\nfake2"])
    kinds = [b["type"] for b in seen["content"]]
    assert kinds.count("image") == 2 and kinds[-1] == "text" and "<contract>" not in json.dumps(seen["content"])
    assert r.error is None and r.dropped == {}


def test_too_many_pages_is_an_error():
    assert extract("c1", SRC, fake_client(good()), pages=[b"x"] * 101).error == "pages:101"


def test_render_layout_and_png():
    import pytest
    pytest.importorskip("pymupdf")
    from docintel.render import layout, render_pages, LINES
    pages = layout("word " * 5000)
    assert len(pages) > 1 and all(len(p) <= LINES for p in pages)
    png = render_pages("Hello contract\n\nSecond paragraph \u2019 \u00e9")[0]
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


# ---- Day 9: evaluation ----
def test_eval_gold_against_itself_is_perfect(tmp_path):
    import glob
    import os
    import shutil
    from docintel.evaluate import KEYS, prf, score
    ids = sorted(os.path.basename(f)[:-5] for f in glob.glob("gold/*.json"))[:6]
    run = tmp_path / "selfrun"
    run.mkdir()
    for cid in ids:
        g = json.load(open(f"gold/{cid}.json"))
        parsed = {k: ({"present": v["present"], "value": v["value"], "quote": v["quote"], "note": None}
                      if isinstance(v, dict) else v) for k, v in g.items()}
        (run / f"{cid}.json").write_text(json.dumps({"contract_id": cid, "parsed": parsed, "error": None}))
    res = score(ids, "selfrun", runs_dir=str(tmp_path))
    assert res["errors"] == [] and res["failed"] == []
    for k in KEYS:
        c = res["fields"][k]
        assert c["fp"] == c["fn"] == c["vfp"] == c["vfn"] == 0 and c["tp"] == c["vtp"] == c["n_gold"]
    assert prf(3, 1, 1) == (0.75, 0.75, 0.75) and prf(0, 0, 0) == (None, None, None)


def test_value_matching_rules():
    from docintel.evaluate import values_match, wilson
    assert values_match("parties", ["Sanofi Aventis U.S. LLC", "ACME, Inc."], ["ACME Inc", "Sanofi Aventis U.S."])
    assert not values_match("parties", ["ACME, Inc."], ["ACME Inc", "Beta LLC"])
    assert values_match("parties", ["Glu Mobile, Inc. f/k/a Sorrent, Inc."], ["Glu Mobile Inc"])
    assert values_match("parties", ["Sanofi"], ["Aventis"], {"aventis": "sanofi"})
    assert values_match("parties", ["B C Marketing Concepts Inc."], ["B C Marketing Concepts Inc., dba Full Sail Brewing Company"])
    assert values_match("governing_law", "New York", "State of New York")
    assert not values_match("governing_law", "New York", "New Jersey")
    assert values_match("expiration_date", "2025-01-02", "2025-01-02") and not values_match("expiration_date", None, "2025-01-02")
    lo, hi = wilson(1, 2)
    assert 0 < lo < 0.5 < hi < 1


def test_load_document_pdf_text_and_images(tmp_path):
    import pytest
    pymupdf = pytest.importorskip("pymupdf")
    from docintel.file_input import load_document
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((72, 72), "This Agreement is made between Alpha Corp and Beta Inc. " * 3, fontsize=10)
    f = tmp_path / "x.pdf"
    doc.save(f)
    text, pages, warn = load_document(str(f), "text")
    assert "Alpha Corp" in text and pages is None
    text, pages, warn = load_document(str(f), "image")
    assert len(pages) == 1 and pages[0][:4] == b"\x89PNG"
    t = tmp_path / "y.txt"
    t.write_text("plain text contract")
    assert load_document(str(t))[0] == "plain text contract"


def test_load_document_docx(tmp_path):
    import pytest
    docx = pytest.importorskip("docx")
    from docintel.file_input import load_document
    d = docx.Document()
    d.add_paragraph("This Agreement is governed by the laws of Ohio.")
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).text = "Term"
    t.cell(0, 1).text = "two years"
    f = tmp_path / "c.docx"
    d.save(f)
    text, pages, warn = load_document(str(f), "text")
    assert "laws of Ohio" in text and "Term | two years" in text and pages is None


# ---- universal mode ----
def _uni_payload(**over):
    d = {"doc_type": "Invoice", "language": "Persian", "summary": "s",
         "fields": [{"name": "total", "value": "189,640,000", "quote": "مبلغ قابل پرداخت: ۱۸۹٬۶۴۰٬۰۰۰ ریال"}],
         "answers": [{"question": "q", "answer": "a", "found": True, "quote": "ضمانت تعویض"}], "warnings": []}
    d.update(over)
    return d


def test_universal_normalization_persian_variants():
    from docintel.universal import norm, in_source
    src = norm("پرداخت حداکثر تا ۱۰ روز؛ می\u200cخواهم  كتاب  ي")
    assert in_source("پرداخت حداکثر تا 10 روز", src)          # Persian digits vs ASCII
    assert in_source("میخواهم", src)                           # ZWNJ ignored
    assert in_source("کتاب", src)                              # Arabic kaf vs Persian kaf
    assert not in_source("پرداخت حداکثر تا 20 روز", src)
    assert in_source("Zahlung ... Monatsende", norm("Die Zahlung erfolgt zum Monatsende."))   # ellipsis fragments
    assert in_source("Строка", norm("СТРОКА документа"))        # casefold, Cyrillic


def test_universal_ask_retries_then_drops():
    from docintel.universal import ask
    src = "مبلغ قابل پرداخت: ۱۸۹٬۶۴۰٬۰۰۰ ریال\nگارانتی: ۱۲ ماه ضمانت تعویض"
    calls = []

    def create(**kw):
        calls.append(kw["messages"])
        p = _uni_payload() if len(calls) == 2 else _uni_payload(answers=[{"question": "q", "answer": "a", "found": True, "quote": "invented"}])
        return NS(usage=NS(input_tokens=5, output_tokens=2), stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps(p))])
    o = ask(src, None, NS(messages=NS(create=create)), questions=["q"], lang="fa")
    assert o.error is None and o.attempts == 2 and o.dropped == {} and o.grounded
    assert "answer:0" in calls[1][-1]["content"]

    def always_bad(**kw):
        return NS(usage=NS(input_tokens=5, output_tokens=2), stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps(_uni_payload(answers=[{"question": "q", "answer": "a", "found": True, "quote": "invented"}])))])
    o = ask(src, None, NS(messages=NS(create=always_bad)), questions=["q"])
    assert "answer:0" in o.dropped and o.result.answers[0].found is False and o.result.warnings


def test_universal_image_only_is_not_grounded_and_media_type():
    from docintel.render import media_type
    from docintel.universal import ask, report
    assert media_type(b"\xff\xd8\xff\xe0xxxx") == "image/jpeg" and media_type(b"\x89PNG\r\n\x1a\nxx") == "image/png"
    seen = {}

    def create(**kw):
        seen["c"] = kw["messages"][0]["content"]
        return NS(usage=NS(input_tokens=5, output_tokens=2), stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps(_uni_payload()))])
    o = ask("", [b"\xff\xd8\xffabc"], NS(messages=NS(create=create)), fields=["total"])
    assert o.error is None and o.grounded is False and seen["c"][1]["source"]["media_type"] == "image/jpeg"
    assert "NOT checked" in report(o)


def test_universal_report_is_localized():
    from docintel.universal import DocResult, Outcome, report
    r = DocResult.model_validate(_uni_payload())
    o = Outcome(result=r, grounded=False)
    assert "خلاصه" in report(o, "fa") and "Zusammenfassung" in report(o, "de") and "## Summary" in report(o, None)


def test_universal_report_quotes_column():
    from docintel.universal import DocResult, Outcome, report
    o = Outcome(result=DocResult.model_validate(_uni_payload()), grounded=True)
    assert "ضمانت" not in report(o, "fa").split("## پاسخ")[0]
    assert "مبلغ قابل پرداخت: ۱۸۹" in report(o, "fa", quotes=True)


def test_load_document_html(tmp_path):
    from docintel.file_input import load_document
    f = tmp_path / "a.html"
    f.write_text("<html><head><title>t</title><style>x{}</style></head><body><h1>Договор</h1><p>Цена: 180 000 рублей</p>"
                 "<script>var a=1;</script><table><tr><td>Срок</td><td>30 дней</td></tr></table></body></html>", encoding="utf-8")
    text, pages, warn = load_document(str(f), "text")
    assert "Договор" in text and "180 000 рублей" in text and "Срок | 30 дней" in text and "var a" not in text and "x{}" not in text


def test_pdf_overlays_detected_and_warned(tmp_path):
    import pytest
    pymupdf = pytest.importorskip("pymupdf")
    from docintel.file_input import load_document, pdf_overlays
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((72, 72), "Printed form text about rent and deposit. " * 3, fontsize=10)
    f1 = tmp_path / "plain.pdf"
    doc.save(f1)
    assert pdf_overlays(str(f1)) == 0
    pg.add_freetext_annot(pymupdf.Rect(72, 150, 300, 180), "Hans Mueller 850,00 EUR", fontsize=11)
    f2 = tmp_path / "filled.pdf"
    doc.save(f2)
    assert pdf_overlays(str(f2)) == 1
    text, _, warn = load_document(str(f2), "text")
    assert any("annotation" in w for w in warn)
    _, pages, warn = load_document(str(f2), "image")
    assert len(pages) == 1 and not any("annotation" in w for w in warn)


def test_report_partial_grounding_note():
    from docintel.universal import Outcome, DocResult, report
    r = DocResult(doc_type="t", language="de", summary="s", fields=[], answers=[], warnings=[])
    o = Outcome(result=r, grounded=True)
    assert "NOT verified" in report(o, partial=True) and "NOT verified" not in report(o)
    assert "دست‌نوشته" in report(o, "fa", partial=True)


def test_pdf_large_image_counts_as_overlay(tmp_path):
    import pytest
    pymupdf = pytest.importorskip("pymupdf")
    from docintel.file_input import pdf_overlays
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 200), False)
    pix.clear_with(200)
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((72, 72), "text", fontsize=10)
    pg.insert_image(pymupdf.Rect(20, 20, 40, 40), pixmap=pix)          # logo-sized
    f = tmp_path / "logo.pdf"
    doc.save(f)
    assert pdf_overlays(str(f)) == 0
    pg.insert_image(pymupdf.Rect(0, 100, 500, 700), pixmap=pix)        # page-sized picture
    f2 = tmp_path / "scan.pdf"
    doc.save(f2)
    assert pdf_overlays(str(f2)) == 1


def test_pdf_many_small_images_count_as_overlay(tmp_path):
    import pytest
    pymupdf = pytest.importorskip("pymupdf")
    from docintel.file_input import pdf_overlays
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 20), False)
    pix.clear_with(0)
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((72, 72), "text", fontsize=10)
    for k in range(3):
        pg.insert_image(pymupdf.Rect(72, 100 + 30 * k, 132, 120 + 30 * k), pixmap=pix)
    f = tmp_path / "few.pdf"
    doc.save(f)
    assert pdf_overlays(str(f)) == 0
    for k in range(3, 5):
        pg.insert_image(pymupdf.Rect(72, 100 + 30 * k, 132, 120 + 30 * k), pixmap=pix)
    f2 = tmp_path / "many.pdf"
    doc.save(f2)
    assert pdf_overlays(str(f2)) == 5
