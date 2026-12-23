"""Organization CRUD and member management endpoints."""
from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.organizations.models import Organization, OrganizationMember
from apps.permissions.drf_permissions import HasRBACPermission


class OrganizationSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "owner",
            "owner_email",
            "member_count",
            "created_at",
        ]
        read_only_fields = ["id", "owner", "created_at"]

    def get_member_count(self, obj) -> int:
        return obj.memberships.count()


class OrganizationViewSet(viewsets.ModelViewSet):
    queryset = Organization.objects.select_related("owner").all()
    serializer_class = OrganizationSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "organizations.view",
        "POST": "organizations.manage",
        "PUT": "organizations.manage",
        "PATCH": "organizations.manage",
        "DELETE": "organizations.manage",
    }
    search_fields = ["name", "slug"]

    def perform_create(self, serializer):
        org = serializer.save(owner=self.request.user)
        OrganizationMember.objects.get_or_create(
            organization=org, user=self.request.user, defaults={"title": "Owner"}
        )

    @action(detail=True, methods=["post"], url_path="add-member")
    def add_member(self, request, pk=None):
        org = self.get_object()
        user_id = request.data.get("user_id")
        title = request.data.get("title", "Member")
        member, _ = OrganizationMember.objects.get_or_create(
            organization=org, user_id=user_id, defaults={"title": title}
        )
        return Response({"id": str(member.id), "organization": str(org.id), "user": str(user_id)})


router = DefaultRouter()
router.register("", OrganizationViewSet, basename="organization")
urlpatterns = [path("", include(router.urls))]
