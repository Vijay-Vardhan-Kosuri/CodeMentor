"""AI provider CRUD, default selection, and live connectivity test endpoints."""
import httpx
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.ai_providers.models import AIProviderConfig
from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission


class AIProviderConfigSerializer(serializers.ModelSerializer):
    api_key = serializers.CharField(write_only=True, required=False, allow_blank=True)
    has_api_key = serializers.BooleanField(read_only=True)

    class Meta:
        model = AIProviderConfig
        fields = [
            "id",
            "name",
            "provider_type",
            "base_url",
            "api_key",
            "has_api_key",
            "default_model",
            "available_models",
            "is_active",
            "is_default",
            "timeout_seconds",
            "max_retries",
            "rate_limit_rpm",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        raw_key = validated_data.pop("api_key", "")
        instance = AIProviderConfig(**validated_data)
        if raw_key:
            instance.set_api_key(raw_key)
        instance.save()
        return instance

    def update(self, instance, validated_data):
        raw_key = validated_data.pop("api_key", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        if raw_key is not None and raw_key != "":
            instance.set_api_key(raw_key)
        instance.save()
        return instance


class AIProviderConfigViewSet(viewsets.ModelViewSet):
    queryset = AIProviderConfig.objects.all()
    serializer_class = AIProviderConfigSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "ai_providers.view",
        "POST": "ai_providers.configure",
        "PUT": "ai_providers.configure",
        "PATCH": "ai_providers.configure",
        "DELETE": "ai_providers.configure",
    }
    pagination_class = None

    def perform_create(self, serializer):
        cfg = serializer.save(created_by=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="ai_provider.created",
            resource_type="ai_provider",
            resource_id=str(cfg.id),
            severity="warning",
            metadata={"name": cfg.name, "provider_type": cfg.provider_type},
        )

    def perform_update(self, serializer):
        cfg = serializer.save()
        log_audit_event(
            actor=self.request.user,
            action="ai_provider.updated",
            resource_type="ai_provider",
            resource_id=str(cfg.id),
            severity="warning",
            metadata={"name": cfg.name, "is_default": cfg.is_default},
        )

    @action(detail=True, methods=["post"], url_path="test-connection")
    def test_connection(self, request, pk=None):
        cfg = self.get_object()
        api_key = cfg.get_api_key()
        try:
            with httpx.Client(timeout=10.0) as client:
                if cfg.provider_type in ("openai", "openai_compatible"):
                    base = (cfg.base_url or "https://api.openai.com/v1").rstrip("/")
                    resp = client.get(
                        f"{base}/models",
                        headers={"Authorization": f"Bearer {api_key}"},
                    )
                elif cfg.provider_type == "anthropic":
                    resp = client.get(
                        "https://api.anthropic.com/v1/models",
                        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
                    )
                elif cfg.provider_type == "gemini":
                    resp = client.get(
                        f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
                    )
                elif cfg.provider_type == "ollama":
                    base = (cfg.base_url or "http://localhost:11434").rstrip("/")
                    resp = client.get(f"{base}/api/tags")
                else:
                    return Response({"reachable": False, "detail": "Unsupported provider type."})

                ok = 200 <= resp.status_code < 300
                return Response(
                    {
                        "reachable": ok,
                        "status_code": resp.status_code,
                        "detail": "Connection succeeded." if ok else resp.text[:300],
                    }
                )
        except Exception as exc:
            return Response(
                {"reachable": False, "detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )


router = DefaultRouter()
router.register("", AIProviderConfigViewSet, basename="ai-provider")
urlpatterns = [path("", include(router.urls))]
