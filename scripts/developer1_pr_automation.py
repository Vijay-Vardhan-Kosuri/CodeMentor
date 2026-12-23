#!/usr/bin/env python
"""Developer 1 PR automation CLI for CodeMentor AI (odd PRs 001..119 by default)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pr_automation_core import run_cli


if __name__ == "__main__":
    raise SystemExit(
        run_cli(
            dev_id="dev1",
            git_name_env="DEV1_GIT_NAME",
            git_email_env="DEV1_GIT_EMAIL",
            token_env="DEVELOPER_1_GITHUB_TOKEN",
            default_git_name="Vijay-Vardhan-Kosuri",
            default_git_email="vijayvardhan678@gmail.com",
        )
    )
