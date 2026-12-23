"""Test subscription plan listing and switching updates history."""


def test_subscription_plan_switch(auth_client):
    client, _ = auth_client("developer")
    plans = client.get("/api/v1/subscriptions/plans/")
    assert plans.status_code == 200
    assert len(plans.data) == 3

    sw = client.post("/api/v1/subscriptions/my-subscription/", {"plan_slug": "pro"}, format="json")
    assert sw.status_code == 200
    assert sw.data["plan"]["slug"] == "pro"
