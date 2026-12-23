"""Test sandbox timeout enforcement stops infinite loops."""


def test_sandbox_timeout(auth_client, settings):
    settings.TEST_EXECUTION_TIMEOUT_SECONDS = 2
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/test-execution/run/",
        {
            "source_code": "",
            "test_code": "import time\ndef test_hang():\n    time.sleep(10)\n",
            "framework": "pytest",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["status"] == "timeout"
