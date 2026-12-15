"""Anti-hallucination layer, part 2: evidence must exist in the source text.

Schema validation (schema.py) only checks that a quote is present. Here we check that
  - every quote appears in the contract text, and
  - every party name appears in the contract text.
Quotes: whitespace collapsed, extraction artifacts (dash/underscore runs, "-17-" page markers) removed from both sides, curly quotes/dashes mapped to ASCII, case kept; "..." may stand for omitted text.
Party names: case and punctuation ignored. Nothing else is forgiven, so a paraphrase or a changed number fails.
"""
from __future__ import annotations

import re

_MAP = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                      "–": "-", "—": "-", " ": " "})


# Text-extraction artifacts that sit INSIDE sentences in the source: underline runs ("--------", "_____")
# left by blanked-out form fields, and page markers ("-17-"). The model correctly leaves them out of quotes.
_ARTIFACTS = re.compile(r"[-_=]{3,}|(?<!\w)-\s?\d{1,3}\s?-(?!\w)")


def normalize(s: str) -> str:
    s = _ARTIFACTS.sub(" ", s.translate(_MAP))
    return re.sub(r"\s+", " ", s).strip()


def _alnum(s: str) -> str:
    return " " + re.sub(r"[^a-z0-9]+", " ", s.lower()).strip() + " "


def quote_in_source(quote: str, src_norm: str) -> bool:
    """Exact (normalized) match. An ellipsis ("..." or the single character) is allowed to stand for omitted
    text: every fragment between ellipses must appear, in order."""
    pos = 0
    for frag in re.split(r"\.{3,}|\u2026", normalize(quote)):
        frag = frag.strip()
        if not frag:
            continue
        i = src_norm.find(frag, pos)
        if i < 0:
            return False
        pos = i + len(frag)
    return True


def check_grounding(parsed: dict, source: str) -> dict[str, str]:
    """Return {field: reason} for every present field whose evidence is not in the source."""
    src = normalize(source)
    bad: dict[str, str] = {}
    for key, f in parsed.items():
        if not isinstance(f, dict) or not f.get("present"):
            continue
        q = f.get("quote")
        if q and not quote_in_source(q, src):
            bad[key] = "quote not found in contract text"
            continue
        if key == "parties":
            src_a = _alnum(source)   # party names: case and punctuation ("VNUE, Inc." / "VNUE Inc") are forgiven
            missing = [p for p in (f.get("value") or []) if _alnum(p) not in src_a]
            if missing:
                bad[key] = f"party name not found in contract text: {missing}"
    return bad


def drop_fields(parsed: dict, bad: dict[str, str]) -> dict:
    """Demote ungrounded fields to present=false (value/quote cleared), keeping the reason in note."""
    out = dict(parsed)
    for key, reason in bad.items():
        out[key] = {"present": False, "value": None, "quote": None, "note": f"dropped: {reason}"}
    return out


def feedback_message(bad: dict[str, str]) -> str:
    lines = [f"- {k}: {why}" for k, why in bad.items()]
    return ("Check failed for these fields:\n" + "\n".join(lines) +
            "\nReturn the complete JSON again. For each listed field, copy the quote exactly as it appears in the "
            "contract (no paraphrase, no changes), or set present=false, value=null, quote=null if no such text exists. "
            "Keep every other field as it was.")
