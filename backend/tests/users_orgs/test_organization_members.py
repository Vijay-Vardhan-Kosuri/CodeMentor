"""Test adding a member to an organization."""
from apps.organizations.models import Organization


def test_organization_add_member(auth_client, make_user):
    client, owner = auth_client("super_admin")
    member = make_user("orgmem@test.local", "orgmem")
    org = Organization.objects.create(name="Beta Org", slug="beta-org", owner=owner)
    resp = client.post(
        f"/api/v1/organizations/{org.id}/add-member/",
        {"user_id": str(member.id), "title": "Staff Engineer"},
        format="json",
    )
    assert resp.status_code == 200
