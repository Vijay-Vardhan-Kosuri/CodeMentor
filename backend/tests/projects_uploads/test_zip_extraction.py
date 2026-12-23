"""Test valid ZIP project archive extraction."""
import io
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile


def test_zip_archive_extraction(auth_client):
    client, _ = auth_client("developer")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("backend/main.py", "def run():\n    return True\n")
        zf.writestr("frontend/index.ts", "export const ok = true;\n")
    buf.seek(0)
    archive = SimpleUploadedFile("sample_project.zip", buf.read(), content_type="application/zip")
    resp = client.post("/api/v1/uploads/zip/", {"archive": archive}, format="multipart")
    assert resp.status_code == 201
    assert resp.data["extracted_count"] == 2
