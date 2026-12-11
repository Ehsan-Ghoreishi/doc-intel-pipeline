"""Create gold/<id>.json templates for the test split, to be filled in by hand.

Each field has: present (bool|null), value (normalized, see docs/02-gold-guidelines.md),
quote (verbatim text from the contract). `_cuad_hint` shows CUAD's labeled spans to
speed up reading; it is ignored by the evals.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    split = json.load(open(ROOT / "data" / "split.json"))
    out = ROOT / "gold"
    out.mkdir(exist_ok=True)
    fields = json.load(open(ROOT / "data" / "spans" / f"{split['test'][0]}.json")).keys()
    for cid in split["test"]:
        path = out / f"{cid}.json"
        if path.exists():
            continue
        hints = json.load(open(ROOT / "data" / "spans" / f"{cid}.json"))
        doc = {"contract_id": cid}
        for f in fields:
            doc[f] = {"present": None, "value": None, "quote": None, "_cuad_hint": hints[f]}
        path.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print(f"{len(split['test'])} templates in gold/")


if __name__ == "__main__":
    main()
