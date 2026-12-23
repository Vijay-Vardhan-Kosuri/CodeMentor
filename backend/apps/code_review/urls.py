"""Code review submission, AI review, comments, and approve/request-changes endpoints."""
from django.db.models import Q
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
from apps.code_review.models import CodeReviewComment, CodeReviewSubmission
from apps.notifications.services import create_notification
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission


class CodeReviewCommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source="author.username", read_only=True, default="AI Reviewer")

    class Meta:
        model = CodeReviewComment
        fields = [
            "id",
            "submission",
            "author",
            "author_username",
            "is_ai_generated",
            "line_number",
            "severity",
            "body",
            "is_resolved",
            "created_at",
        ]
        read_only_fields = ["id", "submission", "author", "is_ai_generated", "created_at"]


class CodeReviewSubmissionSerializer(serializers.ModelSerializer):
    comments = CodeReviewCommentSerializer(many=True, read_only=True)
    submitted_by_username = serializers.CharField(source="submitted_by.username", read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True, default=None)

    class Meta:
        model = CodeReviewSubmission
        fields = [
            "id",
            "project",
            "project_name",
            "submitted_by",
            "submitted_by_username",
            "assigned_reviewer",
            "title",
            "description",
            "language",
            "source_code",
            "status",
            "ai_summary",
            "maintainability_score",
            "comments",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "submitted_by", "status", "ai_summary", "maintainability_score", "created_at", "updated_at"]


class CodeReviewSubmissionViewSet(viewsets.ModelViewSet):
    serializer_class = CodeReviewSubmissionSerializer
    permission_classes = [HasRBACPermission]
    permission_map = {
        "GET": "reviews.view",
        "POST": "reviews.submit",
        "PUT": "reviews.submit",
        "PATCH": "reviews.submit",
        "DELETE": "reviews.submit",
    }

    @property
    def required_permission(self):
        action_perms = {
            "approve": "reviews.approve",
            "request_changes": "reviews.approve",
            "add_comment": "reviews.comment",
            "run_ai_review": "reviews.view",
        }
        return action_perms.get(self.action)

    def get_permissions(self):
        if self.action in ("approve", "request_changes", "add_comment", "run_ai_review"):
            self.permission_map = {}
        return super().get_permissions()
    filterset_fields = ["status", "language", "project"]
    search_fields = ["title", "description"]

    def get_queryset(self):
        user = self.request.user
        qs = CodeReviewSubmission.objects.select_related(
            "project", "submitted_by", "assigned_reviewer"
        ).prefetch_related("comments__author")
        if user.hierarchy_level >= 50:  # Code Reviewer, Team Lead, Admin, Super Admin
            return qs
        return qs.filter(Q(submitted_by=user) | Q(assigned_reviewer=user)).distinct()

    def perform_create(self, serializer):
        submission = serializer.save(submitted_by=self.request.user)
        if submission.assigned_reviewer:
            create_notification(
                user=submission.assigned_reviewer,
                title=f"Code review assigned: {submission.title}",
                message=f"{self.request.user.username} requested your review.",
                category="review",
                link="/code-review",
            )
        log_audit_event(
            actor=self.request.user,
            action="code_review.submitted",
            resource_type="code_review",
            resource_id=str(submission.id),
            metadata={"title": submission.title},
        )

    @action(detail=True, methods=["post"], url_path="run-ai-review")
    def run_ai_review(self, request, pk=None):
        submission = self.get_object()
        try:
            ai_resp = execute_ai_task(
                user=request.user,
                task_type="code_review",
                variables={
                    "language": submission.language,
                    "title": submission.title,
                    "code": submission.source_code,
                },
            )
        except AIProviderNotConfiguredError as exc:
            return Response({"code": "ai_provider_not_configured", "detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderQuotaError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except AIProviderCallError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        res = ai_resp.get("result", {})
        submission.ai_summary = res.get("summary", res.get("raw_text", ""))
        if isinstance(res.get("maintainability_score"), (int, float)):
            submission.maintainability_score = float(res["maintainability_score"])
        submission.status = "in_review"
        submission.save()

        for c in res.get("comments", []):
            if isinstance(c, dict):
                CodeReviewComment.objects.create(
                    submission=submission,
                    is_ai_generated=True,
                    line_number=max(1, int(c.get("line_number") or 1)),
                    severity=c.get("severity", "suggestion")
                    if c.get("severity") in ("info", "suggestion", "warning", "blocker")
                    else "suggestion",
                    body=f"{c.get('comment', '')}\nSuggestion: {c.get('suggestion', '')}".strip(),
                )
        submission = self.get_queryset().get(pk=submission.pk)
        return Response(CodeReviewSubmissionSerializer(submission).data)

    @action(detail=True, methods=["post"], url_path="comments")
    def add_comment(self, request, pk=None):
        if not user_has_permission(request.user, "reviews.comment"):
            return Response({"detail": "Missing permission: reviews.comment"}, status=status.HTTP_403_FORBIDDEN)
        submission = self.get_object()
        body = request.data.get("body", "").strip()
        if not body:
            return Response({"detail": "Comment body is required."}, status=status.HTTP_400_BAD_REQUEST)
        comment = CodeReviewComment.objects.create(
            submission=submission,
            author=request.user,
            line_number=max(1, int(request.data.get("line_number", 1))),
            severity=request.data.get("severity", "suggestion"),
            body=body,
        )
        return Response(CodeReviewCommentSerializer(comment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        if not user_has_permission(request.user, "reviews.approve"):
            return Response({"detail": "Missing permission: reviews.approve"}, status=status.HTTP_403_FORBIDDEN)
        submission = self.get_object()
        submission.status = "approved"
        submission.save(update_fields=["status", "updated_at"])
        create_notification(
            user=submission.submitted_by,
            title=f"Review approved: {submission.title}",
            message=f"Approved by {request.user.username}.",
            category="review",
            link="/code-review",
        )
        log_audit_event(
            actor=request.user,
            action="code_review.approved",
            resource_type="code_review",
            resource_id=str(submission.id),
        )
        submission = self.get_queryset().get(pk=submission.pk)
        return Response(CodeReviewSubmissionSerializer(submission).data)

    @action(detail=True, methods=["post"], url_path="request-changes")
    def request_changes(self, request, pk=None):
        if not user_has_permission(request.user, "reviews.approve"):
            return Response({"detail": "Missing permission: reviews.approve"}, status=status.HTTP_403_FORBIDDEN)
        submission = self.get_object()
        submission.status = "changes_requested"
        submission.save(update_fields=["status", "updated_at"])
        create_notification(
            user=submission.submitted_by,
            title=f"Changes requested: {submission.title}",
            message=f"{request.user.username} requested changes.",
            category="review",
            link="/code-review",
        )
        submission = self.get_queryset().get(pk=submission.pk)
        return Response(CodeReviewSubmissionSerializer(submission).data)


router = DefaultRouter()
router.register("", CodeReviewSubmissionViewSet, basename="code-review")
urlpatterns = [path("", include(router.urls))]
