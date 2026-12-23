"""Test submitting code for review."""


def test_submit_code_review(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/reviews/",
        {"title": "Add caching layer", "language": "python", "source_code": "cache = {}"},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["status"] == "pending"
