"""Test static analyzer detects unused local variables."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_detects_unused_variable():
    code = "def fn():\n    unused_x = 100\n    used_y = 200\n    return used_y\n"
    findings = run_static_analysis(code, "vars.py", "python")
    assert any("unused_x" in f["title"] for f in findings)
