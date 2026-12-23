"""Deterministic static code analyzer using Python AST, Radon complexity, and pattern checks."""
import ast
import hashlib
from typing import Any

from radon.complexity import cc_visit


def run_static_analysis(code: str, file_name: str = "snippet.py", language: str = "python") -> list[dict[str, Any]]:
    """Run real static checks on source code and return structured findings."""
    findings: list[dict[str, Any]] = []
    lines = code.splitlines()

    if language == "python":
        try:
            tree = ast.parse(code)
            assigned_names: dict[str, int] = {}
            used_names: set[str] = set()
            imported_names: dict[str, int] = {}

            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    if isinstance(node.ctx, ast.Store):
                        if not node.id.startswith("_"):
                            assigned_names.setdefault(node.id, node.lineno)
                    elif isinstance(node.ctx, (ast.Load, ast.Del)):
                        used_names.add(node.id)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        name = alias.asname or alias.name.split(".")[0]
                        imported_names.setdefault(name, node.lineno)
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        if alias.name != "*":
                            name = alias.asname or alias.name
                            imported_names.setdefault(name, node.lineno)
                elif isinstance(node, ast.ExceptHandler) and node.type is None:
                    findings.append(
                        {
                            "title": "Bare except clause detected",
                            "description": "Catching all exceptions with bare 'except:' hides KeyboardInterrupt and SystemExit.",
                            "file_name": file_name,
                            "line_number": node.lineno,
                            "severity": "medium",
                            "category": "bug_risk",
                            "explanation": "Bare except catches BaseException subclasses. Specify 'except Exception:' or a narrower exception type.",
                            "suggested_fix": "except Exception as exc:",
                            "confidence": 0.98,
                            "source": "static",
                        }
                    )
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for default in node.args.defaults:
                        if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                            findings.append(
                                {
                                    "title": f"Mutable default argument in '{node.name}'",
                                    "description": "Mutable default arguments are shared across all function calls.",
                                    "file_name": file_name,
                                    "line_number": node.lineno,
                                    "severity": "high",
                                    "category": "bug_risk",
                                    "explanation": "Use None as the default value and initialize the mutable container inside the function body.",
                                    "suggested_fix": f"def {node.name}(..., items=None):\n    items = items if items is not None else []",
                                    "confidence": 0.99,
                                    "source": "static",
                                }
                            )
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    if node.func.id in ("eval", "exec"):
                        findings.append(
                            {
                                "title": f"Dangerous dynamic execution '{node.func.id}()'",
                                "description": f"Using '{node.func.id}()' can lead to arbitrary code execution.",
                                "file_name": file_name,
                                "line_number": node.lineno,
                                "severity": "critical",
                                "category": "security",
                                "explanation": "Replace eval/exec with ast.literal_eval or structured dispatch.",
                                "suggested_fix": "ast.literal_eval(expr)",
                                "confidence": 0.95,
                                "source": "static",
                            }
                        )

            for name, lineno in imported_names.items():
                if name not in used_names:
                    findings.append(
                        {
                            "title": f"Unused import '{name}'",
                            "description": f"Imported symbol '{name}' is never referenced in {file_name}.",
                            "file_name": file_name,
                            "line_number": lineno,
                            "severity": "low",
                            "category": "code_smell",
                            "explanation": "Removing unused imports improves readability and startup time.",
                            "suggested_fix": f"Remove unused import '{name}'.",
                            "confidence": 0.9,
                            "source": "static",
                        }
                    )

            for name, lineno in assigned_names.items():
                if name not in used_names:
                    findings.append(
                        {
                            "title": f"Potentially unused variable '{name}'",
                            "description": f"Variable '{name}' is assigned at line {lineno} but never read.",
                            "file_name": file_name,
                            "line_number": lineno,
                            "severity": "low",
                            "category": "code_smell",
                            "explanation": "Remove dead assignments or prefix intentionally unused variables with '_'.",
                            "suggested_fix": f"_{name} = ...",
                            "confidence": 0.8,
                            "source": "static",
                        }
                    )

            for block in cc_visit(code):
                if block.complexity >= 10:
                    findings.append(
                        {
                            "title": f"High cyclomatic complexity in '{block.name}' ({block.complexity})",
                            "description": f"Function '{block.name}' has cyclomatic complexity {block.complexity}, making it hard to test.",
                            "file_name": file_name,
                            "line_number": block.lineno,
                            "severity": "medium" if block.complexity < 15 else "high",
                            "category": "maintainability",
                            "explanation": "Decompose complex branching into smaller single-purpose helper functions.",
                            "suggested_fix": "Extract nested conditionals into well-named helper functions.",
                            "confidence": 0.95,
                            "source": "static",
                        }
                    )
        except SyntaxError as exc:
            findings.append(
                {
                    "title": "Python syntax error",
                    "description": f"SyntaxError: {exc.msg}",
                    "file_name": file_name,
                    "line_number": exc.lineno or 1,
                    "severity": "critical",
                    "category": "syntax_error",
                    "explanation": "Fix the syntax error before executing or deploying this file.",
                    "suggested_fix": exc.text.strip() if exc.text else "",
                    "confidence": 1.0,
                    "source": "static",
                }
            )

    # Duplicate 4-line block detection across all languages
    window = 4
    seen_hashes: dict[str, int] = {}
    if len(lines) >= window * 2:
        for i in range(len(lines) - window + 1):
            block_text = "\n".join(ln.strip() for ln in lines[i : i + window] if ln.strip())
            if len(block_text) < 40:
                continue
            digest = hashlib.md5(block_text.encode("utf-8"), usedforsecurity=False).hexdigest()
            if digest in seen_hashes:
                findings.append(
                    {
                        "title": "Duplicated code block detected",
                        "description": f"Lines {i + 1}-{i + window} duplicate code starting at line {seen_hashes[digest]}.",
                        "file_name": file_name,
                        "line_number": i + 1,
                        "severity": "info",
                        "category": "duplication",
                        "explanation": "Extract repeated logic into a shared helper function.",
                        "suggested_fix": "Refactor repeated lines into a reusable function.",
                        "confidence": 0.85,
                        "source": "static",
                    }
                )
                break
            seen_hashes[digest] = i + 1

    return findings
