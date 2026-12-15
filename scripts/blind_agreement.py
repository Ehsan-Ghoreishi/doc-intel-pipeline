"""Compare your blind labels (blind/*.json) with gold/ using the same scorer as the pipelines.

  uv run python scripts/blind_agreement.py
Reports per-field presence and strict-value agreement (gold = reference) and every disagreement with the gold note.
"""
import json
import sys
from pathlib import Path

from docintel.evaluate import KEYS, prf, score
from docintel.schema import ContractExtraction

ids = sorted(p.stem for p in Path("blind").glob("*.json"))
out = Path("runs/blind")
out.mkdir(parents=True, exist_ok=True)
for cid in ids:
    d = json.load(open(f"blind/{cid}.json"))
    if any(d[k]["present"] is None for k in KEYS):
        sys.exit(f"{cid}: some fields still have present=null. Finish labeling first.")
    parsed = json.loads(ContractExtraction.model_validate(d).model_dump_json())   # checks formats like the pipelines
    (out / f"{cid}.json").write_text(json.dumps({"contract_id": cid, "parsed": parsed, "error": None}))
(out / "summary.json").write_text(json.dumps({"prompt": "blind", "ok": len(ids), "n": len(ids), "input_tokens": 0, "output_tokens": 0}))
res = score(ids, "blind")
print(f"{len(ids)} contracts labeled by you vs gold\n")
print(f"{'field':30s} gold+  presence P/R/F1 (TP,FP,FN)    value P/R/F1")
tot = [0, 0, 0, 0, 0, 0]
for k in KEYS:
    c = res["fields"][k]
    f = lambda x: "  - " if x is None else f"{x:.2f}"  # noqa: E731
    p1, r1, f1 = prf(c["tp"], c["fp"], c["fn"])
    p2, r2, f2 = prf(c["vtp"], c["vfp"], c["vfn"])
    print(f"{k:30s} {c['n_gold']:4d}  {f(p1)}/{f(r1)}/{f(f1)} ({c['tp']},{c['fp']},{c['fn']})   {f(p2)}/{f(r2)}/{f(f2)}")
    for i, key in enumerate(("tp", "fp", "fn", "vtp", "vfp", "vfn")):
        tot[i] += c[key]
print("micro presence F1: %.2f   micro value F1: %.2f" % (prf(*tot[:3])[2] or 0, prf(*tot[3:])[2] or 0))
print("\nDisagreements (gold is the reference, but check both sides; if you are right, note it for gold defects):")
for cid, k, kind, g, p, note, quote in res["errors"]:
    print(f"- {cid[:45]} | {k} | {kind} | gold={json.dumps(g, ensure_ascii=False)[:80]} | yours={json.dumps(p, ensure_ascii=False)[:80]} | gold note: {note}")
