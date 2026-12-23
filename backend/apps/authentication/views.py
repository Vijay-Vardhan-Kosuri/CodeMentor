"""Authentication views: register, login, refresh, logout, verify email, password reset, MFA."""
import secrets
from datetime import timedelta

import pyotp
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import EmailVerificationToken, LoginHistory, PasswordResetToken
from apps.audit_logs.middleware import get_audit_context
from apps.audit_logs.services import log_audit_event
from apps.authentication.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    MfaVerifySerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    VerifyEmailSerializer,
)
from apps.permissions.drf_permissions import get_user_permission_codes
from apps.roles.models import Role
from codementor.encryption import decrypt_secret, encrypt_secret

User = get_user_model()


def _serialize_auth_user(user) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "username": user.username,
        "full_name": user.full_name,
        "avatar_initials": user.avatar_initials,
        "role": user.role_slug,
        "role_name": user.role.name if user.role else "Viewer",
        "hierarchy_level": user.hierarchy_level,
        "permissions": sorted(get_user_permission_codes(user)),
        "is_verified": user.is_verified,
        "mfa_enabled": user.mfa_enabled,
        "preferred_theme": user.preferred_theme,
        "preferred_explanation_level": user.preferred_explanation_level,
    }


class RegisterView(APIView):
    """Register a new Developer account and send an email verification token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        developer_role = Role.objects.filter(slug="developer").first()
        user = User.objects.create_user(
            email=data["email"],
            username=data["username"],
            full_name=data.get("full_name", ""),
            password=data["password"],
            role=developer_role,
            is_verified=False,
        )

        token_str = secrets.token_urlsafe(32)
        EmailVerificationToken.objects.create(
            user=user,
            token=token_str,
            expires_at=timezone.now() + timedelta(hours=24),
        )

        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token_str}"
        send_mail(
            subject="Verify your CodeMentor AI account",
            message=f"Welcome to CodeMentor AI! Verify your email using this link: {verify_url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )

        log_audit_event(
            actor=user,
            action="auth.register",
            resource_type="user",
            resource_id=str(user.id),
            metadata={"email": user.email},
        )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": _serialize_auth_user(user),
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "verification_required": True,
                "verification_token_preview": token_str if settings.DEBUG else None,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate user with email/password (+ optional TOTP MFA) and issue JWT pair."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]
        mfa_code = serializer.validated_data.get("mfa_code", "").strip()
        ctx = get_audit_context()

        user = authenticate(request, email=email, password=password)
        if not user:
            existing = User.objects.filter(email=email).first()
            LoginHistory.objects.create(
                user=existing,
                email_attempted=email,
                ip_address=ctx.get("ip_address"),
                user_agent=ctx.get("user_agent", ""),
                success=False,
                failure_reason="Invalid credentials",
            )
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active or user.is_suspended:
            LoginHistory.objects.create(
                user=user,
                email_attempted=email,
                ip_address=ctx.get("ip_address"),
                user_agent=ctx.get("user_agent", ""),
                success=False,
                failure_reason="Account suspended or inactive",
            )
            return Response(
                {"detail": "Your account is suspended or inactive."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if user.mfa_enabled:
            if not mfa_code:
                return Response(
                    {"mfa_required": True, "detail": "Multi-factor authentication code required."},
                    status=status.HTTP_200_OK,
                )
            secret = decrypt_secret(user.mfa_secret_encrypted)
            totp = pyotp.TOTP(secret)
            if not totp.verify(mfa_code, valid_window=1):
                LoginHistory.objects.create(
                    user=user,
                    email_attempted=email,
                    ip_address=ctx.get("ip_address"),
                    user_agent=ctx.get("user_agent", ""),
                    success=False,
                    failure_reason="Invalid MFA code",
                )
                return Response(
                    {"detail": "Invalid MFA verification code."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

        user.last_active_at = timezone.now()
        user.save(update_fields=["last_active_at"])

        LoginHistory.objects.create(
            user=user,
            email_attempted=email,
            ip_address=ctx.get("ip_address"),
            user_agent=ctx.get("user_agent", ""),
            success=True,
        )
        log_audit_event(
            actor=user,
            action="auth.login",
            resource_type="user",
            resource_id=str(user.id),
        )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": _serialize_auth_user(user),
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            }
        )


class RotatingTokenRefreshView(TokenRefreshView):
    """Refresh access token and rotate refresh token."""

    permission_classes = [permissions.AllowAny]


class LogoutView(APIView):
    """Blacklist refresh token on logout."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        log_audit_event(
            actor=request.user,
            action="auth.logout",
            resource_type="user",
            resource_id=str(request.user.id),
        )
        return Response({"detail": "Successfully logged out."})


class VerifyEmailView(APIView):
    """Verify user email address using a verification token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = EmailVerificationToken.objects.select_related("user").filter(
            token=serializer.validated_data["token"]
        ).first()
        if not token_obj or not token_obj.is_valid():
            return Response(
                {"detail": "Verification token is invalid or expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token_obj.user
        user.is_verified = True
        user.save(update_fields=["is_verified"])
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        log_audit_event(
            actor=user,
            action="auth.email_verified",
            resource_type="user",
            resource_id=str(user.id),
        )
        return Response({"detail": "Email verified successfully."})


class PasswordResetRequestView(APIView):
    """Send password reset link without leaking account existence."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        token_preview = None
        if user:
            token_str = secrets.token_urlsafe(32)
            PasswordResetToken.objects.create(
                user=user,
                token=token_str,
                expires_at=timezone.now() + timedelta(hours=2),
            )
            reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token_str}"
            send_mail(
                subject="CodeMentor AI Password Reset",
                message=f"Reset your password using this link: {reset_url}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            log_audit_event(
                actor=user,
                action="auth.password_reset_requested",
                resource_type="user",
                resource_id=str(user.id),
            )
            if settings.DEBUG:
                token_preview = token_str
        payload = {"detail": "If an account exists for that email, a reset link has been sent."}
        if token_preview:
            payload["reset_token_preview"] = token_preview
        return Response(payload)


class PasswordResetConfirmView(APIView):
    """Complete password reset using a valid reset token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = PasswordResetToken.objects.select_related("user").filter(
            token=serializer.validated_data["token"]
        ).first()
        if not token_obj or not token_obj.is_valid():
            return Response(
                {"detail": "Password reset token is invalid or expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token_obj.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        log_audit_event(
            actor=user,
            action="auth.password_reset_completed",
            resource_type="user",
            resource_id=str(user.id),
            severity="warning",
        )
        return Response({"detail": "Password has been reset successfully."})


class ChangePasswordView(APIView):
    """Change password for authenticated user."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["current_password"]):
            return Response(
                {"detail": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        log_audit_event(
            actor=user,
            action="auth.password_changed",
            resource_type="user",
            resource_id=str(user.id),
            severity="warning",
        )
        return Response({"detail": "Password updated successfully."})


class MfaSetupView(APIView):
    """Generate a new TOTP secret and provisioning URI for MFA enrollment."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        secret = pyotp.random_base32()
        user.mfa_secret_encrypted = encrypt_secret(secret)
        user.save(update_fields=["mfa_secret_encrypted"])
        totp = pyotp.TOTP(secret)
        uri = totp.provisioning_uri(name=user.email, issuer_name="CodeMentor AI")
        return Response({"secret": secret, "provisioning_uri": uri})


class MfaEnableView(APIView):
    """Verify TOTP code and enable MFA on the user's account."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = MfaVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        secret = decrypt_secret(user.mfa_secret_encrypted)
        if not secret or not pyotp.TOTP(secret).verify(serializer.validated_data["code"], valid_window=1):
            return Response(
                {"detail": "Invalid verification code."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.mfa_enabled = True
        user.save(update_fields=["mfa_enabled"])
        log_audit_event(
            actor=user,
            action="auth.mfa_enabled",
            resource_type="user",
            resource_id=str(user.id),
            severity="warning",
        )
        return Response({"mfa_enabled": True, "detail": "MFA enabled successfully."})


class MfaDisableView(APIView):
    """Disable MFA on the user's account."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        user.mfa_enabled = False
        user.mfa_secret_encrypted = ""
        user.save(update_fields=["mfa_enabled", "mfa_secret_encrypted"])
        log_audit_event(
            actor=user,
            action="auth.mfa_disabled",
            resource_type="user",
            resource_id=str(user.id),
            severity="warning",
        )
        return Response({"mfa_enabled": False, "detail": "MFA disabled."})


class MeView(APIView):
    """Return current authenticated user profile, role, and permissions."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(_serialize_auth_user(request.user))
