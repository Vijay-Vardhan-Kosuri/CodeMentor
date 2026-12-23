"""Test static analyzer detects mutable default arguments."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_detects_mutable_default_arg():
    code = "def append_item(val, items=[]):\n    items.append(val)\n    return items\n"
    findings = run_static_analysis(code, "utils.py", "python")
    assert any("Mutable default argument" in f["title"] for f in findings)
