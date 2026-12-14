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
