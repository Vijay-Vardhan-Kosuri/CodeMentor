"""Shared Pytest fixtures for CodeMentor AI backend test suite."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.ai_engine.seed import seed_prompt_templates
from apps.ai_providers.models import AIProviderConfig
from apps.permissions.seed import seed_roles_and_permissions
from apps.roles.models import Role
from apps.subscriptions.seed import seed_subscription_plans

User = get_user_model()


@pytest.fixture
def seeded_rbac(db):
    seed_roles_and_permissions()
    seed_subscription_plans()
    seed_prompt_templates()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(seeded_rbac):
    def _create(email: str, username: str, role_slug: str = "developer", **kwargs):
        role = Role.objects.get(slug=role_slug)
        user = User.objects.create_user(
            email=email,
            username=username,
            password=kwargs.pop("password", "StrongPass!2026"),
            role=role,
            is_verified=kwargs.pop("is_verified", True),
            is_superuser=(role_slug == "super_admin"),
            is_staff=(role_slug in ("super_admin", "admin")),
            **kwargs,
        )
        return user

    return _create


@pytest.fixture
def auth_client(api_client, make_user):
    def _client(role_slug: str = "developer", email: str | None = None, username: str | None = None):
        em = email or f"{role_slug}@test.local"
        un = username or f"user_{role_slug}"
        user = User.objects.filter(email=em).first() or make_user(em, un, role_slug=role_slug)
        client = APIClient()
        client.force_authenticate(user=user)
        return client, user

    return _client


@pytest.fixture
def configured_openai_provider(db):
    cfg = AIProviderConfig(
        name="Test OpenAI",
        provider_type="openai",
        base_url="https://api.openai.com/v1",
        default_model="gpt-4o-mini",
        is_active=True,
        is_default=True,
    )
    cfg.set_api_key("sk-test-key-1234567890")
    cfg.save()
    return cfg
