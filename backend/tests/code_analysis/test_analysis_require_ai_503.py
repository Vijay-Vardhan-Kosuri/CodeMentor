"""Test analysis API returns 503 when require_ai=True and no provider is configured."""


def test_analysis_require_ai_503(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/analysis/run/",
        {"code": "x = 1", "language": "python", "use_ai": True, "require_ai": True},
        format="json",
    )
    assert resp.status_code == 503
    assert resp.data["code"] == "ai_provider_not_configured"
