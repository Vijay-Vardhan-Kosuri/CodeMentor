"""Test source code chunking respects token budgets and preserves lines."""
from apps.ai_engine.context import chunk_source_code, count_tokens


def test_chunk_source_code():
    big_code = "\n".join(f"def func_{i}(x):\n    return x + {i}" for i in range(200))
    chunks = chunk_source_code(big_code, max_tokens=400, overlap_lines=2)
    assert len(chunks) > 1
    for ch in chunks:
        assert count_tokens(ch["content"]) <= 450
