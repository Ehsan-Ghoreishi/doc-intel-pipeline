"""Compare two runs field by field on the contracts both have.

  uv run python scripts/compare_runs.py a_v3_dev a_v4_long
Prints, per field, how many contracts differ (present or value) and which.
"""
import json
import sys
from pathlib import Path

from docintel.fields import FIELDS

a, b = sys.argv[1], sys.argv[2]
keys = list(FIELDS.values())
ids = sorted(p.stem for p in Path("runs", b).glob("*.json") if p.stem != "summary" and Path("runs", a, p.name).exists())
diff = {k: [] for k in keys}
n = 0
for cid in ids:
    ra, rb = (json.load(open(Path("runs", r, f"{cid}.json"))) for r in (a, b))
    if ra["error"] or rb["error"]:
        print("skip (error):", cid[:60])
        continue
    n += 1
    for k in keys:
        fa, fb = ra["parsed"][k], rb["parsed"][k]
        if (fa["present"], fa["value"]) != (fb["present"], fb["value"]):
            diff[k].append((cid[:45], fa["present"], fa["value"], fb["present"], fb["value"]))
print(f"{n} contracts compared: {a} vs {b}")
for k in keys:
    print(f"{k:30s} differ: {len(diff[k])}")
    for d in diff[k]:
        print("   ", d)
for r in (a, b):
    toks = sum(json.load(open(Path("runs", r, f"{c}.json")))["usage"].get("input_tokens", 0) for c in ids)
    print(f"{r}: input tokens on these contracts: {toks}")
