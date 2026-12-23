"""Test downloading generated unit test file."""
from apps.test_generation.models import GeneratedTestSuite


def test_download_generated_test_file(auth_client):
    client, user = auth_client("developer")
    suite = GeneratedTestSuite.objects.create(
        user=user,
        framework="pytest",
        source_code="def f(): return 1",
        test_file_name="test_f.py",
        test_code="def test_f(): assert True\n",
    )
    resp = client.get(f"/api/v1/test-generation/{suite.id}/download/")
    assert resp.status_code == 200
    assert b"def test_f()" in resp.content
