"""Make a MESSY scanned-looking PDF from a contract text, to test pipeline B on bad input.

  uv run python scripts/make_messy.py data/contracts/<id>.txt out.pdf [--pages 4] [--seed 1]
Degradation per page: random rotation (up to 2 degrees), shift, blur, grayscale noise, uneven lighting, low JPEG quality.
Still simulated: real scans also have stamps, handwriting, tables, folds and shadows.
"""
import argparse
import io
import random

from PIL import Image, ImageFilter, ImageEnhance, ImageChops

from docintel.render import render_pages

ap = argparse.ArgumentParser()
ap.add_argument("text_file")
ap.add_argument("out_pdf")
ap.add_argument("--pages", type=int, default=4, help="first N pages only (cost)")
ap.add_argument("--seed", type=int, default=1)
args = ap.parse_args()

rng = random.Random(args.seed)
text = open(args.text_file, errors="replace").read()
out = []
for png in render_pages(text)[: args.pages]:
    im = Image.open(io.BytesIO(png)).convert("L")
    im = im.rotate(rng.uniform(-2.0, 2.0), resample=Image.BICUBIC, expand=False, fillcolor=255)
    im = ImageChops.offset(im, rng.randint(-12, 12), rng.randint(-12, 12))
    im = im.filter(ImageFilter.GaussianBlur(rng.uniform(0.6, 1.1)))
    noise = Image.effect_noise(im.size, 28)
    im = ImageChops.multiply(im, ImageChops.lighter(noise, Image.new("L", im.size, 200)))
    # uneven lighting: dark gradient on one side
    grad = Image.linear_gradient("L").resize(im.size).rotate(rng.choice([0, 90, 180, 270]))
    im = ImageChops.multiply(im, ImageChops.lighter(grad, Image.new("L", im.size, 170)))
    im = ImageEnhance.Contrast(im).enhance(0.85)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=35)
    out.append(Image.open(io.BytesIO(buf.getvalue())).convert("RGB"))
out[0].save(args.out_pdf, save_all=True, append_images=out[1:], resolution=140)
print(f"wrote {args.out_pdf} ({len(out)} pages, image-only: no text layer)")
