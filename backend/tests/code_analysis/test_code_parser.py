"""Test multi-language code parser endpoint."""


def test_code_parser_python_and_ts(auth_client):
    client, _ = auth_client("developer")
    py = client.post(
        "/api/v1/parser/parse/",
        {"code": "class Foo:\n    def bar(self, a):\n        return a\n", "language": "python"},
        format="json",
    )
    assert py.status_code == 200
    assert py.data["classes"][0]["name"] == "Foo"
    assert py.data["functions"][0]["name"] == "bar"

    ts = client.post(
        "/api/v1/parser/parse/",
        {"code": "import x from 'y';\nexport class Service {}\nfunction run() {}", "language": "typescript"},
        format="json",
    )
    assert ts.status_code == 200
    assert any(c["name"] == "Service" for c in ts.data["classes"])
