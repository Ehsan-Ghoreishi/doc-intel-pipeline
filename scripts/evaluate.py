"""Per-field precision / recall / F1 of one or more runs against the gold labels.

  uv run python scripts/evaluate.py a_test10 b_test10 --ids evals/test_subset10.json --out docs/09-results.md
Aliases for party names: evals/aliases.json  {"normalized variant": "canonical"}  (optional).
"""
import argparse
import json
from pathlib import Path

from docintel.evaluate import KEYS, prf, score, wilson

ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="+")
ap.add_argument("--ids", default="evals/test_subset10.json", help="JSON with 'ids', or 'all' for every gold file")
ap.add_argument("--out", default=None)
args = ap.parse_args()

ids = sorted(p.stem for p in Path("gold").glob("*.json")) if args.ids == "all" else json.load(open(args.ids))["ids"]
alias_path = Path("evals/aliases.json")
aliases = json.load(open(alias_path)) if alias_path.exists() else {}


def fmt(x):
    return "  - " if x is None else f"{x:.2f}"


def ci(k, n):
    lo, hi = wilson(k, n)
    return f"{lo:.2f}-{hi:.2f}"


lines = [f"Evaluation on {len(ids)} contracts, runs: {', '.join(args.runs)}\n"]
res = {r: score(ids, r, aliases) for r in args.runs}
for r in args.runs:
    s = json.load(open(Path("runs", r, "summary.json")))
    lines.append(f"- {r}: modality={s.get('modality', 'text')} prompt={s['prompt']} ok={s['ok']}/{s['n']} "
                 f"tokens in/out={s['input_tokens']}/{s['output_tokens']} retried={s.get('retried', 0)} "
                 f"dropped_fields={s.get('dropped_fields', 0)}")
    if res[r]["failed"]:
        lines.append(f"  failed contracts (their gold fields count as missed): {res[r]['failed']}")
lines.append("")
for mode, (a, b, c_) in (("PRESENCE (is the field found?)", ("tp", "fp", "fn")),
                         ("VALUE (strict: a wrong value is a FP and a FN)", ("vtp", "vfp", "vfn"))):
    lines.append(f"### {mode}\n")
    lines.append("| field | gold+ | " + " | ".join(f"{r}: P / R / F1 (TP,FP,FN) | R 95% CI" for r in args.runs) + " |")
    lines.append("|---|---|" + "---|---|" * len(args.runs))
    tot = {r: [0, 0, 0] for r in args.runs}
    for k in KEYS:
        row = [k, str(res[args.runs[0]]["fields"][k]["n_gold"])]
        for r in args.runs:
            c = res[r]["fields"][k]
            p, rc, f = prf(c[a], c[b], c[c_])
            for i, key in enumerate((a, b, c_)):
                tot[r][i] += c[key]
            row.append(f"{fmt(p)} / {fmt(rc)} / {fmt(f)} ({c[a]},{c[b]},{c[c_]})")
            row.append(ci(c[a], c[a] + c[c_]) if c[a] + c[c_] else "-")
        lines.append("| " + " | ".join(row) + " |")
    row = ["**micro-average**", ""]
    for r in args.runs:
        p, rc, f = prf(*tot[r])
        row += [f"{fmt(p)} / {fmt(rc)} / {fmt(f)} ({tot[r][0]},{tot[r][1]},{tot[r][2]})",
                ci(tot[r][0], tot[r][0] + tot[r][2])]
    lines.append("| " + " | ".join(row) + " |\n")
lines.append("### Errors (for Day 10 error analysis)\n")
for r in args.runs:
    lines.append(f"**{r}**\n")
    for cid, k, kind, g, p, note, quote in res[r]["errors"]:
        lines.append(f"- {cid[:50]} | {k} | {kind} | gold={json.dumps(g, ensure_ascii=False)[:120]} | pred={json.dumps(p, ensure_ascii=False)[:120]}")
        lines.append(f"    gold note: {note} | {'gold' if kind == 'missed' else 'pred'} quote: {(quote or '')[:200]}")
    lines.append("")
text = "\n".join(lines)
print(text)
if args.out:
    Path(args.out).write_text(text + "\n")
