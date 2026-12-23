"""Test invalid framework is rejected with 400."""


def test_generate_invalid_framework_400(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/test-generation/generate/",
        {"code": "def f(): pass", "framework": "unknown_fw"},
        format="json",
    )
    assert resp.status_code == 400
