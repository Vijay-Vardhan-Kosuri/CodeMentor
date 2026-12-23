"""Test static analyzer detects high cyclomatic complexity via radon."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_detects_high_complexity():
    branches = "\n".join(f"    elif x == {i}:\n        return {i}" for i in range(1, 14))
    code = f"def big_switch(x):\n    if x == 0:\n        return 0\n{branches}\n    return -1\n"
    findings = run_static_analysis(code, "complex.py", "python")
    assert any("High cyclomatic complexity" in f["title"] for f in findings)
