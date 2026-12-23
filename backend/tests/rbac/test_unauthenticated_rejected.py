"""Test unauthenticated requests are rejected with 401 across protected endpoints."""


def test_unauthenticated_rejected(api_client):
    for endpoint in [
        "/api/v1/projects/",
        "/api/v1/analysis/",
        "/api/v1/users/",
        "/api/v1/roles/",
        "/api/v1/audit-logs/",
        "/api/v1/analytics/dashboard/",
    ]:
        assert api_client.get(endpoint).status_code == 401
