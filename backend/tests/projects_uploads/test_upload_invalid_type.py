"""Test invalid file extensions (e.g. .exe, .sh) are rejected."""
from django.core.files.uploadedfile import SimpleUploadedFile


def test_upload_invalid_extension_rejected(auth_client):
    client, _ = auth_client("developer")
    bad = SimpleUploadedFile("malware.exe", b"MZ...", content_type="application/octet-stream")
    resp = client.post(
        "/api/v1/uploads/files/",
        {"project_name": "BadUpload", "files": [bad]},
        format="multipart",
    )
    assert resp.status_code == 400
