"""Support ticket CRUD and resolution endpoints."""
from django.urls import include, path
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.notifications.services import create_notification
from apps.permissions.drf_permissions import user_has_permission
from apps.support.models import SupportTicket


class SupportTicketSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = SupportTicket
        fields = [
            "id",
            "user",
            "user_email",
            "subject",
            "description",
            "priority",
            "status",
            "assigned_to",
            "resolution_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class SupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "priority"]
    search_fields = ["subject", "description"]

    def get_queryset(self):
        if user_has_permission(self.request.user, "support.manage"):
            return SupportTicket.objects.select_related("user").all()
        return SupportTicket.objects.select_related("user").filter(user=self.request.user)

    def perform_create(self, serializer):
        ticket = serializer.save(user=self.request.user)
        log_audit_event(
            actor=self.request.user,
            action="support.ticket_created",
            resource_type="support_ticket",
            resource_id=str(ticket.id),
            metadata={"subject": ticket.subject, "priority": ticket.priority},
        )

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        if not user_has_permission(request.user, "support.manage"):
            return Response({"detail": "Permission denied."}, status=403)
        ticket = self.get_object()
        ticket.status = "resolved"
        ticket.resolution_notes = request.data.get("resolution_notes", "Resolved by support.")
        ticket.assigned_to = request.user
        ticket.save()
        create_notification(
            user=ticket.user,
            title=f"Support ticket resolved: {ticket.subject}",
            message=ticket.resolution_notes,
            category="admin",
            link="/support",
        )
        return Response(SupportTicketSerializer(ticket).data)


router = DefaultRouter()
router.register("", SupportTicketViewSet, basename="support-ticket")
urlpatterns = [path("", include(router.urls))]
