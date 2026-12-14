"""Pipeline A: contract text -> LLM (forced tool call) -> validated ContractExtraction.

The CUAD release has plain text only, so "OCR output" here is that text.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from .schema import ContractExtraction

PROMPT_DIR = Path(__file__).resolve().parents[2] / "prompts"
DEFAULT_MODEL = os.environ.get("DOCINTEL_MODEL", "claude-sonnet-5-5")
TOOL_NAME = "record_extraction"


def tool_definition() -> dict:
    schema = ContractExtraction.model_json_schema()
    # contract_id is filled by us, not the model.
    schema["properties"].pop("contract_id", None)
    return {
        "name": TOOL_NAME,
        "description": "Record the fields extracted from the contract.",
        "input_schema": schema,
    }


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
            prompt_name: str = "a_v1", max_chars: int = 600_000) -> Result:
    system = (PROMPT_DIR / f"{prompt_name}.txt").read_text()
    if len(text) > max_chars:
        return Result(contract_id, error=f"too_long:{len(text)}")
    try:
        resp = client.messages.create(
            model=model,
            max_tokens=4096,
            system=system,
            tools=[tool_definition()],
            tool_choice={"type": "tool", "name": TOOL_NAME},
            messages=build_messages(text),
        )
    except Exception as e:  # network, rate limit, context length
        return Result(contract_id, error=f"api:{type(e).__name__}:{e}")
    usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
    block = next((b for b in resp.content if getattr(b, "type", "") == "tool_use"), None)
    if block is None:
        return Result(contract_id, usage=usage, error="no_tool_call")
    raw = dict(block.input)
    try:
        parsed = ContractExtraction.model_validate({**raw, "contract_id": contract_id})
    except ValidationError as e:
        return Result(contract_id, raw=raw, usage=usage, error=f"validation:{e.error_count()} errors:{e}")
    return Result(contract_id, raw=raw, parsed=json.loads(parsed.model_dump_json()), usage=usage)
