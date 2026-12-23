"""Test static analyzer detects duplicated code blocks."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_detects_duplicate_code():
    block = "a = 100 + 200\nb = a * 300 + 400\nc = b - 500 + 600\nd = c / 2 + 700\n"
    code = block + "\n# spacer\n" + block
    findings = run_static_analysis(code, "dup.py", "python")
    assert any(f["category"] == "duplication" for f in findings)
