"""Team management, member invitation, and team roster endpoints."""
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.notifications.services import create_notification
from apps.permissions.drf_permissions import HasRBACPermission
from apps.teams.models import Team, TeamMembership

User = get_user_model()


class TeamMemberDetailSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = TeamMembership
        fields = ["id", "user_id", "email", "username", "full_name", "team_role", "joined_at"]


class TeamSerializer(serializers.ModelSerializer):
    lead_email = serializers.EmailField(source="lead.email", read_only=True)
    members_detail = TeamMemberDetailSerializer(source="memberships", many=True, read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = [
            "id",
            "name",
            "description",
            "organization",
            "lead",
            "lead_email",
            "member_count",
            "members_detail",
            "created_at",
        ]
        read_only_fields = ["id", "lead", "created_at"]

    def get_member_count(self, obj) -> int:
        return obj.memberships.count()


class TeamViewSet(viewsets.ModelViewSet):
    serializer_class = TeamSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "teams.view",
        "POST": "teams.manage",
        "PUT": "teams.manage",
        "PATCH": "teams.manage",
        "DELETE": "teams.manage",
    }
    search_fields = ["name", "description"]

    def get_queryset(self):
        user = self.request.user
        qs = Team.objects.select_related("lead").prefetch_related("memberships__user")
        if user.hierarchy_level >= 80:
            return qs
        return qs.filter(Q(lead=user) | Q(members=user)).distinct()

    def perform_create(self, serializer):
        team = serializer.save(lead=self.request.user)
        TeamMembership.objects.get_or_create(
            team=team, user=self.request.user, defaults={"team_role": "lead"}
        )
        log_audit_event(
            actor=self.request.user,
            action="team.created",
            resource_type="team",
            resource_id=str(team.id),
            metadata={"name": team.name},
        )

    @action(detail=True, methods=["post"], url_path="invite-member")
    def invite_member(self, request, pk=None):
        team = self.get_object()
        email = request.data.get("email", "").strip().lower()
        team_role = request.data.get("team_role", "developer")
        target = User.objects.filter(email=email).first()
        if not target:
            return Response({"detail": "User with that email not found."}, status=status.HTTP_404_NOT_FOUND)
        membership, created = TeamMembership.objects.get_or_create(
            team=team, user=target, defaults={"team_role": team_role}
        )
        if not created:
            membership.team_role = team_role
            membership.save(update_fields=["team_role"])
        create_notification(
            user=target,
            title=f"Invited to team {team.name}",
            message=f"{request.user.username} added you to {team.name} as {team_role}.",
            category="team_invite",
            link="/teams",
        )
        log_audit_event(
            actor=request.user,
            action="team.member_invited",
            resource_type="team",
            resource_id=str(team.id),
            metadata={"invited_user": target.email, "team_role": team_role},
        )
        return Response(TeamMemberDetailSerializer(membership).data)

    @action(detail=True, methods=["post"], url_path="remove-member")
    def remove_member(self, request, pk=None):
        team = self.get_object()
        user_id = request.data.get("user_id")
        if str(team.lead_id) == str(user_id):
            return Response(
                {"detail": "Cannot remove the team lead."}, status=status.HTTP_400_BAD_REQUEST
            )
        TeamMembership.objects.filter(team=team, user_id=user_id).delete()
        return Response({"detail": "Member removed."})


router = DefaultRouter()
router.register("", TeamViewSet, basename="team")
urlpatterns = [path("", include(router.urls))]
