"""Context selection for long contracts.

A long contract is shortened to: the beginning (parties, dates), the end (governing law, signatures)
and windows around keywords of the 10 fields. Cut parts are replaced by an explicit marker, so the
model knows text is missing. Short contracts are returned unchanged.
"""
from __future__ import annotations

import re

MARKER = "[... {n} characters omitted ...]"

# (priority, pattern): lower priority number is kept first when the budget is tight.
KEYWORDS: list[tuple[int, str]] = [
    (1, r"\bterm\b|\binitial term\b|\brenewal term\b|\bexpir\w*|\brenew\w*|\bevergreen\b"),
    (1, r"\bterminat\w*"),
    (1, r"governing law|governed by|construed (?:and enforced )?in accordance|laws of the state"),
    (2, r"limitation of liability|limit(?:s|ed)? (?:of )?liability|aggregate liability|shall not exceed|liability cap"),
    (2, r"\bcompet\w*|\bexclusiv\w*"),
    (3, r"effective date|dated as of|made (?:and entered into )?as of|\bnotice\b"),
]


def _windows(text: str, window: int) -> list[tuple[int, int, int]]:
    out = []
    for prio, pat in KEYWORDS:
        for m in re.finditer(pat, text, flags=re.I):
            out.append((prio, max(0, m.start() - window), min(len(text), m.end() + window)))
    return out


def _merge(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[list[int]] = []
    for s, e in sorted(spans):
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged]


def select_context(text: str, max_chars: int = 60_000, head: int = 8_000, tail: int = 6_000,
                   window: int = 1_200) -> tuple[str, dict]:
    """Return (text_for_model, info). info = {"selected": bool, "orig_chars": n, "kept_chars": m}."""
    n = len(text)
    if n <= max_chars:
        return text, {"selected": False, "orig_chars": n, "kept_chars": n}
    kept = [(0, min(head, n)), (max(0, n - tail), n)]
    budget = max_chars - sum(e - s for s, e in kept)
    for prio, s, e in sorted(_windows(text, window)):
        if budget <= 0:
            break
        trial = _merge(kept + [(s, e)])
        used = sum(b - a for a, b in trial)
        if used > max_chars:
            continue
        kept = trial
        budget = max_chars - used
    kept = _merge(kept)
    parts, pos = [], 0
    for s, e in kept:
        if s > pos:
            parts.append(MARKER.format(n=s - pos))
        parts.append(text[s:e])
        pos = e
    if pos < n:
        parts.append(MARKER.format(n=n - pos))
    out = "\n\n".join(parts)
    return out, {"selected": True, "orig_chars": n, "kept_chars": sum(e - s for s, e in kept)}
