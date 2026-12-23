"""Test uploading valid single and multiple source files."""
from django.core.files.uploadedfile import SimpleUploadedFile


def test_upload_valid_source_files(auth_client):
    client, _ = auth_client("developer")
    f1 = SimpleUploadedFile("hello.py", b"def hello():\n    return 'world'\n", content_type="text/plain")
    f2 = SimpleUploadedFile("app.go", b"package main\nfunc main() {}\n", content_type="text/plain")
    resp = client.post(
        "/api/v1/uploads/files/",
        {"project_name": "MultiUpload", "files": [f1, f2]},
        format="multipart",
    )
    assert resp.status_code == 201
    assert len(resp.data["uploaded"]) == 2
