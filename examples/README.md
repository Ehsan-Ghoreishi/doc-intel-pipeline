# Real outputs of universal mode

Outputs of `scripts/ask_doc.py` copied unchanged from runs on the author's machine (claude-sonnet-5-5, `--lang fa --show-quotes`).
Inputs were public or invented documents; no confidential data. The German form is the public Haufe/GdW lease template filled in by hand with invented data.

- `mietvertrag_handwritten_image.md`: handwritten values read from page images; includes the one probable misread digit (postcode in the summary).
- `negative_article_html.md`: a web article about service contracts; the model returns "not found" instead of inventing parties or a penalty.
- `negative_blank_form_text_mode.md`: the same lease form in text mode before the fix; shows the silent failure (docs/13).
