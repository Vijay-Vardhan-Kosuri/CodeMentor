"""Development team and invitation models."""
import uuid

from django.conf import settings
from django.db import models


class Team(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teams",
    )
    lead = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="led_teams",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="TeamMembership",
        related_name="teams",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cm_teams"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class TeamMembership(models.Model):
    MEMBER_ROLES = (
        ("lead", "Team Lead"),
        ("reviewer", "Code Reviewer"),
        ("developer", "Developer"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_memberships"
    )
    team_role = models.CharField(max_length=24, choices=MEMBER_ROLES, default="developer")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cm_team_memberships"
        unique_together = ("team", "user")
