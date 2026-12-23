"""Project, folder, and source code file models supporting 16 languages."""
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

SUPPORTED_LANGUAGES = {
    ".py": "python",
    ".java": "java",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".php": "php",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".swift": "swift",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".sql": "sql",
}


class Project(models.Model):
    VISIBILITY_CHOICES = (
        ("private", "Private"),
        ("team", "Team"),
        ("organization", "Organization"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_projects"
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
    )
    primary_language = models.CharField(max_length=40, default="python")
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default="private")
    is_archived = models.BooleanField(default=False, db_index=True)
    source_type = models.CharField(max_length=20, default="upload")  # upload | manual | github
    github_repo_full_name = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_projects"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["owner", "is_archived"]),
        ]

    def __str__(self) -> str:
        return self.name


class ProjectFolder(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="folders")
    name = models.CharField(max_length=120)
    path = models.CharField(max_length=500)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="subfolders"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_project_folders"
        unique_together = ("project", "path")
        ordering = ["path"]


class ProjectFile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="files")
    folder = models.ForeignKey(
        ProjectFolder, on_delete=models.SET_NULL, null=True, blank=True, related_name="files"
    )
    file_name = models.CharField(max_length=255)
    relative_path = models.CharField(max_length=600)
    language = models.CharField(max_length=40, default="plaintext", db_index=True)
    encoding = models.CharField(max_length=40, default="utf-8")
    content = models.TextField()
    size_bytes = models.PositiveIntegerField(default=0)
    line_count = models.PositiveIntegerField(default=0)
    sha256_hash = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_project_files"
        unique_together = ("project", "relative_path")
        ordering = ["relative_path"]
