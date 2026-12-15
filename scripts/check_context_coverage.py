"""Offline (free) check: how many CUAD spans of dev survive context selection?

  uv run python scripts/check_context_coverage.py [max_chars]
"""
import json
import re
import sys

from docintel.context import select_context

max_chars = int(sys.argv[1]) if len(sys.argv) > 1 else 60_000
ws = lambda x: re.sub(r"\s+", " ", x)  # noqa: E731
lost: dict[str, int] = {}
total = kept_total = orig_total = 0
for c in json.load(open("data/split.json"))["dev"]:
    t = open(f"data/contracts/{c}.txt", errors="replace").read()
    o, info = select_context(t, max_chars)
    orig_total += len(t)
    kept_total += len(o)
    if not info["selected"]:
        continue
    o = ws(o)
    for k, v in json.load(open(f"data/spans/{c}.json")).items():
        for x in v:
            x = x if isinstance(x, str) else x.get("text", "")
            if not x:
                continue
            total += 1
            if ws(x)[:80] not in o:
                lost[k] = lost.get(k, 0) + 1
                print("LOST", k, c[:40])
print("lost by field:", lost, "of", total, "spans in shortened contracts")
print(f"chars: {orig_total} -> {kept_total} ({100 - 100 * kept_total // orig_total}% less)")
