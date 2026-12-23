"""Test suspended users are rejected on API calls even with force_authenticate."""
from rest_framework.test import APIClient


def test_suspended_user_api_rejected(make_user):
    user = make_user("susp_api@test.local", "susp_api", is_suspended=True)
    client = APIClient()
    client.force_authenticate(user=user)
    assert client.get("/api/v1/projects/").status_code == 403
