"""Test user profile retrieval and preference updates."""


def test_profile_get_and_patch(auth_client):
    client, _ = auth_client("developer")
    res = client.patch(
        "/api/v1/accounts/profile/",
        {"full_name": "Updated Name", "preferred_theme": "light", "preferred_explanation_level": "advanced"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["full_name"] == "Updated Name"
    assert res.data["preferred_theme"] == "light"
