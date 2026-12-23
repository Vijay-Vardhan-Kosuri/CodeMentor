"""Test static analyzer detects eval/exec usage."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_detects_eval_and_exec():
    code = "res = eval(user_input)\nexec('print(1)')\n"
    findings = run_static_analysis(code, "danger.py", "python")
    crit = [f for f in findings if f["severity"] == "critical"]
    assert len(crit) >= 2
