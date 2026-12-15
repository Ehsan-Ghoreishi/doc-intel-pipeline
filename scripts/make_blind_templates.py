"""Create blind/<id>.json templates for 10 test contracts you label yourself, WITHOUT opening gold/.

Contracts: test split, not in evals/test_subset10.json, up to 40k chars, seed 42.
Fill present (true/false), value, quote per docs/02-gold-guidelines.md. No CUAD hints are included.
"""
import json
import random
from pathlib import Path

split = json.load(open("data/split.json"))["test"]
used = set(json.load(open("evals/test_subset10.json"))["ids"])
cand = sorted(c for c in split if c not in used and Path(f"data/contracts/{c}.txt").stat().st_size <= 40_000)
random.Random(42).shuffle(cand)
pick = sorted(cand[:10])
Path("blind").mkdir(exist_ok=True)
keys = ["parties", "agreement_date", "effective_date", "expiration_date", "renewal_term", "governing_law",
        "termination_for_convenience", "renewal_notice_period", "liability_cap", "non_compete"]
for cid in pick:
    p = Path("blind") / f"{cid}.json"
    if not p.exists():
        doc = {"contract_id": cid, **{k: {"present": None, "value": None, "quote": None} for k in keys}}
        p.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    n = Path(f"data/contracts/{cid}.txt").stat().st_size
    print(f"{n:6d} chars  {cid}")
print("\nRead a contract:  less 'data/contracts/<id>.txt'   (do not open gold/)")
