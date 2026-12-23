"""AI Debugging Assistant with explicit user confirmation before modifying source files."""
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
from apps.audit_logs.services import log_audit_event
from apps.debugging.models import DebugSession
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission


class DebugSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DebugSession
        fields = [
            "id",
            "project_file",
            "language",
            "error_message",
            "original_code",
            "root_cause",
            "error_type",
            "affected_lines",
            "explanation",
            "suggested_code",
            "fix_steps",
            "status",
            "ai_provider_used",
            "created_at",
        ]


class DebugSessionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DebugSessionSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "analysis.view"

    def get_queryset(self):
        return DebugSession.objects.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="diagnose")
    def diagnose(self, request):
        if not user_has_permission(request.user, "debugging.run"):
            return Response({"detail": "Missing permission: debugging.run"}, status=status.HTTP_403_FORBIDDEN)
        code = request.data.get("code", "")
        error_message = request.data.get("error_message", "")
        language = request.data.get("language", "python")
        project_file_id = request.data.get("project_file_id")

        if not code.strip() and not error_message.strip():
            return Response(
                {"detail": "Provide source code or an error message/stack trace."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            ai_resp = execute_ai_task(
                user=request.user,
                task_type="debugging",
                variables={
                    "language": language,
                    "error_message": error_message or "No stack trace provided; inspect for potential bugs.",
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
        session = DebugSession.objects.create(
            user=request.user,
            project_file_id=project_file_id or None,
            language=language,
            error_message=error_message,
            original_code=code,
            root_cause=res.get("root_cause", ""),
            error_type=res.get("error_type", ""),
            affected_lines=res.get("affected_lines", []),
            explanation=res.get("explanation", res.get("raw_text", "")),
            suggested_code=res.get("suggested_code", code),
            fix_steps=res.get("fix_steps", []),
            status="pending",
            ai_provider_used=f"{ai_resp['provider']}:{ai_resp['model']}",
        )
        return Response(DebugSessionSerializer(session).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        session = self.get_object()
        session.status = "accepted"
        session.save(update_fields=["status"])
        if session.project_file and session.suggested_code:
            pf = session.project_file
            pf.content = session.suggested_code
            pf.line_count = len(pf.content.splitlines()) or 1
            pf.size_bytes = len(pf.content.encode("utf-8"))
            pf.save(update_fields=["content", "line_count", "size_bytes", "updated_at"])
        log_audit_event(
            actor=request.user,
            action="debugging.fix_accepted",
            resource_type="debug_session",
            resource_id=str(session.id),
        )
        return Response(DebugSessionSerializer(session).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        session = self.get_object()
        session.status = "rejected"
        session.save(update_fields=["status"])
        return Response(DebugSessionSerializer(session).data)


router = DefaultRouter()
router.register("", DebugSessionViewSet, basename="debug-session")
urlpatterns = [path("", include(router.urls))]
