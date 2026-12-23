"""GitHub OAuth connection and repository tracking models."""
import uuid

from django.conf import settings
from django.db import models

from codementor.encryption import decrypt_secret, encrypt_secret


class GitHubConnection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="github_connection"
    )
    github_user_id = models.CharField(max_length=64, blank=True, default="")
    github_username = models.CharField(max_length=120)
    access_token_encrypted = models.TextField()
    scopes = models.CharField(max_length=255, blank=True, default="repo,read:user")
    is_valid = models.BooleanField(default=True)
    connected_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_github_connections"

    def set_token(self, raw_token: str) -> None:
        self.access_token_encrypted = encrypt_secret(raw_token)

    def get_token(self) -> str:
        return decrypt_secret(self.access_token_encrypted)


class GitHubRepository(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="github_repos"
    )
    full_name = models.CharField(max_length=200)
    default_branch = models.CharField(max_length=100, default="main")
    language = models.CharField(max_length=60, blank=True, default="")
    is_private = models.BooleanField(default=False)
    description = models.TextField(blank=True, default="")
    html_url = models.URLField(blank=True, default="")
    linked_project = models.ForeignKey(
        "projects.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="github_links",
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_github_repositories"
        unique_together = ("user", "full_name")
        ordering = ["-created_at"]
