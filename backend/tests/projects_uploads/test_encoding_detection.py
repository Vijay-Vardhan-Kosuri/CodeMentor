"""Test non-UTF-8 encoding detection during file upload."""
from django.core.files.uploadedfile import SimpleUploadedFile


def test_encoding_detection_latin1(auth_client):
    client, _ = auth_client("developer")
    latin_bytes = "# café\nx = 'résumé'\n".encode("latin-1")
    f = SimpleUploadedFile("latin.py", latin_bytes, content_type="text/plain")
    resp = client.post(
        "/api/v1/uploads/files/",
        {"project_name": "EncodingTest", "files": [f]},
        format="multipart",
    )
    assert resp.status_code == 201
    assert len(resp.data["uploaded"]) == 1
