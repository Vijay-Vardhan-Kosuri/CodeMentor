"""Test Admin can create a regular user."""


def test_admin_create_user(auth_client):
    client, _ = auth_client("admin")
    resp = client.post(
        "/api/v1/users/",
        {
            "email": "created_dev@example.com",
            "username": "created_dev",
            "password": "Password!123",
            "role_slug": "developer",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["email"] == "created_dev@example.com"
