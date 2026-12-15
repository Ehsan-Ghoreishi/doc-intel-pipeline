"""Load an arbitrary file (txt or pdf) for pipeline A (text) or B (page images)."""
from __future__ import annotations

from pathlib import Path

from .render import MAX_PAGES, render_pages


def pdf_overlays(path: str) -> int:
    """Number of annotations (typed text, ink, stamps), filled form fields and large embedded pictures in a PDF.
    These are not part of the text layer, so text mode cannot see them."""
    import pymupdf

    n = small = 0
    with pymupdf.open(path) as doc:
        for page in doc:
            n += sum(1 for a in page.annots() if a.type[1] not in ("Popup", "Link"))
            n += sum(1 for w in (page.widgets() or []) if str(w.field_value or "").strip())
            area = page.rect.width * page.rect.height
            # a large embedded picture (scan, flattened handwriting) is invisible to the text layer; logos are small
            for im in page.get_image_info():
                if pymupdf.Rect(im["bbox"]).get_area() > 0.15 * area:
                    n += 1
                else:
                    small += 1
    # many small pictures are typically handwriting or stamps pasted onto a form (a logo or two is normal)
    return n + (small if small >= 4 else 0)


def load_document(path: str, mode: str = "text") -> tuple[str, list[bytes] | None, list[str]]:
    """Return (text, pages, warnings). text is the grounding reference (may be empty for scans)."""
    p = Path(path)
    warnings: list[str] = []
    if p.suffix.lower() == ".pdf":
        import pymupdf

        doc = pymupdf.open(p)
        text = "\n\n".join(page.get_text() for page in doc)
        pages = None
        if mode == "image":
            pages = [page.get_pixmap(dpi=140).tobytes("png") for page in doc]
        overlays = pdf_overlays(path)
        if overlays and mode != "image":
            warnings.append(f"PDF has {overlays} annotation/form-field/large-image objects (typed or handwritten entries, scans) that may not be in the "
                            "text layer. Text mode cannot see them; use --mode image.")
        if len(text.strip()) < 50 * max(1, len(doc)):
            warnings.append("PDF has little or no text layer (scan?). Text mode will fail; use --mode image. "
                            "Grounding is skipped when there is no text.")
        if len(doc) > MAX_PAGES and mode == "image":
            warnings.append(f"{len(doc)} pages exceeds the {MAX_PAGES}-page limit per request.")
        return text, pages, warnings
    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        data = p.read_bytes()
        if len(data) > 5_000_000:
            warnings.append("Image is larger than 5 MB (API limit per image); reduce its size.")
        warnings.append("Image file: no text layer, so quotes cannot be checked against the document.")
        return "", [data], warnings
    if p.suffix.lower() == ".docx":
        import docx

        d = docx.Document(str(p))
        parts = [para.text for para in d.paragraphs]
        for table in d.tables:                      # tables are appended after the paragraphs (order is not kept)
            for row in table.rows:
                parts.append(" | ".join(c.text.strip() for c in row.cells))
        if mode == "image":
            warnings.append("Word files have no page layout here; convert to PDF for image mode. Using text only.")
        return "\n\n".join(parts), None, warnings
    if p.suffix.lower() in (".html", ".htm"):
        from html.parser import HTMLParser

        class _Text(HTMLParser):
            def __init__(self):
                super().__init__()
                self.out, self.skip = [], 0

            def handle_starttag(self, tag, attrs):
                if tag in ("script", "style", "noscript", "head"):
                    self.skip += 1
                elif tag in ("p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table"):
                    self.out.append("\n")
                elif tag in ("td", "th"):
                    self.out.append(" | ")

            def handle_endtag(self, tag):
                if tag in ("script", "style", "noscript", "head") and self.skip:
                    self.skip -= 1

            def handle_data(self, data):
                if not self.skip:
                    self.out.append(data)

        raw = p.read_bytes()
        try:
            html = raw.decode("utf-8")
        except UnicodeDecodeError:
            html = raw.decode("cp1251", errors="replace")      # common for old Russian pages
        parser = _Text()
        parser.feed(html)
        import re as _re
        text = _re.sub(r"\n\s*\n+", "\n\n", "".join(parser.out)).strip()
        if mode == "image":
            warnings.append("HTML has no page layout; using its text.")
        return text, None, warnings
    if p.suffix.lower() == ".doc":
        raise SystemExit("Old .doc format is not supported. Open it in Word and save as .docx or PDF.")
    text = p.read_text(errors="replace")
    pages = render_pages(text) if mode == "image" else None
    return text, pages, warnings
