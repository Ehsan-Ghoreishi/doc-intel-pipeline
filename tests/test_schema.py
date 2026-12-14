import copy
import glob
import json

import pytest
from pydantic import ValidationError

from docintel.schema import ContractExtraction

ABSENT = {"present": False, "value": None, "quote": None}


def base():
    d = {k: dict(ABSENT) for k in [
        "parties", "agreement_date", "effective_date", "expiration_date",
        "renewal_term", "governing_law", "termination_for_convenience",
        "renewal_notice_period", "liability_cap", "non_compete"]}
    d["parties"] = {"present": True, "value": ["A Inc.", "B LLC"], "quote": "between A Inc. and B LLC"}
    return d


def test_minimal_valid():
    ContractExtraction.model_validate(base())


def test_present_requires_quote():
    d = base()
    d["parties"]["quote"] = None
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)


def test_absent_must_be_empty():
    d = base()
    d["governing_law"] = {"present": False, "value": "Texas", "quote": None}
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)


@pytest.mark.parametrize("bad", ["2020-02-31", "01/02/2020", "2020-1-2", "January 1, 2020"])
def test_bad_dates(bad):
    d = base()
    d["agreement_date"] = {"present": True, "value": bad, "quote": "x"}
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)


def test_date_null_allowed_when_present():
    d = base()
    d["expiration_date"] = {"present": True, "value": None, "quote": "ends on a date TBD"}
    ContractExtraction.model_validate(d)


def test_unit_plural_normalized():
    d = base()
    d["renewal_term"] = {"present": True, "value": {"amount": 2, "unit": "Years", "auto": True}, "quote": "x"}
    m = ContractExtraction.model_validate(d)
    assert m.renewal_term.value.unit == "year"


def test_bad_unit_and_amount():
    for v in ({"amount": 0, "unit": "year", "auto": True},
              {"amount": 1, "unit": "decade", "auto": True},
              {"amount": 1, "unit": "year"}):
        d = base()
        d["renewal_term"] = {"present": True, "value": v, "quote": "x"}
        with pytest.raises(ValidationError):
            ContractExtraction.model_validate(d)


def test_flag_must_be_true():
    d = base()
    d["liability_cap"] = {"present": True, "value": False, "quote": "x"}
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)
    d["liability_cap"] = {"present": True, "value": None, "quote": "x"}
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)


def test_parties_rules():
    d = base()
    d["parties"]["value"] = []
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)
    d = base()
    d["parties"]["value"] = ["A Inc.", "a inc."]
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)


def test_quote_whitespace_collapsed():
    d = base()
    d["parties"]["quote"] = "between   A Inc.\n and  B LLC"
    assert ContractExtraction.model_validate(d).parties.quote == "between A Inc. and B LLC"


def test_missing_field_rejected():
    d = base()
    del d["non_compete"]
    with pytest.raises(ValidationError):
        ContractExtraction.model_validate(d)


def test_all_gold_files_validate():
    files = sorted(glob.glob("gold/*.json"))
    assert len(files) == 40
    for f in files:
        ContractExtraction.model_validate(json.load(open(f)))
