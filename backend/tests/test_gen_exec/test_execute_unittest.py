"""Test isolated unittest execution."""


def test_isolated_unittest_execution(auth_client):
    client, _ = auth_client("developer")
    resp = client.post(
        "/api/v1/test-execution/run/",
        {
            "source_code": "",
            "test_code": (
                "import unittest\n\n"
                "class SampleTest(unittest.TestCase):\n"
                "    def test_ok(self):\n"
                "        self.assertEqual(2 + 2, 4)\n"
            ),
            "framework": "unittest",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["status"] == "passed"
    assert resp.data["passed_count"] == 1
