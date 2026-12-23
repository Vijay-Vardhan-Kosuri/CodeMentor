"""AI Unit Test Generator supporting 7 frameworks and test file download."""
from django.http import HttpResponse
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
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission
from apps.test_generation.models import SUPPORTED_FRAMEWORKS, GeneratedTestSuite


class GeneratedTestSuiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = GeneratedTestSuite
        fields = [
            "id",
            "project_file",
            "language",
            "framework",
            "source_code",
            "test_file_name",
            "test_code",
            "test_cases",
            "ai_provider_used",
            "created_at",
        ]


class GeneratedTestSuiteViewSet(viewsets.ModelViewSet):
    serializer_class = GeneratedTestSuiteSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "analysis.view"

    def get_queryset(self):
        return GeneratedTestSuite.objects.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request):
        if not user_has_permission(request.user, "tests.generate"):
            return Response({"detail": "Missing permission: tests.generate"}, status=status.HTTP_403_FORBIDDEN)
        code = request.data.get("code", "")
        language = request.data.get("language", "python")
        framework = request.data.get("framework", "pytest")
        file_path = request.data.get("file_path", f"module.{language}")
        project_file_id = request.data.get("project_file_id")

        if not code.strip():
            return Response({"detail": "Source code is required."}, status=status.HTTP_400_BAD_REQUEST)
        valid_fw = {fw for fw, _ in SUPPORTED_FRAMEWORKS}
        if framework not in valid_fw:
            return Response({"detail": f"Unsupported framework '{framework}'."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            ai_resp = execute_ai_task(
                user=request.user,
                task_type="test_generation",
                variables={
                    "language": language,
                    "framework": framework,
                    "file_path": file_path,
                    "code": code,
                },
                require_ai=bool(request.data.get("require_ai", False)),
            )
        except AIProviderNotConfiguredError as exc:
            return Response({"code": "ai_provider_not_configured", "detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderQuotaError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except AIProviderCallError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        res = ai_resp.get("result", {})
        suite = GeneratedTestSuite.objects.create(
            user=request.user,
            project_file_id=project_file_id or None,
            language=language,
            framework=framework,
            source_code=code,
            test_file_name=res.get("test_file_name", f"test_{framework}.py"),
            test_code=res.get("test_code", res.get("raw_text", "")),
            test_cases=res.get("test_cases", []),
            ai_provider_used=f"{ai_resp['provider']}:{ai_resp['model']}",
        )
        return Response(GeneratedTestSuiteSerializer(suite).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        suite = self.get_object()
        response = HttpResponse(suite.test_code, content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{suite.test_file_name}"'
        return response


router = DefaultRouter()
router.register("", GeneratedTestSuiteViewSet, basename="generated-test-suite")
urlpatterns = [path("", include(router.urls))]
