"""Turn one CUAD contract into a test file of your choice: .docx, or .pdf WITH a text layer.

  uv run python scripts/make_sample.py data/contracts/<id>.txt inbox/sample.docx
  uv run python scripts/make_sample.py data/contracts/<id>.txt inbox/sample.pdf --pages 6
(For a scanned-looking PDF use scripts/make_messy.py.)
"""
import argparse

from docintel.render import COLS, FONT, LEAD, MARGIN, PAGE_H, PAGE_W, SIZE, layout

ap = argparse.ArgumentParser()
ap.add_argument("text_file")
ap.add_argument("out")
ap.add_argument("--pages", type=int, default=None, help="first N pages only (pdf), or N*4000 chars (docx)")
args = ap.parse_args()
text = open(args.text_file, errors="replace").read()

if args.out.lower().endswith(".docx"):
    import docx

    if args.pages:
        text = text[: args.pages * 4000]
    d = docx.Document()
    for para in text.replace("\r", "").split("\n\n"):
        d.add_paragraph(" ".join(para.split()))
    d.save(args.out)
elif args.out.lower().endswith(".pdf"):
    import pymupdf

    doc = pymupdf.open()
    for lines in layout(text)[: args.pages]:
        page = doc.new_page(width=PAGE_W, height=PAGE_H)
        y = MARGIN
        for ln in lines:
            if ln:
                page.insert_text((MARGIN, y), ln, fontname=FONT, fontsize=SIZE)
            y += LEAD
    doc.save(args.out)
else:
    raise SystemExit("output must end with .docx or .pdf")
print("wrote", args.out)
