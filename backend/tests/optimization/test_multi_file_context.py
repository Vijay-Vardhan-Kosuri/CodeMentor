"""Test multi-file context builder enforces token budget."""
from apps.ai_engine.context import build_multi_file_context, count_tokens


def test_multi_file_context_budget():
    files = [
        {"path": f"file_{i}.py", "content": "\n".join(f"x_{j} = {j}" for j in range(100))}
        for i in range(10)
    ]
    ctx = build_multi_file_context(files, max_total_tokens=600)
    assert count_tokens(ctx) <= 700
    assert "FILE: file_0.py" in ctx
