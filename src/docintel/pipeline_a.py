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


@dataclass
class Result:
    contract_id: str
    raw: dict | None = None            # tool input as returned by the model
    parsed: dict | None = None         # validated, normalized
    error: str | None = None           # validation or API error
    usage: dict = field(default_factory=dict)


def extract(contract_id: str, text: str, client, model: str = DEFAULT_MODEL,
            prompt_name: str = "a_v1", max_chars: int = 600_000,
            context_chars: int | None = None) -> Result:
    system = (PROMPT_DIR / f"{prompt_name}.txt").read_text()
    if len(text) > max_chars:
        return Result(contract_id, error=f"too_long:{len(text)}")
    ctx = {}
    if context_chars:
        text, ctx = select_context(text, max_chars=context_chars)
    try:
        resp = client.messages.create(
            model=model,
            max_tokens=16000,
            system=system,
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": output_schema()}},
            messages=build_messages(text),
        )
    except Exception as e:  # network, rate limit, context length
        return Result(contract_id, error=f"api:{type(e).__name__}:{e}")
    usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens, **ctx}
    if getattr(resp, "stop_reason", None) in ("refusal", "max_tokens"):
        return Result(contract_id, usage=usage, error=f"stop:{resp.stop_reason}")
    block = next((b for b in resp.content if getattr(b, "type", "") == "text"), None)
    if block is None:
        return Result(contract_id, usage=usage, error="no_text_block")
    try:
        raw = json.loads(block.text)
    except json.JSONDecodeError as e:
        return Result(contract_id, usage=usage, error=f"json:{e}")
    try:
        parsed = ContractExtraction.model_validate({**raw, "contract_id": contract_id})
    except ValidationError as e:
        return Result(contract_id, raw=raw, usage=usage, error=f"validation:{e.error_count()} errors:{e}")
    return Result(contract_id, raw=raw, parsed=json.loads(parsed.model_dump_json()), usage=usage)
