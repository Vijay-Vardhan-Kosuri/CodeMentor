"""Subscription plans, user subscription switching, and history endpoints."""
from datetime import timedelta

from django.urls import include, path
from django.utils import timezone
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter
from rest_framework.views import APIView

from apps.audit_logs.services import log_audit_event
from apps.permissions.drf_permissions import HasRBACPermission
from apps.subscriptions.models import SubscriptionHistory, SubscriptionPlan, UserSubscription


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = [
            "id",
            "name",
            "slug",
            "monthly_price_usd",
            "monthly_ai_requests_limit",
            "monthly_tokens_limit",
            "max_file_size_mb",
            "max_projects",
            "max_github_repos",
            "features",
            "is_active",
        ]


class SubscriptionPlanViewSet(viewsets.ModelViewSet):
    queryset = SubscriptionPlan.objects.all()
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "subscriptions.view",
        "POST": "subscriptions.manage",
        "PUT": "subscriptions.manage",
        "PATCH": "subscriptions.manage",
        "DELETE": "subscriptions.manage",
    }
    pagination_class = None


class MySubscriptionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        sub = UserSubscription.objects.select_related("plan").filter(user=request.user).first()
        if not sub:
            free_plan = SubscriptionPlan.objects.filter(slug="free").first()
            if not free_plan:
                return Response({"plan": None, "status": "none"})
            sub = UserSubscription.objects.create(
                user=request.user,
                plan=free_plan,
                renews_at=timezone.now() + timedelta(days=30),
            )
        history = SubscriptionHistory.objects.filter(user=request.user)[:10]
        return Response(
            {
                "id": str(sub.id),
                "status": sub.status,
                "started_at": sub.started_at,
                "renews_at": sub.renews_at,
                "plan": SubscriptionPlanSerializer(sub.plan).data,
                "history": [
                    {
                        "id": str(h.id),
                        "previous_plan": h.previous_plan,
                        "new_plan": h.new_plan,
                        "reason": h.reason,
                        "created_at": h.created_at,
                    }
                    for h in history
                ],
            }
        )

    def post(self, request):
        plan_slug = request.data.get("plan_slug")
        plan = SubscriptionPlan.objects.filter(slug=plan_slug, is_active=True).first()
        if not plan:
            return Response({"detail": "Plan not found."}, status=status.HTTP_404_NOT_FOUND)
        sub = UserSubscription.objects.select_related("plan").filter(user=request.user).first()
        prev_slug = sub.plan.slug if sub else ""
        if sub:
            sub.plan = plan
            sub.status = "active"
            sub.renews_at = timezone.now() + timedelta(days=30)
            sub.save()
        else:
            sub = UserSubscription.objects.create(
                user=request.user,
                plan=plan,
                renews_at=timezone.now() + timedelta(days=30),
            )
        SubscriptionHistory.objects.create(
            user=request.user,
            previous_plan=prev_slug,
            new_plan=plan.slug,
            changed_by=request.user,
            reason=request.data.get("reason", "Plan changed by user"),
        )
        log_audit_event(
            actor=request.user,
            action="subscription.changed",
            resource_type="subscription",
            resource_id=str(sub.id),
            metadata={"from": prev_slug, "to": plan.slug},
        )
        return Response(
            {
                "id": str(sub.id),
                "status": sub.status,
                "plan": SubscriptionPlanSerializer(plan).data,
            }
        )


router = DefaultRouter()
router.register("plans", SubscriptionPlanViewSet, basename="subscription-plan")

urlpatterns = [
    path("my-subscription/", MySubscriptionView.as_view(), name="my-subscription"),
    path("", include(router.urls)),
]
