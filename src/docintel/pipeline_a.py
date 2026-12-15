"""Pipeline A: contract text -> LLM (structured output) -> validated ContractExtraction.

The CUAD release has plain text only, so "OCR output" here is that text.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from .context import select_context
from .render import MAX_PAGES, media_type
from .grounding import check_grounding, drop_fields, feedback_message
from .schema import ContractExtraction

PROMPT_DIR = Path(__file__).resolve().parents[2] / "prompts"
DEFAULT_MODEL = os.environ.get("DOCINTEL_MODEL", "claude-sonnet-5-5")


def output_schema() -> dict:
    """JSON schema for structured outputs (SDK strips what the API does not support)."""
    import anthropic

    schema = anthropic.transform_schema(ContractExtraction)
    # contract_id is filled by us, not the model.
    schema["properties"].pop("contract_id", None)
    if "contract_id" in schema.get("required", []):
        schema["required"].remove("contract_id")
    return schema


def build_messages(contract_text: str) -> list[dict]:
    return [{"role": "user", "content": f"<contract>\n{contract_text}\n</contract>"}]


IMAGE_INSTRUCTION = ("The contract is given as page images, in order. Read all pages. Copy every quote exactly, "
                     "character for character, from the pages.")


def build_image_messages(pages: list[bytes]) -> list[dict]:
    import base64

    blocks: list[dict] = []
    for i, png in enumerate(pages, 1):
        blocks.append({"type": "text", "text": f"Page {i} of {len(pages)}"})
        blocks.append({"type": "image", "source": {"type": "base64", "media_type": media_type(png),
                                                   "data": base64.b64encode(png).decode()}})
    blocks.append({"type": "text", "text": IMAGE_INSTRUCTION})
    return [{"role": "user", "content": blocks}]


@dataclass
class Result:
    contract_id: str
    raw: dict | None = None            # model output as returned
    parsed: dict | None = None         # validated, normalized
    error: str | None = None           # validation or API error
    usage: dict = field(default_factory=dict)
    attempts: int = 1                  # model calls made (1 + retries)
    dropped: dict = field(default_factory=dict)   # fields demoted to present=false by the grounding check


def _call(client, model, system, messages):
    return client.messages.create(
        model=model,
        max_tokens=16000,
        system=system,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": output_schema()}},
        messages=messages,
    )


def extract(contract_id: str, text: str, client, model: str = DEFAULT_MODEL,
            prompt_name: str = "a_v1", max_chars: int = 600_000,
            context_chars: int | None = None, ground: bool = False, retries: int = 0,
            pages: list[bytes] | None = None) -> Result:
    """ground: check quotes/party names against the text. retries: extra model calls after a validation
    or grounding failure (the failure is sent back to the model). Fields still ungrounded after the last
    attempt are demoted to present=false and listed in Result.dropped."""
    system = (PROMPT_DIR / f"{prompt_name}.txt").read_text()
    if len(text) > max_chars:
        return Result(contract_id, error=f"too_long:{len(text)}")
    ctx = {}
    source = text
    if context_chars:
        text, ctx = select_context(text, max_chars=context_chars)
    if pages is not None:     # pipeline B: the model sees page images; `text` is only the grounding reference
        if not pages or len(pages) > MAX_PAGES:
            return Result(contract_id, error=f"pages:{len(pages)}")
        messages = build_image_messages(pages)
    else:
        messages = build_messages(text)
    usage = {"input_tokens": 0, "output_tokens": 0, **ctx}
    raw = None
    for attempt in range(1, retries + 2):
        last = attempt == retries + 1
        try:
            resp = _call(client, model, system, messages)
        except Exception as e:  # network, rate limit, context length
            return Result(contract_id, raw=raw, usage=usage, attempts=attempt, error=f"api:{type(e).__name__}:{e}")
        usage["input_tokens"] += resp.usage.input_tokens
        usage["output_tokens"] += resp.usage.output_tokens
        if getattr(resp, "stop_reason", None) in ("refusal", "max_tokens"):
            return Result(contract_id, usage=usage, attempts=attempt, error=f"stop:{resp.stop_reason}")
        block = next((b for b in resp.content if getattr(b, "type", "") == "text"), None)
        if block is None:
            return Result(contract_id, usage=usage, attempts=attempt, error="no_text_block")
        try:
            raw = json.loads(block.text)
        except json.JSONDecodeError as e:
            return Result(contract_id, usage=usage, attempts=attempt, error=f"json:{e}")
        try:
            parsed = ContractExtraction.model_validate({**raw, "contract_id": contract_id})
        except ValidationError as e:
            err = f"validation:{e.error_count()} errors:{e}"
            if last:
                return Result(contract_id, raw=raw, usage=usage, attempts=attempt, error=err)
            messages = messages + [{"role": "assistant", "content": block.text},
                                   {"role": "user", "content": "The JSON failed schema validation:\n"
                                    + str(e)[:1500] + "\nReturn the complete corrected JSON."}]
            continue
        data = json.loads(parsed.model_dump_json())
        bad = check_grounding(data, source) if ground else {}
        if bad and not last:
            messages = messages + [{"role": "assistant", "content": block.text},
                                   {"role": "user", "content": feedback_message(bad)}]
            continue
        if bad:
            data = drop_fields(data, bad)
        return Result(contract_id, raw=raw, parsed=data, usage=usage, attempts=attempt, dropped=bad)
    raise AssertionError("unreachable")
