import json
from types import SimpleNamespace as NS

from docintel.pipeline_a import extract, tool_definition

ABSENT = {"present": False, "value": None, "quote": None}


def fake_client(tool_input):
    def create(**kw):
        assert kw["tool_choice"]["name"] == "record_extraction"
        assert "<contract>" in kw["messages"][0]["content"]
        return NS(usage=NS(input_tokens=10, output_tokens=5),
                  content=[NS(type="tool_use", input=tool_input)])
    return NS(messages=NS(create=create))


def good():
    d = {k: dict(ABSENT) for k in ["parties", "agreement_date", "effective_date", "expiration_date",
         "renewal_term", "governing_law", "termination_for_convenience", "renewal_notice_period",
         "liability_cap", "non_compete"]}
    d["parties"] = {"present": True, "value": ["A", "B"], "quote": "A and B"}
    return d


def test_tool_has_all_fields_and_no_contract_id():
    props = tool_definition()["input_schema"]["properties"]
    assert "contract_id" not in props and "parties" in props and "non_compete" in props


def test_success_path():
    r = extract("c1", "text", fake_client(good()))
    assert r.error is None and r.parsed["contract_id"] == "c1" and r.usage["input_tokens"] == 10


def test_validation_error_is_captured_not_raised():
    bad = good()
    bad["agreement_date"] = {"present": True, "value": "01/02/2020", "quote": "x"}
    r = extract("c1", "text", fake_client(bad))
    assert r.parsed is None and r.error.startswith("validation:") and r.raw is not None


def test_api_error_is_captured():
    def boom(**kw):
        raise RuntimeError("rate limited")
    r = extract("c1", "text", NS(messages=NS(create=boom)))
    assert r.error.startswith("api:RuntimeError")


def test_too_long_skipped():
    r = extract("c1", "x" * 10, fake_client(good()), max_chars=5)
    assert r.error.startswith("too_long")
