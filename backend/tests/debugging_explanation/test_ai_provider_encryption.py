"""Test AI provider encryption at rest hides raw API key from serializer."""
from apps.ai_providers.models import AIProviderConfig


def test_ai_provider_key_encrypted(auth_client):
    client, _ = auth_client("super_admin")
    resp = client.post(
        "/api/v1/ai-providers/",
        {
            "name": "Secure OpenAI",
            "provider_type": "openai",
            "default_model": "gpt-4o-mini",
            "api_key": "sk-super-secret-value",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert "api_key" not in resp.data
    assert resp.data["has_api_key"] is True
    cfg = AIProviderConfig.objects.get(id=resp.data["id"])
    assert cfg.api_key_encrypted != "sk-super-secret-value"
    assert cfg.get_api_key() == "sk-super-secret-value"
