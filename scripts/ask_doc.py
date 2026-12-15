"""Any document, any language -> clean JSON + readable report. Ask your own questions or list the fields you want.

  uv run python scripts/ask_doc.py inbox/doc.pdf
  uv run python scripts/ask_doc.py inbox/doc.pdf --fields "seller, buyer, total amount, due date" --lang fa
  uv run python scripts/ask_doc.py inbox/scan.jpg --ask "When must I pay?" --ask "Who signs?" --lang de
Files: .pdf .docx .html .txt .png .jpg .jpeg .webp .gif. --mode auto picks image mode for scans, photos and Arabic-script PDFs.
PRIVACY: the document is sent to the Anthropic API. Needs ANTHROPIC_API_KEY in the shell.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from docintel.file_input import load_document, pdf_overlays
from docintel.pipeline_a import DEFAULT_MODEL
from docintel.universal import ask, report

ap = argparse.ArgumentParser()
ap.add_argument("path")
ap.add_argument("--fields", default="", help="comma-separated field names you want")
ap.add_argument("--ask", action="append", default=[], help="a question (repeatable)")
ap.add_argument("--lang", default=None, help="output language, e.g. fa, de, ru, en (default: language of your questions or the document)")
ap.add_argument("--mode", choices=["auto", "text", "image"], default="auto")
ap.add_argument("--model", default=DEFAULT_MODEL)
ap.add_argument("--show-quotes", action="store_true", help="add the exact source quote next to every value, to verify by eye")
ap.add_argument("--out", default=None, help="write JSON to this file; the report goes to <name>.md")
args = ap.parse_args()

if not Path(args.path).is_file():
    inbox = sorted(p.name for p in Path("inbox").glob("*")) if Path("inbox").is_dir() else []
    sys.exit(f"File not found: {args.path}\nThe name in the command must be the real file name. Files in inbox/: {inbox or 'none (copy your file there first)'}")
suffix = Path(args.path).suffix.lower()
mode = args.mode
if mode == "auto":
    if suffix in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        mode = "image"
    elif suffix == ".pdf":
        text0, _, _ = load_document(args.path, "text")
        arabic_script = len(re.findall(r"[؀-ۿﭐ-﷿ﹰ-﻿]", text0)) > 20
        # scans have no text layer; Arabic-script text layers are often reversed or in presentation forms
        has_overlays = pdf_overlays(args.path) > 0      # typed/handwritten entries live outside the text layer
        mode = "image" if len(text0.strip()) < 200 or arabic_script or has_overlays else "text"
        if has_overlays:
            print("NOTE: PDF has annotations/form entries outside its text layer; reading it as images.", file=sys.stderr)
    else:
        mode = "text"
text, pages, warnings = load_document(args.path, "image" if mode == "image" else "text")
for w in warnings:
    print("WARNING:", w, file=sys.stderr)
if mode == "image" and suffix == ".pdf" and re.search(r"[؀-ۿ]", text):
    text = ""      # reversed Arabic-script text layers cannot be used to check quotes
    print("NOTE: Arabic-script PDF read as images; quotes will not be checked against the text layer.", file=sys.stderr)
print(f"mode: {mode}" + (f", {len(pages)} page(s)" if pages else f", {len(text):,} chars"), file=sys.stderr)

import anthropic  # noqa: E402

o = ask(text, pages, anthropic.Anthropic(), fields=[f.strip() for f in args.fields.split(",") if f.strip()],
        questions=args.ask, lang=args.lang, model=args.model)
if o.error:
    sys.exit(f"ERROR: {o.error[:500]}")
partial = mode == "image" and bool(text.strip())      # quotes can match the printed text layer only
rep = report(o, args.lang, args.show_quotes, partial=partial)
print(rep)
print(f"\ntokens in/out: {o.usage['input_tokens']}/{o.usage['output_tokens']}  attempts: {o.attempts}  "
      f"quotes checked: {'printed text only' if partial and o.grounded else o.grounded}  removed: {list(o.dropped) or 'none'}", file=sys.stderr)
if args.out:
    Path(args.out).write_text(json.dumps(o.result.model_dump(), indent=2, ensure_ascii=False))
    Path(args.out).with_suffix(".md").write_text(rep)
    print(f"wrote {args.out} and {Path(args.out).with_suffix('.md')}", file=sys.stderr)
