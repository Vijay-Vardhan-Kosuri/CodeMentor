"""Test security scanner detects SQL injection patterns."""


def test_security_scan_sql_injection(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/security/scan/",
        {"code": 'q = f"SELECT * FROM users WHERE id = {uid}"\n', "language": "python"},
        format="json",
    )
    assert resp.status_code == 201
    assert any("SQL Injection" in f["title"] for f in resp.data["findings"])
