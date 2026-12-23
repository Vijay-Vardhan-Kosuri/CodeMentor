"""Test system roles cannot be deleted even by Super Admin."""
from apps.roles.models import Role


def test_system_role_deletion_blocked(auth_client):
    client, _ = auth_client("super_admin")
    dev_role = Role.objects.get(slug="developer")
    resp = client.delete(f"/api/v1/roles/{dev_role.id}/")
    assert resp.status_code == 400
    assert Role.objects.filter(slug="developer").exists()
