"""Test Code Reviewer can view reviews and comment, but cannot create projects or manage users."""


def test_code_reviewer_permissions(auth_client):
    client, _ = auth_client("code_reviewer")
    assert client.get("/api/v1/reviews/").status_code == 200
    assert client.post("/api/v1/projects/", {"name": "Blocked"}, format="json").status_code == 403
    assert client.get("/api/v1/users/").status_code == 403
