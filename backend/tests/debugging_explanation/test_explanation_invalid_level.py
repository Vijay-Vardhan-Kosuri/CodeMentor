"""Test explanation rejects invalid audience level."""


def test_explanation_invalid_level_400(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/explanations/explain/",
        {"code": "x = 1", "language": "python", "level": "expert_guru"},
        format="json",
    )
    assert resp.status_code == 400
