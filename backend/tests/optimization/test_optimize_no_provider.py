"""Test optimization uses local AST engine by default and returns 503 when require_ai=True."""


def test_optimization_local_fallback_and_require_ai_503(auth_client):
    client, _ = auth_client("developer")
    ok = client.post(
        "/api/v1/optimization/optimize/",
        {"code": "for i in a:\n    for j in a:\n        pass", "language": "python"},
        format="json",
    )
    assert ok.status_code == 201
    assert ok.data["ai_provider_used"] == "local-ast-engine:deterministic-v1"
    assert ok.data["time_complexity_before"] == "O(n^2)"

    strict = client.post(
        "/api/v1/optimization/optimize/",
        {"code": "x = 1", "require_ai": True},
        format="json",
    )
    assert strict.status_code == 503
