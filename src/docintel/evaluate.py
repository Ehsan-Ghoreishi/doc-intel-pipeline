"""Per-field evaluation against hand-labeled gold.

For every field and contract: gold present G, prediction present P.
  presence  : TP = G and P, FP = P and not G, FN = G and not P.
  value     : stricter. TP = G and P and values match; a present-but-wrong value is BOTH a FP and a FN.
Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = harmonic mean. 95% Wilson intervals are reported,
because the test set is small. A run that failed on a contract counts all its gold-present fields as FN.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from .fields import FIELDS
from .schema import ContractExtraction

KEYS = list(FIELDS.values())
_SUFFIX = {"inc", "incorporated", "corp", "corporation", "co", "company", "llc", "ltd", "limited", "plc", "lp",
           "llp", "gmbh", "sa", "ag", "nv", "bv", "the", "and", "of"}


def _tokens(s: str) -> list[str]:
    s = re.sub(r"\b(f/k/a|a/k/a|formerly|d/b/a|dba)\b.*", "", s.lower())     # "X f/k/a Y" -> "X"
    return [t for t in re.sub(r"[^a-z0-9]+", " ", s).split() if t not in _SUFFIX]


def norm_party(name: str, aliases: dict[str, str] | None = None) -> str:
    n = " ".join(_tokens(name))
    return (aliases or {}).get(n, n)


def norm_law(s: str) -> str:
    s = re.sub(r"\b(the|state|commonwealth|province|laws|law|of)\b", " ", s.lower())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def values_match(key: str, gold, pred, aliases: dict[str, str] | None = None) -> bool:
    if key == "parties":
        return {norm_party(x, aliases) for x in gold} == {norm_party(x, aliases) for x in pred}
    if key == "governing_law":
        g, p = norm_law(gold), norm_law(pred)
        return bool(g) and bool(p) and (g == p or g in p or p in g)
    return gold == pred


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def load_gold(cid: str, gold_dir: str = "gold") -> dict:
    g = json.loads(Path(gold_dir, f"{cid}.json").read_text())
    return json.loads(ContractExtraction.model_validate(g).model_dump_json())   # normalizes units like the predictions


def score(ids: list[str], run: str, aliases: dict[str, str] | None = None, runs_dir: str = "runs",
          gold_dir: str = "gold") -> dict:
    """Return {"fields": {key: counts}, "errors": [...], "failed": [...]}."""
    c = {k: dict(tp=0, fp=0, fn=0, vtp=0, vfp=0, vfn=0, n_gold=0) for k in KEYS}
    errors, failed = [], []
    for cid in ids:
        gold = load_gold(cid, gold_dir)
        r = json.loads(Path(runs_dir, run, f"{cid}.json").read_text())
        pred = r.get("parsed")
        if pred is None:
            failed.append((cid, r.get("error", "")[:100]))
        for k in KEYS:
            g, p = gold[k], (pred or {}).get(k, {"present": False, "value": None})
            gp, pp = bool(g["present"]), bool(p["present"])
            c[k]["n_gold"] += gp
            if gp and pp:
                c[k]["tp"] += 1
                if values_match(k, g["value"], p["value"], aliases):
                    c[k]["vtp"] += 1
                else:
                    c[k]["vfp"] += 1
                    c[k]["vfn"] += 1
                    errors.append((cid, k, "wrong value", g["value"], p["value"], g.get("note"), p.get("quote")))
            elif pp:
                c[k]["fp"] += 1
                c[k]["vfp"] += 1
                errors.append((cid, k, "extra (gold absent)", None, p["value"], g.get("note"), p.get("quote")))
            elif gp:
                c[k]["fn"] += 1
                c[k]["vfn"] += 1
                errors.append((cid, k, "missed", g["value"], None, g.get("note"), g.get("quote")))
    return {"fields": c, "errors": errors, "failed": failed}


def prf(tp: int, fp: int, fn: int) -> tuple[float | None, float | None, float | None]:
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    return p, r, f
