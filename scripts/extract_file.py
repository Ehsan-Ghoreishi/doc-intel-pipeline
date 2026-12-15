"""Run the pipeline on ONE file of yours (.txt, .pdf or .docx) and print the extracted JSON.

  uv run python scripts/extract_file.py my_contract.pdf                 # text mode (PDF with a text layer, or .txt)
  uv run python scripts/extract_file.py my_scan.pdf --mode image        # page images (scans)

PRIVACY: the document is sent to the Anthropic API. Do not use confidential or personal documents unless you are allowed to.
Needs ANTHROPIC_API_KEY in your shell. Cost: about 0.05 USD per 20 pages in text mode, about 2x in image mode.
"""
import argparse
import json
import sys

from docintel.file_input import load_document
from docintel.pipeline_a import DEFAULT_MODEL, extract

ap = argparse.ArgumentParser()
ap.add_argument("path")
ap.add_argument("--mode", choices=["text", "image"], default="text")
ap.add_argument("--prompt", default="a_v3")
ap.add_argument("--model", default=DEFAULT_MODEL)
args = ap.parse_args()

text, pages, warnings = load_document(args.path, args.mode)
for w in warnings:
    print("WARNING:", w, file=sys.stderr)
if args.mode == "text" and len(text.strip()) < 50:
    sys.exit("No text found in the file. Try --mode image.")
print(f"{args.mode} mode: {len(text):,} chars" + (f", {len(pages)} pages" if pages else ""), file=sys.stderr)

import anthropic  # noqa: E402

res = extract("file", text, anthropic.Anthropic(), model=args.model, prompt_name=args.prompt,
              ground=bool(text.strip()), retries=1, pages=pages)
if res.error:
    sys.exit(f"ERROR: {res.error[:500]}")
out = {k: v for k, v in res.parsed.items() if k != "contract_id"}
print(json.dumps(out, indent=2, ensure_ascii=False))
print(f"\ntokens in/out: {res.usage['input_tokens']}/{res.usage['output_tokens']}  attempts: {res.attempts}  "
      f"dropped (ungrounded): {list(res.dropped) or 'none'}", file=sys.stderr)
