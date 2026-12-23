"""Test static analyzer reports Python syntax errors cleanly."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_reports_syntax_error():
    code = "def broken(\n    return 1\n"
    findings = run_static_analysis(code, "broken.py", "python")
    assert any(f["category"] == "syntax_error" and f["severity"] == "critical" for f in findings)
