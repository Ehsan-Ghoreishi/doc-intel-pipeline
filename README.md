# doc-intel-pipeline

Extracts structured fields from commercial contracts (CUAD) and compares two approaches:
OCR + text LLM versus multimodal LLM, with schema validation, hallucination checks and
per-field precision/recall.

Status: Day 3 (data, gold labels, schema).

## Setup

```bash
uv venv --python 3.12
uv pip install -e . pytest
uv run pytest -q
```

## Data

```bash
# CUADv1.json comes from https://github.com/TheAtticusProject/cuad (data.zip)
uv run python scripts/prepare_data.py path/to/CUADv1.json
```

Writes `data/contracts/`, `data/spans/` and `data/split.json` (dev 30 / test 40 / pool 440).
