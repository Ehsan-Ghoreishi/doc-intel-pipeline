"""Rough sanity check of a run against CUAD spans (dev has no gold labels).

  uv run python scripts/quick_check.py a_v1_dev

CUAD spans follow different rules than docs/02-gold-guidelines.md, so treat numbers as
a smoke test, not as the evaluation (that is Day 9, on the gold test split).
"""
import json
import sys
from pathlib import Path

from docintel.fields import FIELDS

run = Path("runs") / sys.argv[1]
keys = list(FIELDS.values())
cnt = {k: {"both": 0, "model_only": 0, "cuad_only": 0, "neither": 0} for k in keys}
diffs = {k: [] for k in keys}
n = 0
for f in sorted(run.glob("*.json")):
    if f.name == "summary.json":
        continue
    r = json.load(open(f))
    if not r.get("parsed"):
        continue
    cid = r["contract_id"]
    spans = json.load(open(f"data/spans/{cid}.json"))
    n += 1
    for k in keys:
        m = r["parsed"][k]["present"]
        c = len(spans.get(k, [])) > 0
        cnt[k]["both" if m and c else "model_only" if m else "cuad_only" if c else "neither"] += 1
        if m != c:
            diffs[k].append((cid[:45], "model" if m else "cuad"))
print(f"{n} contracts\n")
print(f"{'field':30} both  model_only  cuad_only  neither")
for k in keys:
    c = cnt[k]
    print(f"{k:30} {c['both']:4}  {c['model_only']:10}  {c['cuad_only']:9}  {c['neither']:7}")
print("\nDisagreements (id, who says present):")
for k in keys:
    if diffs[k]:
        print(f"- {k}: " + "; ".join(f"{a} [{b}]" for a, b in diffs[k][:6]))
