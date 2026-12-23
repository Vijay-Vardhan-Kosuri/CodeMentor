"""AST & multi-language source code parser and complexity calculator."""
import ast
import re
from typing import Any

from django.urls import path
from radon.complexity import cc_visit
from radon.metrics import mi_visit
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.permissions.drf_permissions import HasRBACPermission


def parse_source_code(code: str, language: str = "python") -> dict[str, Any]:
    """Extract symbols, imports, LOC metrics, and cyclomatic complexity."""
    lines = code.splitlines()
    total_lines = len(lines)
    blank_lines = sum(1 for ln in lines if not ln.strip())

    if language == "python":
        functions = []
        classes = []
        imports = []
        syntax_errors = []
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(
                        {
                            "name": node.name,
                            "line": node.lineno,
                            "args": [a.arg for a in node.args.args],
                            "is_async": isinstance(node, ast.AsyncFunctionDef),
                        }
                    )
                elif isinstance(node, ast.ClassDef):
                    classes.append({"name": node.name, "line": node.lineno})
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    imports.append(node.module or "")
        except SyntaxError as exc:
            syntax_errors.append({"line": exc.lineno or 1, "message": exc.msg})

        complexity_blocks = []
        avg_complexity = 0.0
        maintainability_index = 100.0
        if not syntax_errors:
            try:
                blocks = cc_visit(code)
                complexity_blocks = [
                    {"name": b.name, "complexity": b.complexity, "line": b.lineno}
                    for b in blocks
                ]
                if blocks:
                    avg_complexity = round(
                        sum(b.complexity for b in blocks) / len(blocks), 2
                    )
                maintainability_index = round(mi_visit(code, multi=True), 2)
            except Exception:
                pass

        return {
            "language": language,
            "total_lines": total_lines,
            "blank_lines": blank_lines,
            "code_lines": total_lines - blank_lines,
            "functions": functions,
            "classes": classes,
            "imports": sorted(set(filter(None, imports))),
            "syntax_errors": syntax_errors,
            "complexity_blocks": complexity_blocks,
            "average_complexity": avg_complexity,
            "maintainability_index": maintainability_index,
        }

    # Multi-language regex-based structural extraction
    fn_matches = re.findall(
        r"(?:function\s+(\w+)|def\s+(\w+)|func\s+(\w+)|fn\s+(\w+)|(?:public|private|protected)\s+\w+\s+(\w+)\s*\()",
        code,
    )
    functions = [
        {"name": next(g for g in m if g), "line": 0}
        for m in fn_matches
        if any(m)
    ]
    class_matches = re.findall(r"\b(?:class|struct|interface)\s+(\w+)", code)
    classes = [{"name": name, "line": 0} for name in class_matches]
    import_matches = re.findall(r"(?:import|include|require|using)\s+[\"']?([\w./-]+)", code)

    return {
        "language": language,
        "total_lines": total_lines,
        "blank_lines": blank_lines,
        "code_lines": total_lines - blank_lines,
        "functions": functions,
        "classes": classes,
        "imports": sorted(set(import_matches)),
        "syntax_errors": [],
        "complexity_blocks": [],
        "average_complexity": 0.0,
        "maintainability_index": None,
    }


class ParseCodeView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "projects.view"

    def post(self, request):
        code = request.data.get("code", "")
        language = request.data.get("language", "python")
        if not isinstance(code, str) or not code.strip():
            return Response(
                {"detail": "Source code is required."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response(parse_source_code(code, language))


urlpatterns = [path("parse/", ParseCodeView.as_view(), name="code-parse")]
