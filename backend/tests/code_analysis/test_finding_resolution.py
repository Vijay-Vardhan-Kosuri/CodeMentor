"""Test resolving and ignoring individual analysis findings."""


def test_finding_resolution_status(auth_client):
    client, _ = auth_client("developer")
    run = client.post(
        "/api/v1/analysis/run/",
        {"code": "def bad(x=[]):\n    return x\n", "language": "python", "use_ai": False},
        format="json",
    )
    finding_id = run.data["findings"][0]["id"]
    res = client.post(
        f"/api/v1/analysis/findings/{finding_id}/resolve/",
        {"resolution_status": "resolved"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["resolution_status"] == "resolved"
