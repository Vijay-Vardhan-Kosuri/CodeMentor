"""Test security scanner detects hardcoded AWS keys and API secrets."""


def test_security_scan_hardcoded_secrets(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/security/scan/",
        {
            "code": 'AWS_KEY = "AKIA1234567890ABCDEF"\nAPI_KEY = "super_secret_token_value"\n',
            "language": "python",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["confirmed_count"] >= 1
    assert resp.data["potential_count"] >= 1
