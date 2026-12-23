"""Safe file and ZIP archive upload validation, encoding detection, and extraction."""
import hashlib
import io
import os
import zipfile
from pathlib import PurePosixPath

import chardet
from django.conf import settings
from django.urls import path
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission
from apps.projects.models import SUPPORTED_LANGUAGES, Project, ProjectFile, ProjectFolder
from apps.projects.urls import get_accessible_projects_queryset
from apps.usage_management.models import MonthlyUsage


def _detect_encoding_and_decode(raw_bytes: bytes) -> tuple[str, str]:
    detected = chardet.detect(raw_bytes)
    encoding = detected.get("encoding") or "utf-8"
    try:
        return encoding, raw_bytes.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        return "utf-8", raw_bytes.decode("utf-8", errors="replace")


def _validate_relative_path(raw_path: str) -> str | None:
    """Reject Zip Slip path traversal, absolute paths, and hidden/binary noise."""
    normalized = raw_path.replace("\\", "/").strip("/")
    if not normalized or normalized.startswith("/") or ".." in PurePosixPath(normalized).parts:
        return None
    parts = PurePosixPath(normalized).parts
    if any(p in ("__pycache__", "node_modules", ".git", ".venv", "venv") for p in parts):
        return None
    return normalized


def _get_extension(filename: str) -> str:
    _, ext = os.path.splitext(filename.lower())
    return ext


class UploadFilesView(APIView):
    """Upload one or multiple source code files into an existing or new project."""

    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [HasRBACPermission]
    required_permission = "projects.create"

    def post(self, request):
        project_id = request.data.get("project_id")
        project_name = request.data.get("project_name", "Uploaded Project")
        uploaded_files = request.FILES.getlist("files")
        if not uploaded_files:
            single = request.FILES.get("file")
            if single:
                uploaded_files = [single]
        if not uploaded_files:
            return Response({"detail": "No files were provided."}, status=status.HTTP_400_BAD_REQUEST)

        if project_id:
            project = get_accessible_projects_queryset(request.user).filter(id=project_id).first()
            if not project:
                return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
        else:
            project = Project.objects.create(
                name=project_name,
                owner=request.user,
                source_type="upload",
            )

        max_size = getattr(settings, "MAX_UPLOAD_FILE_SIZE_BYTES", 10 * 1024 * 1024)
        created_files = []
        rejected_files = []

        for f in uploaded_files:
            ext = _get_extension(f.name)
            if ext not in SUPPORTED_LANGUAGES:
                rejected_files.append({"name": f.name, "reason": f"Unsupported file extension '{ext}'."})
                continue
            if f.size > max_size:
                rejected_files.append({"name": f.name, "reason": "File exceeds maximum allowed size."})
                continue
            raw_bytes = f.read()
            encoding, content = _detect_encoding_and_decode(raw_bytes)
            language = SUPPORTED_LANGUAGES[ext]
            file_obj, _ = ProjectFile.objects.update_or_create(
                project=project,
                relative_path=f.name,
                defaults={
                    "file_name": os.path.basename(f.name),
                    "language": language,
                    "encoding": encoding,
                    "content": content,
                    "size_bytes": len(raw_bytes),
                    "line_count": len(content.splitlines()) or 1,
                    "sha256_hash": hashlib.sha256(raw_bytes).hexdigest(),
                },
            )
            created_files.append(
                {
                    "id": str(file_obj.id),
                    "file_name": file_obj.file_name,
                    "relative_path": file_obj.relative_path,
                    "language": file_obj.language,
                    "line_count": file_obj.line_count,
                }
            )

        if not created_files and rejected_files:
            return Response(
                {"detail": "All uploaded files were rejected.", "rejected": rejected_files},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if created_files:
            project.primary_language = created_files[0]["language"]
            project.save(update_fields=["primary_language", "updated_at"])
            usage = MonthlyUsage.get_current(request.user)
            usage.files_uploaded_count += len(created_files)
            usage.save(update_fields=["files_uploaded_count", "updated_at"])

        log_audit_event(
            actor=request.user,
            action="code_upload.files",
            resource_type="project",
            resource_id=str(project.id),
            metadata={"uploaded_count": len(created_files), "rejected_count": len(rejected_files)},
        )
        return Response(
            {
                "project_id": str(project.id),
                "project_name": project.name,
                "uploaded": created_files,
                "rejected": rejected_files,
            },
            status=status.HTTP_201_CREATED,
        )


class UploadZipArchiveView(APIView):
    """Safely validate and extract a ZIP project archive with Zip-Slip and zip-bomb guards."""

    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [HasRBACPermission]
    required_permission = "projects.create"

    def post(self, request):
        archive = request.FILES.get("archive") or request.FILES.get("file")
        if not archive:
            return Response({"detail": "ZIP archive file is required."}, status=status.HTTP_400_BAD_REQUEST)
        if not archive.name.lower().endswith(".zip"):
            return Response({"detail": "Only .zip archives are supported."}, status=status.HTTP_400_BAD_REQUEST)

        max_archive = getattr(settings, "MAX_UPLOAD_ARCHIVE_SIZE_BYTES", 50 * 1024 * 1024)
        max_extracted = getattr(settings, "MAX_ARCHIVE_EXTRACTED_BYTES", 100 * 1024 * 1024)
        max_files = getattr(settings, "MAX_ARCHIVE_FILES", 1000)

        if archive.size > max_archive:
            return Response({"detail": "Archive exceeds maximum allowed size."}, status=status.HTTP_400_BAD_REQUEST)

        raw_zip = archive.read()
        if not zipfile.is_zipfile(io.BytesIO(raw_zip)):
            return Response({"detail": "Invalid or corrupted ZIP file."}, status=status.HTTP_400_BAD_REQUEST)

        project_name = request.data.get("project_name") or os.path.splitext(archive.name)[0]
        project = Project.objects.create(
            name=project_name,
            description=request.data.get("description", ""),
            owner=request.user,
            source_type="upload",
        )

        extracted_bytes = 0
        extracted_files = []
        skipped_files = []
        lang_counts: dict[str, int] = {}

        with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zf:
            infos = zf.infolist()
            if len(infos) > max_files:
                project.delete()
                return Response(
                    {"detail": f"Archive exceeds maximum file limit ({max_files})."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            for info in infos:
                if info.is_dir():
                    continue
                safe_path = _validate_relative_path(info.filename)
                if not safe_path:
                    skipped_files.append(info.filename)
                    continue
                ext = _get_extension(safe_path)
                if ext not in SUPPORTED_LANGUAGES:
                    skipped_files.append(safe_path)
                    continue
                extracted_bytes += info.file_size
                if extracted_bytes > max_extracted:
                    project.delete()
                    return Response(
                        {"detail": "Extracted archive size exceeds safety limit."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                file_bytes = zf.read(info.filename)
                encoding, content = _detect_encoding_and_decode(file_bytes)
                language = SUPPORTED_LANGUAGES[ext]
                lang_counts[language] = lang_counts.get(language, 0) + 1

                folder_path = str(PurePosixPath(safe_path).parent)
                folder_obj = None
                if folder_path and folder_path != ".":
                    folder_obj, _ = ProjectFolder.objects.get_or_create(
                        project=project,
                        path=folder_path,
                        defaults={"name": PurePosixPath(folder_path).name},
                    )

                pf = ProjectFile.objects.create(
                    project=project,
                    folder=folder_obj,
                    file_name=PurePosixPath(safe_path).name,
                    relative_path=safe_path,
                    language=language,
                    encoding=encoding,
                    content=content,
                    size_bytes=len(file_bytes),
                    line_count=len(content.splitlines()) or 1,
                    sha256_hash=hashlib.sha256(file_bytes).hexdigest(),
                )
                extracted_files.append(
                    {"id": str(pf.id), "relative_path": pf.relative_path, "language": pf.language}
                )

        if lang_counts:
            project.primary_language = max(lang_counts.items(), key=lambda kv: kv[1])[0]
            project.save(update_fields=["primary_language"])

        log_audit_event(
            actor=request.user,
            action="code_upload.zip_extracted",
            resource_type="project",
            resource_id=str(project.id),
            metadata={"extracted_count": len(extracted_files), "skipped_count": len(skipped_files)},
        )
        return Response(
            {
                "project_id": str(project.id),
                "project_name": project.name,
                "primary_language": project.primary_language,
                "extracted_count": len(extracted_files),
                "skipped_count": len(skipped_files),
                "files": extracted_files,
            },
            status=status.HTTP_201_CREATED,
        )


urlpatterns = [
    path("files/", UploadFilesView.as_view(), name="upload-files"),
    path("zip/", UploadZipArchiveView.as_view(), name="upload-zip"),
]
