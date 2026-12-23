"""Test static analyzer detects unused imports."""
from apps.code_analysis.static_analyzer import run_static_analysis


def test_detects_unused_import():
    code = "import os\nimport sys\nprint(sys.version)\n"
    findings = run_static_analysis(code, "mod.py", "python")
    assert any("Unused import 'os'" in f["title"] for f in findings)
    assert not any("Unused import 'sys'" in f["title"] for f in findings)
