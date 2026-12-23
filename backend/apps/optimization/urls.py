"""Code optimization engine: complexity analysis, refactoring, and side-by-side comparison."""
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
from apps.optimization.models import OptimizationResult
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission


class OptimizationResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = OptimizationResult
        fields = [
            "id",
            "project_file",
            "language",
            "focus",
            "original_code",
            "optimized_code",
            "time_complexity_before",
            "time_complexity_after",
            "space_complexity_before",
            "space_complexity_after",
            "recommendations",
            "ai_provider_used",
            "created_at",
        ]


class OptimizationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OptimizationResultSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "analysis.view"

    def get_queryset(self):
        return OptimizationResult.objects.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="optimize")
    def optimize(self, request):
        if not user_has_permission(request.user, "optimization.run"):
            return Response({"detail": "Missing permission: optimization.run"}, status=status.HTTP_403_FORBIDDEN)
        code = request.data.get("code", "")
        language = request.data.get("language", "python")
        focus = request.data.get("focus", "performance_and_readability")
        project_file_id = request.data.get("project_file_id")

        if not code.strip():
            return Response({"detail": "Source code is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            ai_resp = execute_ai_task(
                user=request.user,
                task_type="optimization",
                variables={"language": language, "focus": focus, "code": code},
                require_ai=bool(request.data.get("require_ai", False)),
            )
        except AIProviderNotConfiguredError as exc:
            return Response({"code": "ai_provider_not_configured", "detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderQuotaError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except AIProviderCallError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        res = ai_resp.get("result", {})
        obj = OptimizationResult.objects.create(
            user=request.user,
            project_file_id=project_file_id or None,
            language=language,
            focus=focus,
            original_code=code,
            optimized_code=res.get("optimized_code", code),
            time_complexity_before=res.get("time_complexity_before", ""),
            time_complexity_after=res.get("time_complexity_after", ""),
            space_complexity_before=res.get("space_complexity_before", ""),
            space_complexity_after=res.get("space_complexity_after", ""),
            recommendations=res.get("recommendations", []),
            ai_provider_used=f"{ai_resp['provider']}:{ai_resp['model']}",
        )
        return Response(OptimizationResultSerializer(obj).data, status=status.HTTP_201_CREATED)


router = DefaultRouter()
router.register("", OptimizationViewSet, basename="optimization")
urlpatterns = [path("", include(router.urls))]
