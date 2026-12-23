"""Test Zip-Slip path traversal entries in ZIP archives are safely skipped."""
import io
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile


def test_zip_slip_traversal_blocked(auth_client):
    client, _ = auth_client("developer")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../../etc/passwd.py", "evil = True")
        zf.writestr("safe/app.py", "good = True")
    buf.seek(0)
    archive = SimpleUploadedFile("slip.zip", buf.read(), content_type="application/zip")
    resp = client.post("/api/v1/uploads/zip/", {"archive": archive}, format="multipart")
    assert resp.status_code == 201
    assert resp.data["extracted_count"] == 1
    assert resp.data["files"][0]["relative_path"] == "safe/app.py"
