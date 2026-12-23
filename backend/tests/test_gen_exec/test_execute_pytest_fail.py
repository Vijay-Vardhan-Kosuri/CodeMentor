"""Test isolated pytest execution reports failing assertion counts."""


def test_isolated_pytest_failing(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/test-execution/run/",
        {
            "source_code": "",
            "test_code": "def test_fail():\n    assert 1 == 2\n",
            "framework": "pytest",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["status"] == "failed"
    assert resp.data["failed_count"] == 1
