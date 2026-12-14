import json
from types import SimpleNamespace as NS

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("rdc", Path(__file__).resolve().parents[1] / "scripts" / "run_duration_cases.py")
rdc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rdc)

ABSENT = {"present": False, "value": None, "quote": None}


def test_cases_are_well_formed():
    cases = json.load(open("evals/duration_cases.json"))
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids)) >= 18
    for c in cases:
        assert set(c["expected"]) == {"expiration_date", "renewal_term", "renewal_notice_period"}
        for v in c["expected"].values():
            assert isinstance(v["present"], bool)


def test_runner_scores_a_perfect_fake_model(monkeypatch):
    """A fake model that echoes the expected values must score 100%."""
    cases = {c["text"]: c for c in json.load(open("evals/duration_cases.json"))}

    def create(**kw):
        text = kw["messages"][0]["content"].removeprefix("<contract>\n").removesuffix("\n</contract>")
        exp = cases[text]["expected"]
        out = {k: dict(ABSENT) for k in ["parties", "agreement_date", "effective_date", "expiration_date",
               "renewal_term", "governing_law", "termination_for_convenience", "renewal_notice_period",
               "liability_cap", "non_compete"]}
        out["parties"] = {"present": True, "value": ["A", "B"], "quote": "A and B"}
        for f, e in exp.items():
            out[f] = {"present": e["present"], "value": e["value"], "quote": "q" if e["present"] else None}
        return NS(usage=NS(input_tokens=1, output_tokens=1), stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps(out))])

    passed, n, rows = rdc.run("a_v2", NS(messages=NS(create=create)))
    assert passed == n, rows
