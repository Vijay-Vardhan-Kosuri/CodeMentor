"""Test isolated pytest execution with passing tests."""


def test_isolated_pytest_passing(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/test-execution/run/",
        {
            "source_code": "def mul(a, b):\n    return a * b\n",
            "test_code": "def test_mul_ok():\n    assert 2 * 3 == 6\n",
            "framework": "pytest",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["status"] == "passed"
    assert resp.data["passed_count"] == 1
    assert resp.data["failed_count"] == 0
