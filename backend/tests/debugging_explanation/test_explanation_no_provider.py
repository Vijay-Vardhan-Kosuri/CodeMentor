"""Test explanation uses local AST engine by default and returns 503 when require_ai=True."""


def test_explanation_local_fallback_and_require_ai_503(auth_client):
    client, _ = auth_client("developer")
    ok = client.post(
        "/api/v1/explanations/explain/",
        {"code": "def add(a, b):\n    return a + b", "language": "python", "level": "beginner"},
        format="json",
    )
    assert ok.status_code == 201
    assert ok.data["ai_provider_used"] == "local-ast-engine:deterministic-v1"

    strict = client.post(
        "/api/v1/explanations/explain/",
        {"code": "x = 1", "language": "python", "level": "beginner", "require_ai": True},
        format="json",
    )
    assert strict.status_code == 503
