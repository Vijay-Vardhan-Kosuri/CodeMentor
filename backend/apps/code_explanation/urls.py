"""Line-by-line code explanation model and endpoints."""
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.ai_engine.llm_client import (
    AIProviderCallError,
    AIProviderNotConfiguredError,
    AIProviderQuotaError,
    execute_ai_task,
)
from apps.code_explanation.models import CodeExplanation
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission


class CodeExplanationSerializer(serializers.ModelSerializer):
    class Meta:
        model = CodeExplanation
        fields = [
            "id",
            "project_file",
            "language",
            "level",
            "source_code",
            "overview",
            "execution_flow",
            "line_explanations",
            "dependencies",
            "concepts",
            "ai_provider_used",
            "created_at",
        ]


class CodeExplanationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CodeExplanationSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "analysis.view"

    def get_queryset(self):
        return CodeExplanation.objects.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="explain")
    def explain(self, request):
        if not user_has_permission(request.user, "explanation.run"):
            return Response({"detail": "Missing permission: explanation.run"}, status=status.HTTP_403_FORBIDDEN)
        code = request.data.get("code", "")
        language = request.data.get("language", "python")
        level = request.data.get("level", "intermediate")
        project_file_id = request.data.get("project_file_id")

        if not code.strip():
            return Response({"detail": "Source code is required."}, status=status.HTTP_400_BAD_REQUEST)
        if level not in ("beginner", "intermediate", "advanced"):
            return Response({"detail": "Level must be beginner, intermediate, or advanced."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            ai_resp = execute_ai_task(
                user=request.user,
                task_type="code_explanation",
                variables={"language": language, "level": level, "code": code},
                require_ai=bool(request.data.get("require_ai", False)),
            )
        except AIProviderNotConfiguredError as exc:
            return Response({"code": "ai_provider_not_configured", "detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderQuotaError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except AIProviderCallError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        res = ai_resp.get("result", {})
        obj = CodeExplanation.objects.create(
            user=request.user,
            project_file_id=project_file_id or None,
            language=language,
            level=level,
            source_code=code,
            overview=res.get("overview", res.get("raw_text", "")),
            execution_flow=res.get("execution_flow", []),
            line_explanations=res.get("line_explanations", []),
            dependencies=res.get("dependencies", []),
            concepts=res.get("concepts", []),
            ai_provider_used=f"{ai_resp['provider']}:{ai_resp['model']}",
        )
        return Response(CodeExplanationSerializer(obj).data, status=status.HTTP_201_CREATED)


router = DefaultRouter()
router.register("", CodeExplanationViewSet, basename="code-explanation")
urlpatterns = [path("", include(router.urls))]
