"""Context selection for long contracts.

A long contract is shortened to: the beginning (parties, dates), the end (governing law, signatures)
and windows around keywords of the 10 fields. Cut parts are replaced by an explicit marker, so the
model knows text is missing. Short contracts are returned unchanged.
"""
from __future__ import annotations

import re

MARKER = "[... {n} characters omitted ...]"

# One group per topic. Each group gets its own share of the budget, so a frequent word ("term")
# cannot use the whole budget before rarer clauses (governing law) are reached.
GROUPS: dict[str, str] = {
    "term": r"term and termination|initial term|renewal term|\brenew\w*|\bexpir\w*|\bevergreen\b|"
            r"(?:continue|remain)s? in (?:full )?(?:force|effect)|\bterm of (?:this|the) agreement|"
            r"commenc\w+ (?:on|as of)",
    "termination": r"without cause|for convenience|for any reason|at any time (?:upon|by|on)|"
                   r"upon .{0,40}(?:days|months)'? (?:prior )?written notice|\bterminat\w+ (?:this|the) agreement",
    "law": r"governing law|governed by|construed (?:and enforced )?in accordance|laws of (?:the )?(?:state|province|"
           r"commonwealth|england|netherlands|republic|people)",
    "liability": r"limitation of liability|limit(?:s|ed)? (?:of )?liability|aggregate liability|shall not exceed|"
                 r"in no event|consequential|indirect damages|liable",
    "compete": r"\bcompet\w*|\bexclusiv\w*|shall not,? (?:directly or indirectly,? )?(?:engage|develop|market)",
    "dates": r"effective date|dated as of|made (?:and entered into )?(?:effective )?as of|entered into (?:as of|on)",
}


def _group_windows(text: str, window: int) -> dict[str, list[tuple[int, int]]]:
    out: dict[str, list[tuple[int, int]]] = {}
    for g, pat in GROUPS.items():
        out[g] = [(max(0, m.start() - window), min(len(text), m.end() + window))
                  for m in re.finditer(pat, text, flags=re.I)]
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
                   window: int = 1_500) -> tuple[str, dict]:
    """Return (text_for_model, info). info = {"selected": bool, "orig_chars": n, "kept_chars": m}."""
    n = len(text)
    if n <= max_chars:
        return text, {"selected": False, "orig_chars": n, "kept_chars": n}
    kept = _merge([(0, min(head, n)), (max(0, n - tail), n)])
    groups = _group_windows(text, window)
    pending = {g: list(w) for g, w in groups.items() if w}
    # Round robin: one window per group per turn, so no group can starve the others.
    while pending:
        progressed = False
        for g in list(pending):
            while pending[g]:
                s_, e_ = pending[g].pop(0)
                trial = _merge(kept + [(s_, e_)])
                if sum(b - a for a, b in trial) > max_chars:
                    continue
                if trial == kept:      # window already covered; try the next one of this group
                    continue
                kept = trial
                progressed = True
                break
            if not pending[g]:
                del pending[g]
        if not progressed and not pending:
            break
    parts, pos = [], 0
    for s_, e_ in kept:
        if s_ > pos:
            parts.append(MARKER.format(n=s_ - pos))
        parts.append(text[s_:e_])
        pos = e_
    if pos < n:
        parts.append(MARKER.format(n=n - pos))
    return "\n\n".join(parts), {"selected": True, "orig_chars": n, "kept_chars": sum(b - a for a, b in kept)}
