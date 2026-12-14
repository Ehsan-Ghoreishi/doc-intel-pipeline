"""Check one prompt version on the synthetic duration cases (cheap: ~20 short requests).

  uv run python scripts/run_duration_cases.py a_v1
  uv run python scripts/run_duration_cases.py a_v2
"""
import json
import sys

from docintel.pipeline_a import DEFAULT_MODEL, extract

FIELDS = ["expiration_date", "renewal_term", "renewal_notice_period"]


def norm(v):
    return json.loads(json.dumps(v, sort_keys=True))


def run(prompt, client, model=DEFAULT_MODEL):
    cases = json.load(open("evals/duration_cases.json"))
    rows, passed = [], 0
    for c in cases:
        r = extract(c["id"], c["text"], client, model=model, prompt_name=prompt)
        if r.error:
            rows.append((c["id"], c["format"], "ERROR", r.error[:80]))
            continue
        bad = []
        for f in FIELDS:
            got = r.parsed[f]
            exp = c["expected"][f]
            if got["present"] != exp["present"] or norm(got["value"]) != norm(exp["value"]):
                bad.append(f"{f}: got {got['present']}/{got['value']} want {exp['present']}/{exp['value']}")
        passed += not bad
        rows.append((c["id"], c["format"], "ok" if not bad else "FAIL", "; ".join(bad)))
    return passed, len(cases), rows


if __name__ == "__main__":
    import anthropic

    prompt = sys.argv[1]
    passed, n, rows = run(prompt, anthropic.Anthropic())
    for cid, fmt, status, detail in rows:
        print(f"{cid:4} {status:5} {fmt:42} {detail}")
    print(f"\n{prompt}: {passed}/{n} cases fully correct")
