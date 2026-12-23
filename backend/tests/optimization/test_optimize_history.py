"""Test optimization history lists only the requesting user's results."""
from apps.optimization.models import OptimizationResult


def test_optimization_history_isolation(auth_client, make_user):
    c1, u1 = auth_client("developer", email="o1@test.local", username="o1")
    u2 = make_user("o2@test.local", "o2")
    OptimizationResult.objects.create(user=u1, original_code="a=1", optimized_code="a=1")
    OptimizationResult.objects.create(user=u2, original_code="b=2", optimized_code="b=2")

    resp = c1.get("/api/v1/optimization/")
    assert resp.status_code == 200
    assert resp.data["count"] == 1
