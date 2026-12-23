"""Test non-Python frameworks return clear download-to-run message."""


def test_non_python_execution_rejected_400(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/test-execution/run/",
        {"source_code": "", "test_code": "test('a', () => {})", "framework": "jest"},
        format="json",
    )
    assert resp.status_code == 400
