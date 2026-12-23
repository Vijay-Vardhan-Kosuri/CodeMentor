"""Authentication URL routes."""
from django.urls import path

from apps.authentication.views import (
    ChangePasswordView,
    LoginView,
    LogoutView,
    MeView,
    MfaDisableView,
    MfaEnableView,
    MfaSetupView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
    RotatingTokenRefreshView,
    VerifyEmailView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", RotatingTokenRefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("mfa/setup/", MfaSetupView.as_view(), name="auth-mfa-setup"),
    path("mfa/enable/", MfaEnableView.as_view(), name="auth-mfa-enable"),
    path("mfa/disable/", MfaDisableView.as_view(), name="auth-mfa-disable"),
    path("me/", MeView.as_view(), name="auth-me"),
]
