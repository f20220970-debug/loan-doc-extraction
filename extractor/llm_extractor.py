"""LLM extraction with per-field quotes, schema validation and grounding."""
import json
import os
import re
from dataclasses import dataclass, field

from pydantic import ValidationError

from .grounding import check
from .schemas import SCHEMAS

PROMPT = """Extract these fields from the {doc_type} below: {fields}.

Return JSON only, shaped as {{"field_name": {{"value": ..., "quote": "..."}}}}.
- "quote" must be copied character for character from the document and contain the value.
- Amounts are whole rupees as integers. Dates are YYYY-MM-DD. pay_month is YYYY-MM.
- If a field is not in the document, set value and quote to null. Do not guess.

Document:
<<<
{text}
>>>"""


@dataclass
class Extraction:
    doc_type: str
    fields: dict
    rejected: dict = field(default_factory=dict)   # field -> reason


def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in model output")
    return json.loads(m.group(0))


class LLMExtractor:
    def __init__(self, model: str | None = None, client=None):
        if client is None:
            from openai import OpenAI
            client = OpenAI(base_url=os.getenv("OPENAI_BASE_URL"), api_key=os.getenv("OPENAI_API_KEY", "ollama"))
        self.client = client
        self.model = model or os.getenv("EXTRACT_MODEL", "gpt-4o-mini")

    def _call(self, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model, temperature=0, messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content

    def extract(self, doc_type: str, text: str) -> Extraction:
        schema = SCHEMAS[doc_type]
        names = list(schema.model_fields)
        raw = parse_json(self._call(PROMPT.format(doc_type=doc_type.replace("_", " "), fields=", ".join(names), text=text)))
        return ground_and_validate(doc_type, raw, text)


def ground_and_validate(doc_type: str, raw: dict, text: str) -> Extraction:
    """Drop ungrounded fields, then validate what is left against the schema."""
    schema = SCHEMAS[doc_type]
    kept, rejected = {}, {}
    for name in schema.model_fields:
        item = raw.get(name) or {}
        value, quote = item.get("value"), item.get("quote") or ""
        if value is None:
            continue
        # Coerce through the schema first so grounding compares typed values.
        try:
            typed = schema.model_validate({name: value}).model_dump()[name]
        except ValidationError as e:
            rejected[name] = f"schema: {e.errors()[0]['msg']}"
            continue
        ok, reason = check(typed, quote, text)
        if ok:
            kept[name] = typed
        else:
            rejected[name] = reason
    return Extraction(doc_type, kept, rejected)
