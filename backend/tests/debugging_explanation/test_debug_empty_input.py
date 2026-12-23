"""Test debugging endpoint rejects empty code and empty error_message."""


def test_debug_empty_input_400(auth_client):
    client, _ = auth_client("developer")
    resp = client.post("/api/v1/debugging/diagnose/", {"code": "", "error_message": ""}, format="json")
    assert resp.status_code == 400
