"""AI Engine prompt template management and request log endpoints."""
from django.urls import include, path
from rest_framework import serializers, viewsets
from rest_framework.routers import DefaultRouter

from apps.ai_engine.models import AIRequestLog, PromptTemplate
from apps.permissions.drf_permissions import HasRBACPermission


class PromptTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromptTemplate
        fields = [
            "id",
            "name",
            "task_type",
            "version",
            "system_prompt",
            "user_prompt_template",
            "is_active",
            "updated_at",
        ]


class AIRequestLogSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True, default=None)

    class Meta:
        model = AIRequestLog
        fields = [
            "id",
            "user",
            "user_email",
            "provider_name",
            "model_name",
            "task_type",
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
            "latency_ms",
            "status",
            "error_message",
            "created_at",
        ]


class PromptTemplateViewSet(viewsets.ModelViewSet):
    queryset = PromptTemplate.objects.all()
    serializer_class = PromptTemplateSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "ai_providers.view",
        "POST": "ai_providers.configure",
        "PUT": "ai_providers.configure",
        "PATCH": "ai_providers.configure",
        "DELETE": "ai_providers.configure",
    }
    pagination_class = None


class AIRequestLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AIRequestLog.objects.select_related("user").all()
    serializer_class = AIRequestLogSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "ai_providers.view"
    filterset_fields = ["task_type", "status", "provider_name"]


router = DefaultRouter()
router.register("prompts", PromptTemplateViewSet, basename="prompt-template")
router.register("logs", AIRequestLogViewSet, basename="ai-request-log")
urlpatterns = [path("", include(router.urls))]
