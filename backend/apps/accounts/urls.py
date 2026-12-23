"""User profile, preferences, and login history endpoints."""
from django.urls import path
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import LoginHistory
from apps.authentication.views import _serialize_auth_user


class ProfileUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    job_title = serializers.CharField(max_length=100, required=False, allow_blank=True)
    bio = serializers.CharField(required=False, allow_blank=True)
    preferred_theme = serializers.ChoiceField(choices=["dark", "light"], required=False)
    preferred_explanation_level = serializers.ChoiceField(
        choices=["beginner", "intermediate", "advanced"], required=False
    )


class ProfileView(APIView):
    """Get or update the authenticated user's profile and preferences."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        data = _serialize_auth_user(user)
        data.update(
            {
                "job_title": user.job_title,
                "bio": user.bio,
                "created_at": user.created_at,
                "last_active_at": user.last_active_at,
            }
        )
        return Response(data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        for field, value in serializer.validated_data.items():
            setattr(user, field, value)
        user.save()
        return self.get(request)


class LoginHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginHistory
        fields = [
            "id",
            "email_attempted",
            "ip_address",
            "user_agent",
            "success",
            "failure_reason",
            "created_at",
        ]


class MyLoginHistoryView(generics.ListAPIView):
    """List recent login attempts for the current user."""

    serializer_class = LoginHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return LoginHistory.objects.filter(user=self.request.user)


urlpatterns = [
    path("profile/", ProfileView.as_view(), name="account-profile"),
    path("login-history/", MyLoginHistoryView.as_view(), name="account-login-history"),
]
