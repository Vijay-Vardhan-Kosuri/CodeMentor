"""Project CRUD, file browsing, code editing, archive, and ZIP download endpoints."""
import hashlib
import io
import zipfile

from django.db.models import Q
from django.http import HttpResponse
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission
from apps.permissions.models import ResourcePermission
from apps.projects.models import SUPPORTED_LANGUAGES, Project, ProjectFile, ProjectFolder


class ProjectFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectFile
        fields = [
            "id",
            "project",
            "folder",
            "file_name",
            "relative_path",
            "language",
            "encoding",
            "content",
            "size_bytes",
            "line_count",
            "sha256_hash",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "size_bytes", "line_count", "sha256_hash", "created_at", "updated_at"]

    def create(self, validated_data):
        content = validated_data.get("content", "")
        rel_path = validated_data.get("relative_path", validated_data.get("file_name", "untitled.py"))
        ext = "." + rel_path.rsplit(".", 1)[-1].lower() if "." in rel_path else ""
        if not validated_data.get("language") or validated_data.get("language") == "plaintext":
            validated_data["language"] = SUPPORTED_LANGUAGES.get(ext, "plaintext")
        validated_data["size_bytes"] = len(content.encode("utf-8"))
        validated_data["line_count"] = len(content.splitlines()) or 1
        validated_data["sha256_hash"] = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if "content" in validated_data:
            content = validated_data["content"]
            validated_data["size_bytes"] = len(content.encode("utf-8"))
            validated_data["line_count"] = len(content.splitlines()) or 1
            validated_data["sha256_hash"] = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return super().update(instance, validated_data)


class ProjectFileSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectFile
        fields = [
            "id",
            "file_name",
            "relative_path",
            "language",
            "size_bytes",
            "line_count",
            "updated_at",
        ]


class ProjectFolderSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectFolder
        fields = ["id", "project", "name", "path", "parent", "created_at"]
        read_only_fields = ["id", "created_at"]


class ProjectSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source="owner.email", read_only=True)
    owner_username = serializers.CharField(source="owner.username", read_only=True)
    file_count = serializers.SerializerMethodField()
    total_lines = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "description",
            "owner",
            "owner_email",
            "owner_username",
            "team",
            "primary_language",
            "visibility",
            "is_archived",
            "source_type",
            "github_repo_full_name",
            "file_count",
            "total_lines",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at"]

    def get_file_count(self, obj) -> int:
        return obj.files.count()

    def get_total_lines(self, obj) -> int:
        return sum(obj.files.values_list("line_count", flat=True))


def get_accessible_projects_queryset(user):
    qs = Project.objects.select_related("owner", "team")
    if user.hierarchy_level >= 80:
        return qs
    resource_ids = list(
        ResourcePermission.objects.filter(
            user=user, resource_type="project", permission__code="projects.view"
        ).values_list("resource_id", flat=True)
    )
    return qs.filter(
        Q(owner=user)
        | Q(team__members=user)
        | Q(visibility="organization")
        | Q(id__in=resource_ids)
    ).distinct()


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "projects.view",
        "POST": "projects.create",
        "PUT": "projects.update",
        "PATCH": "projects.update",
        "DELETE": "projects.delete",
    }
    filterset_fields = ["primary_language", "is_archived", "visibility", "source_type"]
    search_fields = ["name", "description", "github_repo_full_name"]

    def get_queryset(self):
        return get_accessible_projects_queryset(self.request.user)

    def perform_create(self, serializer):
        project = serializer.save(owner=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="project.created",
            resource_type="project",
            resource_id=str(project.id),
            metadata={"name": project.name},
        )

    def destroy(self, request, *args, **kwargs):
        project = self.get_object()
        if str(project.owner_id) != str(request.user.id) and request.user.hierarchy_level < 80:
            return Response(
                {"detail": "Only the project owner or an administrator can delete this project."},
                status=status.HTTP_403_FORBIDDEN,
            )
        pid = str(project.id)
        pname = project.name
        project.delete()
        log_audit_event(
            actor=request.user,
            action="project.deleted",
            resource_type="project",
            resource_id=pid,
            severity="warning",
            metadata={"name": pname},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"])
    def files(self, request, pk=None):
        project = self.get_object()
        files = project.files.all()
        folders = project.folders.all()
        return Response(
            {
                "folders": ProjectFolderSerializer(folders, many=True).data,
                "files": ProjectFileSummarySerializer(files, many=True).data,
            }
        )

    @action(detail=True, methods=["post"], url_path="create-file")
    def create_file(self, request, pk=None):
        if not user_has_permission(request.user, "projects.update"):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        project = self.get_object()
        data = request.data.copy()
        data["project"] = str(project.id)
        serializer = ProjectFileSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        file_obj = serializer.save()
        return Response(ProjectFileSerializer(file_obj).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="create-folder")
    def create_folder(self, request, pk=None):
        if not user_has_permission(request.user, "projects.update"):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        project = self.get_object()
        name = request.data.get("name", "").strip()
        path_val = request.data.get("path", name).strip("/")
        if not name or not path_val:
            return Response({"detail": "Folder name is required."}, status=status.HTTP_400_BAD_REQUEST)
        folder, _ = ProjectFolder.objects.get_or_create(
            project=project, path=path_val, defaults={"name": name}
        )
        return Response(ProjectFolderSerializer(folder).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        if not user_has_permission(request.user, "projects.update"):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        project = self.get_object()
        project.is_archived = not project.is_archived
        project.save(update_fields=["is_archived"])
        return Response(ProjectSerializer(project).data)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        if not user_has_permission(request.user, "projects.download"):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        project = self.get_object()
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in project.files.all():
                zf.writestr(f.relative_path, f.content.encode("utf-8"))
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type="application/zip")
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project.name)
        response["Content-Disposition"] = f'attachment; filename="{safe_name}.zip"'
        return response


class ProjectFileViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectFileSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "projects.view",
        "POST": "projects.update",
        "PUT": "projects.update",
        "PATCH": "projects.update",
        "DELETE": "projects.update",
    }

    def get_queryset(self):
        accessible = get_accessible_projects_queryset(self.request.user)
        return ProjectFile.objects.filter(project__in=accessible)


router = DefaultRouter()
router.register("files", ProjectFileViewSet, basename="project-file")
router.register("", ProjectViewSet, basename="project")
urlpatterns = [path("", include(router.urls))]
