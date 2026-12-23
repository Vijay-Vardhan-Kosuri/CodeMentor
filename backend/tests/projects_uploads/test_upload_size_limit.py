"""Test oversized file upload is rejected."""
from django.core.files.uploadedfile import SimpleUploadedFile


def test_upload_oversized_file_rejected(auth_client, settings):
    settings.MAX_UPLOAD_FILE_SIZE_BYTES = 100
    client, _ = auth_client("developer")
    big = SimpleUploadedFile("big.py", b"x = 1\n" * 50, content_type="text/plain")
    resp = client.post(
        "/api/v1/uploads/files/",
        {"project_name": "BigUpload", "files": [big]},
        format="multipart",
    )
    assert resp.status_code == 400
