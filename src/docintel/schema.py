"""Pydantic schema for contract extraction.

Every field is wrapped in Field[T] = {present, value, quote, note}.
Invariants enforced here (the anti-hallucination layer, part 1):
  - present=False  -> value and quote must be empty
  - present=True   -> quote is required (evidence from the contract text)
  - values are normalized: ISO dates, singular units, positive amounts
Part 2 (quote must appear in the source text) lives in grounding.py (Day 7).
"""
from __future__ import annotations

import re
from datetime import date
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field as PField, field_validator, model_validator

T = TypeVar("T")

Unit = Literal["day", "week", "month", "year"]
_UNIT_ALIASES = {"days": "day", "weeks": "week", "months": "month", "years": "year"}


def _norm_unit(v):
    if isinstance(v, str):
        v = v.strip().lower()
        return _UNIT_ALIASES.get(v, v)
    return v


def _positive(v: int) -> int:
    # Checked here, not as a JSON-schema bound: structured outputs reject numeric bounds.
    if v <= 0:
        raise ValueError("amount must be > 0")
    return v


class RenewalTerm(BaseModel):
    """Length of each renewal period. auto=True: renews without a new agreement."""
    model_config = ConfigDict(extra="forbid")
    amount: int
    unit: Unit
    auto: bool

    _unit = field_validator("unit", mode="before")(_norm_unit)
    _amt = field_validator("amount")(_positive)


class NoticePeriod(BaseModel):
    """Notice needed to prevent renewal."""
    model_config = ConfigDict(extra="forbid")
    amount: int
    unit: Unit

    _unit = field_validator("unit", mode="before")(_norm_unit)
    _amt = field_validator("amount")(_positive)


_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Field(BaseModel, Generic[T]):
    # extra="ignore": gold files carry bookkeeping keys such as _cuad_hint.
    model_config = ConfigDict(extra="ignore")
    present: bool
    value: T | None = None
    quote: str | None = None
    note: str | None = None

    @field_validator("quote", mode="before")
    @classmethod
    def _collapse_ws(cls, v):
        # Same normalization as the gold files: whitespace collapsed.
        if isinstance(v, str):
            v = " ".join(v.split())
            return v or None
        return v

    @model_validator(mode="after")
    def _invariants(self):
        if not self.present:
            if self.value is not None or self.quote:
                raise ValueError("present=false requires value=null and quote=null")
        elif not self.quote:
            raise ValueError("present=true requires a quote from the contract")
        return self


def _iso_date(v: str | None) -> str | None:
    if v is None:
        return v
    if not _ISO.match(v):
        raise ValueError(f"date must be YYYY-MM-DD, got {v!r}")
    date.fromisoformat(v)  # rejects 2020-02-31
    return v


class DateField(Field[str]):
    @field_validator("value")
    @classmethod
    def _v(cls, v):
        return _iso_date(v)


class PartiesField(Field[list[str]]):
    @field_validator("value")
    @classmethod
    def _v(cls, v):
        if v is None:
            return v
        v = [" ".join(p.split()) for p in v]
        if not v or any(not p for p in v):
            raise ValueError("parties must be a non-empty list of non-empty names")
        if len(set(p.lower() for p in v)) != len(v):
            raise ValueError("duplicate party names")
        return v

    @model_validator(mode="after")
    def _need_value(self):
        if self.present and self.value is None:
            raise ValueError("parties present=true requires a value")
        return self


class TextField(Field[str]):
    @field_validator("value")
    @classmethod
    def _v(cls, v):
        if v is None:
            return v
        v = " ".join(v.split())
        if not v:
            raise ValueError("empty string; use null")
        return v

    @model_validator(mode="after")
    def _need_value(self):
        if self.present and self.value is None:
            raise ValueError("governing_law present=true requires a value")
        return self


class BoolField(Field[bool]):
    """Clause-exists flags. value is True or null, never False (absent = present:false)."""

    @field_validator("value")
    @classmethod
    def _v(cls, v):
        if v is False:
            raise ValueError("use present=false instead of value=false")
        return v

    @model_validator(mode="after")
    def _need_value(self):
        if self.present and self.value is not True:
            raise ValueError("flag present=true requires value=true")
        return self


class RenewalTermField(Field[RenewalTerm]):
    pass


class NoticePeriodField(Field[NoticePeriod]):
    pass


class ContractExtraction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    contract_id: str | None = None
    parties: PartiesField
    agreement_date: DateField
    effective_date: DateField
    expiration_date: DateField
    renewal_term: RenewalTermField
    governing_law: TextField
    termination_for_convenience: BoolField
    renewal_notice_period: NoticePeriodField
    liability_cap: BoolField
    non_compete: BoolField
