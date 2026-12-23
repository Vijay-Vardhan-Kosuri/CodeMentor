#!/usr/bin/env python
"""Developer 2 PR automation CLI for CodeMentor AI (even PRs 002..120 by default)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pr_automation_core import run_cli


if __name__ == "__main__":
    raise SystemExit(
        run_cli(
            dev_id="dev2",
            git_name_env="DEV2_GIT_NAME",
            git_email_env="DEV2_GIT_EMAIL",
            token_env="DEVELOPER_2_GITHUB_TOKEN",
        )
    )
