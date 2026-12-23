"""Test analysis API gracefully falls back to static findings when no AI provider is configured."""


def test_analysis_graceful_fallback_without_ai(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/analysis/run/",
        {"code": "def bad(x=[]):\n    return x\n", "language": "python", "use_ai": True},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["ai_warning"] != ""
    assert any("Mutable default" in f["title"] for f in resp.data["findings"])
