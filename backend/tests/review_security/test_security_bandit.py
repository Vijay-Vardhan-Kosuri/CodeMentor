"""Test security scanner integrates Bandit for Python subprocess/shell=True issues."""


def test_security_scan_bandit_shell_true(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/security/scan/",
        {"code": "import subprocess\nsubprocess.Popen('ls', shell=True)\n", "language": "python"},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["findings_count"] >= 1
