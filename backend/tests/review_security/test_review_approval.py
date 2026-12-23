"""Test Code Reviewer can approve and request changes, while Developer cannot."""
from apps.code_review.models import CodeReviewSubmission


def test_review_approve_and_request_changes(auth_client):
    dev_client, dev = auth_client("developer", email="ra1@test.local", username="ra1")
    rev_client, _ = auth_client("code_reviewer", email="ra2@test.local", username="ra2")
    sub = CodeReviewSubmission.objects.create(submitted_by=dev, title="PR 2", source_code="x = 1")

    # Developer cannot approve
    assert dev_client.post(f"/api/v1/reviews/{sub.id}/approve/").status_code == 403

    # Reviewer can approve
    ok = rev_client.post(f"/api/v1/reviews/{sub.id}/approve/")
    assert ok.status_code == 200
    assert ok.data["status"] == "approved"

    # Reviewer can request changes
    chg = rev_client.post(f"/api/v1/reviews/{sub.id}/request-changes/")
    assert chg.status_code == 200
    assert chg.data["status"] == "changes_requested"
