"""Test adding comments to a code review submission."""
from apps.code_review.models import CodeReviewSubmission


def test_add_review_comment(auth_client):
    dev_client, dev = auth_client("developer", email="rc1@test.local", username="rc1")
    rev_client, _ = auth_client("code_reviewer", email="rc2@test.local", username="rc2")
    sub = CodeReviewSubmission.objects.create(submitted_by=dev, title="PR 1", source_code="x = 1")

    resp = rev_client.post(
        f"/api/v1/reviews/{sub.id}/comments/",
        {"line_number": 1, "severity": "warning", "body": "Rename variable x"},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["body"] == "Rename variable x"
