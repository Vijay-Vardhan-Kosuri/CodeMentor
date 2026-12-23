"""Test optimization endpoint rejects empty code."""


def test_optimization_empty_code_400(auth_client):
    client, _ = auth_client("developer")
    resp = client.post("/api/v1/optimization/optimize/", {"code": "   "}, format="json")
    assert resp.status_code == 400
