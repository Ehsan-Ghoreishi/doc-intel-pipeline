"""Run pipeline A on a split.

  uv run python scripts/run_pipeline_a.py --split dev --limit 3 --run a_v1_dev_smoke

Needs ANTHROPIC_API_KEY in your shell. Writes runs/<run>/<id>.json and runs/<run>/summary.json.
"""
import argparse
import json
import sys
from pathlib import Path

from docintel.pipeline_a import DEFAULT_MODEL, extract

ap = argparse.ArgumentParser()
ap.add_argument("--split", choices=["dev", "test"], default="dev")
ap.add_argument("--limit", type=int, default=None)
ap.add_argument("--run", required=True)
ap.add_argument("--prompt", default="a_v1")
ap.add_argument("--model", default=DEFAULT_MODEL)
ap.add_argument("--ids-file", default=None, help="JSON with an 'ids' list (overrides --split ids)")
ap.add_argument("--only-shorter", type=int, default=None, help="run only contracts up to this many chars")
ap.add_argument("--images", action="store_true", help="pipeline B: send page images instead of text")
ap.add_argument("--allow-test", action="store_true", help="required to touch the test split (Day 9 only)")
ap.add_argument("--ground", action="store_true", help="check quotes and party names against the contract text")
ap.add_argument("--retries", type=int, default=0, help="extra model calls after a validation or grounding failure")
ap.add_argument("--context-chars", type=int, default=None,
                help="shorten contracts longer than this many chars (keywords + head + tail)")
ap.add_argument("--only-longer", type=int, default=None,
                help="run only contracts longer than this many chars (cheap experiments)")
args = ap.parse_args()

import anthropic  # imported late so tests do not need it

client = anthropic.Anthropic()
ids = json.load(open("data/split.json"))[args.split]
if args.ids_file:
    ids = json.load(open(args.ids_file))["ids"]
    args.split = "test" if set(ids) <= set(json.load(open("data/split.json"))["test"]) else args.split
if args.split == "test" and not args.allow_test:
    sys.exit("The test split is reserved for the Day 9 evaluation. Add --allow-test only then.")
if args.only_shorter:
    ids = [c for c in ids if Path(f"data/contracts/{c}.txt").stat().st_size <= args.only_shorter]
if args.only_longer:
    ids = [c for c in ids if Path(f"data/contracts/{c}.txt").stat().st_size > args.only_longer]
if args.limit:
    ids = ids[: args.limit]
out = Path("runs") / args.run
out.mkdir(parents=True, exist_ok=True)

summary = {"modality": "image" if args.images else "text", "model": args.model, "prompt": args.prompt, "split": args.split, "n": len(ids),
           "ok": 0, "failed": {}, "input_tokens": 0, "output_tokens": 0,
           "retried": 0, "dropped_fields": 0}
for i, cid in enumerate(ids, 1):
    path = out / f"{cid}.json"
    if path.exists():
        r = json.load(open(path))
    else:
        text = Path(f"data/contracts/{cid}.txt").read_text(errors="replace")
        pages = None
        if args.images:
            from docintel.render import render_pages
            pages = render_pages(text)
        res = extract(cid, text, client, model=args.model, prompt_name=args.prompt,
                      context_chars=args.context_chars, ground=args.ground, retries=args.retries, pages=pages)
        r = res.__dict__
        path.write_text(json.dumps(r, indent=2, ensure_ascii=False))
    summary["input_tokens"] += r["usage"].get("input_tokens", 0)
    summary["output_tokens"] += r["usage"].get("output_tokens", 0)
    summary["retried"] += r.get("attempts", 1) > 1
    summary["dropped_fields"] += len(r.get("dropped") or {})
    if r["error"]:
        summary["failed"][cid] = r["error"][:200]
    else:
        summary["ok"] += 1
    print(f"[{i}/{len(ids)}] {'OK ' if not r['error'] else 'ERR'} {cid[:60]}", file=sys.stderr)
(out / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps({k: v for k, v in summary.items() if k != "failed"}, indent=2))
print("failed:", len(summary["failed"]))
