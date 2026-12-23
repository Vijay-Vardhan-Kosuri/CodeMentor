"""Test disconnecting GitHub removes stored credentials."""
from apps.github_integration.models import GitHubConnection


def test_github_disconnect(auth_client):
    client, user = auth_client("developer")
    conn = GitHubConnection(user=user, github_username="devuser", is_valid=True)
    conn.set_token("ghp_valid")
    conn.save()

    resp = client.delete("/api/v1/github/connect/")
    assert resp.status_code == 200
    assert not GitHubConnection.objects.filter(user=user).exists()
