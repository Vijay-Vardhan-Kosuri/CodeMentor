"""Isolated sandboxed unit test execution engine."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from django.conf import settings
from django.urls import include, path
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit_logs.services import log_audit_event
from apps.notifications.services import create_notification
from apps.permissions.drf_permissions import HasRBACPermission, user_has_permission
from apps.test_execution.models import TestExecutionRun
from apps.test_generation.models import GeneratedTestSuite
from apps.usage_management.models import MonthlyUsage


class TestExecutionRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestExecutionRun
        fields = [
            "id",
            "suite",
            "framework",
            "status",
            "passed_count",
            "failed_count",
            "error_count",
            "duration_ms",
            "stdout",
            "stderr",
            "created_at",
        ]


def _parse_pytest_counts(output: str, returncode: int) -> tuple[int, int, int, str]:
    passed = failed = errors = 0
    m_pass = re.search(r"(\d+)\s+passed", output)
    m_fail = re.search(r"(\d+)\s+failed", output)
    m_err = re.search(r"(\d+)\s+error", output)
    if m_pass:
        passed = int(m_pass.group(1))
    if m_fail:
        failed = int(m_fail.group(1))
    if m_err:
        errors = int(m_err.group(1))
    if returncode == 0 and failed == 0 and errors == 0:
        run_status = "passed"
    elif errors > 0:
        run_status = "error"
    else:
        run_status = "failed"
    return passed, failed, errors, run_status


def execute_python_tests_isolated(
    source_code: str,
    test_code: str,
    source_file_name: str = "target_module.py",
    test_file_name: str = "test_target.py",
    framework: str = "pytest",
) -> dict:
    """
    Execute tests in an isolated temporary workspace with a clean minimal environment,
    strict timeout, and optional Docker container isolation.
    """
    sandbox_dir = tempfile.mkdtemp(prefix="cm_sandbox_")
    timeout = getattr(settings, "TEST_EXECUTION_TIMEOUT_SECONDS", 15)
    use_docker = getattr(settings, "TEST_EXECUTION_USE_DOCKER", False)
    start_ts = time.monotonic()

    try:
        src_path = os.path.join(sandbox_dir, os.path.basename(source_file_name))
        tst_path = os.path.join(sandbox_dir, os.path.basename(test_file_name))
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(source_code)
        with open(tst_path, "w", encoding="utf-8") as f:
            f.write(test_code)

        if use_docker:
            mem_mb = getattr(settings, "TEST_EXECUTION_MEMORY_MB", 256)
            cmd = [
                "docker", "run", "--rm",
                "--network", "none",
                "--memory", f"{mem_mb}m",
                "--cpus", "0.5",
                "-v", f"{sandbox_dir}:/workspace:ro",
                "-w", "/workspace",
                "python:3.12-slim",
                "python", "-m", "unittest" if framework == "unittest" else "pytest", "-v",
            ]
        else:
            if framework == "unittest":
                cmd = [sys.executable, "-I", "-m", "unittest", "discover", "-s", sandbox_dir, "-v"]
            else:
                cmd = [sys.executable, "-I", "-m", "pytest", tst_path, "-v", "--tb=short", "-o", "cache_dir=" + os.path.join(sandbox_dir, ".cache")]

        minimal_env = {
            "PATH": os.environ.get("PATH", ""),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
            "PYTHONPATH": sandbox_dir,
            "PYTHONDONTWRITEBYTECODE": "1",
        }

        proc = subprocess.run(
            cmd,
            cwd=sandbox_dir,
            env=minimal_env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        duration_ms = int((time.monotonic() - start_ts) * 1000)
        combined = proc.stdout + "\n" + proc.stderr
        if framework == "unittest":
            ran_m = re.search(r"Ran (\d+) test", combined)
            total = int(ran_m.group(1)) if ran_m else 0
            fail_m = re.search(r"failures=(\d+)", combined)
            err_m = re.search(r"errors=(\d+)", combined)
            failed = int(fail_m.group(1)) if fail_m else 0
            errors = int(err_m.group(1)) if err_m else 0
            passed = max(0, total - failed - errors)
            run_status = "passed" if proc.returncode == 0 else ("error" if errors else "failed")
        else:
            passed, failed, errors, run_status = _parse_pytest_counts(combined, proc.returncode)

        return {
            "status": run_status,
            "passed_count": passed,
            "failed_count": failed,
            "error_count": errors,
            "duration_ms": duration_ms,
            "stdout": proc.stdout[:10000],
            "stderr": proc.stderr[:5000],
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "passed_count": 0,
            "failed_count": 0,
            "error_count": 1,
            "duration_ms": timeout * 1000,
            "stdout": "",
            "stderr": f"Test execution timed out after {timeout} seconds.",
        }
    finally:
        shutil.rmtree(sandbox_dir, ignore_errors=True)


class TestExecutionRunViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TestExecutionRunSerializer
    permission_classes = [HasRBACPermission]
    required_permission = "analysis.view"

    def get_queryset(self):
        return TestExecutionRun.objects.filter(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="run")
    def run_tests(self, request):
        if not user_has_permission(request.user, "tests.execute"):
            return Response({"detail": "Missing permission: tests.execute"}, status=status.HTTP_403_FORBIDDEN)

        suite_id = request.data.get("suite_id")
        suite = None
        if suite_id:
            suite = GeneratedTestSuite.objects.filter(id=suite_id, user=request.user).first()
            if not suite:
                return Response({"detail": "Test suite not found."}, status=status.HTTP_404_NOT_FOUND)
            source_code = suite.source_code
            test_code = request.data.get("test_code") or suite.test_code
            framework = suite.framework
            test_file_name = suite.test_file_name
        else:
            source_code = request.data.get("source_code", "")
            test_code = request.data.get("test_code", "")
            framework = request.data.get("framework", "pytest")
            test_file_name = request.data.get("test_file_name", "test_submission.py")

        if not test_code.strip():
            return Response({"detail": "Test code is required."}, status=status.HTTP_400_BAD_REQUEST)
        if framework not in ("pytest", "unittest"):
            return Response(
                {
                    "detail": (
                        f"Local sandbox execution currently supports Python (pytest/unittest). "
                        f"Download the {framework} test file to run in its native toolchain."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = execute_python_tests_isolated(
            source_code=source_code,
            test_code=test_code,
            test_file_name=test_file_name,
            framework=framework,
        )
        run_obj = TestExecutionRun.objects.create(
            user=request.user,
            suite=suite,
            framework=framework,
            **result,
        )
        usage = MonthlyUsage.get_current(request.user)
        usage.tests_executed_count += 1
        usage.save(update_fields=["tests_executed_count", "updated_at"])

        create_notification(
            user=request.user,
            title=f"Test run {run_obj.status}",
            message=f"Passed: {run_obj.passed_count}, Failed: {run_obj.failed_count}, Errors: {run_obj.error_count}.",
            category="test_execution",
            link="/unit-tests",
        )
        log_audit_event(
            actor=request.user,
            action="test_execution.completed",
            resource_type="test_run",
            resource_id=str(run_obj.id),
            metadata={"status": run_obj.status, "passed": run_obj.passed_count, "failed": run_obj.failed_count},
        )
        return Response(TestExecutionRunSerializer(run_obj).data, status=status.HTTP_201_CREATED)


router = DefaultRouter()
router.register("", TestExecutionRunViewSet, basename="test-execution")
urlpatterns = [path("", include(router.urls))]
