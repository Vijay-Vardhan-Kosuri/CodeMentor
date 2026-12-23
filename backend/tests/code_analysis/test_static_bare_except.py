"""Test static analyzer detects bare except clauses."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_detects_bare_except():
    code = "try:\n    x = 1 / 0\nexcept:\n    pass\n"
    findings = run_static_analysis(code, "calc.py", "python")
    assert any("Bare except" in f["title"] for f in findings)
