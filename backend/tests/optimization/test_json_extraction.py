"""Test JSON extraction handles markdown code fences."""
from apps.ai_engine.llm_client import extract_json_payload


def test_extract_json_with_fences():
    raw = "Here is the output:\n```json\n{\"summary\": \"ok\", \"score\": 95}\n```"
    parsed = extract_json_payload(raw)
    assert parsed["summary"] == "ok"
    assert parsed["score"] == 95
