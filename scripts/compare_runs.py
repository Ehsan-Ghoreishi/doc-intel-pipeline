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

# Free, rough direction check: does each run agree with CUAD span presence on these contracts?
# (CUAD rules differ from ours, so only the difference between the two runs matters.)
print("\nagreement with CUAD presence on these contracts (higher = closer to CUAD):")
print(f"{'field':30s} {a:>18s} {b:>18s}")
tot = {a: 0, b: 0}
for k in keys:
    row = {}
    for r in (a, b):
        ok = 0
        for cid in ids:
            x = json.load(open(Path("runs", r, f"{cid}.json")))
            if x["error"]:
                continue
            spans = json.load(open(f"data/spans/{cid}.json")).get(k, [])
            ok += x["parsed"][k]["present"] == bool(spans)
        row[r] = ok
        tot[r] += ok
    print(f"{k:30s} {row[a]:>18d} {row[b]:>18d}")
print(f"{'total (of ' + str(n * len(keys)) + ')':30s} {tot[a]:>18d} {tot[b]:>18d}")

# Same agreement total, split by contract size, to separate prompt effect (unshortened) from selector effect.
if len(sys.argv) > 3:
    cut = int(sys.argv[3])
    small = [c for c in ids if Path(f"data/contracts/{c}.txt").stat().st_size <= cut]
    large = [c for c in ids if c not in small]
    for name, grp in ((f"<= {cut} chars (unshortened, prompt effect only)", small), (f"> {cut} chars (shortened)", large)):
        print(f"\n{name}: {len(grp)} contracts, max {len(grp) * len(keys)}")
        for r in (a, b):
            ok = 0
            for cid in grp:
                x = json.load(open(Path("runs", r, f"{cid}.json")))
                if x["error"]:
                    continue
                spans = json.load(open(f"data/spans/{cid}.json"))
                ok += sum(x["parsed"][k]["present"] == bool(spans.get(k, [])) for k in keys)
            print(f"  {r:22s} {ok}")
