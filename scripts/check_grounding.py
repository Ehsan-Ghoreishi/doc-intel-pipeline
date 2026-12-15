"""Free check: how many quotes in a cached run are NOT in the contract text?

  uv run python scripts/check_grounding.py a_v3_dev
"""
import json
import sys
from pathlib import Path

from docintel.grounding import check_grounding

run = Path("runs") / sys.argv[1]
n = fields = 0
by_field: dict[str, int] = {}
for f in sorted(run.glob("*.json")):
    if f.name == "summary.json":
        continue
    r = json.load(open(f))
    if not r.get("parsed"):
        continue
    n += 1
    src = Path(f"data/contracts/{r['contract_id']}.txt").read_text(errors="replace")
    present = sum(1 for v in r["parsed"].values() if isinstance(v, dict) and v.get("present"))
    fields += present
    bad = check_grounding(r["parsed"], src)
    for k, why in bad.items():
        by_field[k] = by_field.get(k, 0) + 1
        print(f"{r['contract_id'][:45]:45s} {k:28s} {why[:80]}")
print(f"\n{n} contracts, {fields} present fields, {sum(by_field.values())} ungrounded: {by_field}")
