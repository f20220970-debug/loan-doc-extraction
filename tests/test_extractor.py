import json
from types import SimpleNamespace

from extractor.llm_extractor import LLMExtractor, ground_and_validate

TEXT = """KYC APPLICATION FORM
Name of Applicant: Kabir Khan
PAN: ABCPK1234Z
Date of Birth: 02/11/1988
Permanent Address: 12, MG Road, Bengaluru 560001"""


class FakeClient:
    """Mimics openai.OpenAI().chat.completions.create with a fixed reply."""

    def __init__(self, payload):
        content = json.dumps(payload)
        self.chat = SimpleNamespace(completions=SimpleNamespace(
            create=lambda **kw: SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])))


def test_hallucinated_field_is_dropped():
    raw = {
        "full_name": {"value": "Kabir Khan", "quote": "Name of Applicant: Kabir Khan"},
        "father_name": {"value": "Imran Khan", "quote": "Father's Name: Imran Khan"},
    }
    out = ground_and_validate("kyc", raw, TEXT)
    assert out.fields == {"full_name": "Kabir Khan"}
    assert out.rejected["father_name"] == "quote not found in document"


def test_schema_rejects_bad_pan_before_grounding():
    raw = {"pan": {"value": "ABC1234", "quote": "PAN: ABCPK1234Z"}}
    out = ground_and_validate("kyc", raw, TEXT)
    assert "pan" not in out.fields and out.rejected["pan"].startswith("schema")


def test_date_is_typed_and_grounded():
    raw = {"date_of_birth": {"value": "1988-11-02", "quote": "Date of Birth: 02/11/1988"}}
    out = ground_and_validate("kyc", raw, TEXT)
    assert str(out.fields["date_of_birth"]) == "1988-11-02"


def test_extractor_end_to_end_with_fake_client():
    payload = {"pan": {"value": "ABCPK1234Z", "quote": "PAN: ABCPK1234Z"}, "address": {"value": None, "quote": None}}
    out = LLMExtractor(model="fake", client=FakeClient(payload)).extract("kyc", TEXT)
    assert out.fields == {"pan": "ABCPK1234Z"}
