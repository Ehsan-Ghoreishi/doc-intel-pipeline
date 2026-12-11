"""Print a contract's labeled spans with surrounding context.

Usage: python scripts/show_contract.py <contract_id> [field]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data"
CTX = 300


def main(cid: str, only: str | None) -> None:
    text = (ROOT / "contracts" / f"{cid}.txt").read_text()
    spans = json.load(open(ROOT / "spans" / f"{cid}.json"))
    print(f"== {cid} ({len(text)} chars)")
    for field, items in spans.items():
        if only and field != only:
            continue
        print(f"\n--- {field}: {len(items)} span(s)")
        for s in items:
            i = text.find(s)
            lo, hi = max(0, i - CTX), min(len(text), i + len(s) + CTX)
            print(f"[at {i}] ...{text[lo:hi]}...\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
