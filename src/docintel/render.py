"""Render contract text to page images for pipeline B (multimodal).

CUAD has no PDFs, so pages are drawn from the plain text: monospace, US Letter, fixed layout.
These pages are CLEAN (no scan noise, skew or stamps). Pipeline B results are therefore an upper bound for
real scans; say so wherever B is reported.
Non-ASCII characters are mapped to ASCII (base-14 Courier has no unicode); grounding normalizes the same way.
"""
from __future__ import annotations

import re
import textwrap

PAGE_W, PAGE_H = 612, 792            # points, US Letter
MARGIN = 54
FONT, SIZE, LEAD = "cour", 9.0, 10.6  # Courier 9pt: char width 5.4pt -> 96 chars per line
COLS = int((PAGE_W - 2 * MARGIN) / (SIZE * 0.6))
LINES = int((PAGE_H - 2 * MARGIN) / LEAD)
MAX_PAGES = 100                       # API limit on images per request

_ASCII = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-",
                        "—": "-", " ": " ", "•": "*", "®": "(R)", "™": "(TM)",
                        "©": "(c)", "…": "..."})


def layout(text: str) -> list[list[str]]:
    """Wrap text into pages of lines."""
    text = text.translate(_ASCII).replace("\t", "    ").replace("\r", "")
    text = "".join(ch if ord(ch) < 128 else "?" for ch in text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines: list[str] = []
    for para in text.split("\n"):
        lines.extend(textwrap.wrap(para, COLS, break_long_words=True, replace_whitespace=False,
                                   drop_whitespace=True) or [""])
    return [lines[i:i + LINES] for i in range(0, len(lines), LINES)] or [[""]]


def render_pages(text: str, dpi: int = 140) -> list[bytes]:
    """Return PNG bytes per page."""
    import pymupdf  # imported late so the rest of the package works without it

    out = []
    for page_lines in layout(text):
        doc = pymupdf.open()
        page = doc.new_page(width=PAGE_W, height=PAGE_H)
        y = MARGIN
        for ln in page_lines:
            if ln:
                page.insert_text((MARGIN, y), ln, fontname=FONT, fontsize=SIZE)
            y += LEAD
        out.append(page.get_pixmap(dpi=dpi).tobytes("png"))
        doc.close()
    return out


def media_type(data: bytes) -> str:
    """Image media type from magic bytes (the API accepts png, jpeg, gif, webp)."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"GIF8":
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("unsupported image type (use png, jpeg, gif or webp)")
