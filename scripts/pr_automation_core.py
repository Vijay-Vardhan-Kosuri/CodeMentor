"""Shared Git & GitHub Pull Request automation engine for Developer 1 and Developer 2."""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from pr_plan import get_prs_for_developer

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run_git(
    args: list[str],
    *,
    env: dict[str, str] | None = None,
    token: str | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    cmd = ["git"]
    if token:
        basic = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
        cmd.extend(["-c", f"http.extraheader=AUTHORIZATION: basic {basic}"])
    cmd.extend(args)

    merged_env = os.environ.copy()
    merged_env["GIT_TERMINAL_PROMPT"] = "0"
    if env:
        merged_env.update(env)

    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=merged_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"Git command failed: git {' '.join(args)}\n"
            f"STDOUT: {proc.stdout.strip()}\n"
            f"STDERR: {proc.stderr.strip()}"
        )
    return proc


def _detect_github_repo(explicit_repo: str | None) -> str:
    if explicit_repo:
        return explicit_repo.strip()
    proc = _run_git(["remote", "get-url", "origin"], check=False)
    url = proc.stdout.strip()
    if not url:
        raise RuntimeError(
            "No git remote 'origin' configured. Run:\n"
            "  git remote add origin https://github.com/<owner>/<repo>.git\n"
            "or pass --repo <owner>/<repo>."
        )
    # Match https://github.com/owner/repo(.git) or git@github.com:owner/repo(.git)
    m = re.search(r"github\.com[:/]([^/]+/[^/\s]+?)(?:\.git)?$", url)
    if not m:
        raise RuntimeError(f"Could not parse GitHub owner/repo from origin URL: {url}")
    return m.group(1)


def _github_request(
    method: str,
    path: str,
    token: str,
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    url = f"https://api.github.com{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "CodeMentor-AI-PR-Automation/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            body = {"message": raw}
        return exc.code, body


def _ensure_base_branch_ready(base_branch: str, *, push: bool, token: str | None) -> None:
    check_head = _run_git(["rev-parse", "--verify", base_branch], check=False)
    if check_head.returncode != 0:
        raise RuntimeError(
            f"Base branch '{base_branch}' has no commits yet.\n"
            f"Make an initial commit and push '{base_branch}' first:\n"
            f"  git add .\n"
            f"  git commit -m \"chore: initial CodeMentor AI commit\"\n"
            f"  git push -u origin {base_branch}"
        )
    _run_git(["checkout", base_branch])
    if push and token:
        _run_git(["pull", "--ff-only", "origin", base_branch], token=token, check=False)


def _format_pr_body(pr: dict[str, Any], dev_name: str) -> str:
    tasks_md = "\n".join(f"- [x] {t}" for t in pr["tasks"])
    return (
        f"## {pr['title']}\n\n"
        f"**Phase:** {pr['phase']}\n"
        f"**Developer:** {dev_name}\n"
        f"**Commit:** `{pr['commit_message']}`\n\n"
        f"### Tasks\n{tasks_md}\n"
    )


def _wait_for_pr_checks(repo: str, head_sha: str, token: str, timeout_s: int = 300) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        code, data = _github_request(
            "GET", f"/repos/{repo}/commits/{head_sha}/check-runs", token
        )
        if code != 200:
            return
        runs = data.get("check_runs", [])
        if runs and all(r.get("status") == "completed" for r in runs):
            return
        time.sleep(5)


def process_pr(
    pr: dict[str, Any],
    *,
    dev_name: str,
    dev_email: str,
    token: str | None,
    repo: str | None,
    base_branch: str,
    push: bool,
    merge: bool,
    allow_empty: bool,
    no_wait: bool,
    merge_method: str,
    dry_run: bool,
) -> None:
    branch = pr["branch"]
    commit_msg = pr["commit_message"]
    body = _format_pr_body(pr, dev_name)
    full_commit_msg = f"{commit_msg}\n\n{pr['phase']}\n" + "\n".join(
        f"- {t}" for t in pr["tasks"]
    )

    print(f"\n==> [{pr['number']:03d}] {pr['title']} ({branch})")
    if dry_run:
        print(f"    [DRY-RUN] Would create branch '{branch}' from '{base_branch}' and commit '{commit_msg}'")
        return

    _run_git(["checkout", base_branch])
    _run_git(["checkout", "-B", branch])

    git_env = {
        "GIT_AUTHOR_NAME": dev_name,
        "GIT_AUTHOR_EMAIL": dev_email,
        "GIT_COMMITTER_NAME": dev_name,
        "GIT_COMMITTER_EMAIL": dev_email,
    }

    commit_args = ["commit", "-m", full_commit_msg]
    if allow_empty:
        commit_args.append("--allow-empty")

    try:
        _run_git(commit_args, env=git_env)
    except RuntimeError as exc:
        if "nothing to commit" in str(exc).lower() and not allow_empty:
            raise RuntimeError(
                f"No staged changes for {branch}. Re-run with --allow-empty."
            ) from exc
        raise

    if not push:
        print(f"    Committed locally on branch '{branch}' (use --push to push & open PR).")
        _run_git(["checkout", base_branch])
        return

    if not token or not repo:
        raise RuntimeError("GitHub token and repository are required when --push is enabled.")

    _run_git(["push", "-u", "origin", branch, "--force-with-lease"], token=token)
    print(f"    Pushed branch '{branch}' to origin.")

    status_code, pr_resp = _github_request(
        "POST",
        f"/repos/{repo}/pulls",
        token,
        {
            "title": pr["title"],
            "head": branch,
            "base": base_branch,
            "body": body,
        },
    )

    if status_code == 422:
        owner = repo.split("/")[0]
        q = urllib.parse.urlencode({"head": f"{owner}:{branch}", "state": "open"})
        _, existing = _github_request("GET", f"/repos/{repo}/pulls?{q}", token)
        if isinstance(existing, list) and existing:
            pr_resp = existing[0]
            status_code = 200
        else:
            raise RuntimeError(f"Failed to create PR #{pr['number']}: {pr_resp}")
    elif status_code not in (200, 201):
        raise RuntimeError(f"GitHub PR creation failed ({status_code}): {pr_resp}")

    pr_number = pr_resp["number"]
    pr_url = pr_resp.get("html_url", "")
    head_sha = pr_resp.get("head", {}).get("sha", "")
    print(f"    Opened PR #{pr_number}: {pr_url}")

    if merge:
        if not no_wait and head_sha:
            print("    Waiting for GitHub check runs...")
            _wait_for_pr_checks(repo, head_sha, token)

        m_code, m_resp = _github_request(
            "PUT",
            f"/repos/{repo}/pulls/{pr_number}/merge",
            token,
            {
                "commit_title": f"{pr['title']} (#{pr_number})",
                "merge_method": merge_method,
            },
        )
        if m_code not in (200, 201):
            raise RuntimeError(f"Failed to merge PR #{pr_number} ({m_code}): {m_resp}")
        print(f"    Merged PR #{pr_number} into '{base_branch}' via {merge_method}.")

        _run_git(["checkout", base_branch])
        _run_git(["pull", "--ff-only", "origin", base_branch], token=token, check=False)
    else:
        _run_git(["checkout", base_branch])


def run_cli(
    *,
    dev_id: str,
    git_name_env: str,
    git_email_env: str,
    token_env: str,
    default_git_name: str = "",
    default_git_email: str = "",
) -> int:
    parser = argparse.ArgumentParser(
        description=f"CodeMentor AI PR Automation for {dev_id.upper()}"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    list_p = sub.add_parser("list", help="List PRs assigned to this developer")
    list_p.add_argument("--all-prs", action="store_true", help="Include all 120 PRs")
    list_p.add_argument("--phase", type=str, default="", help="Filter by phase substring")

    def _add_exec_flags(p: argparse.ArgumentParser) -> None:
        p.add_argument("--push", action="store_true", help="Push branch and open GitHub PR")
        p.add_argument("--merge", action="store_true", help="Merge opened PR into base branch")
        p.add_argument("--allow-empty", action="store_true", help="Allow empty commits")
        p.add_argument("--no-wait", action="store_true", help="Merge immediately without waiting for checks")
        p.add_argument("--base", default="main", help="Base branch (default: main)")
        p.add_argument("--repo", default="", help="GitHub repository (owner/repo)")
        p.add_argument("--merge-method", choices=["merge", "squash", "rebase"], default="merge")
        p.add_argument("--all-prs", action="store_true", help="Run all 120 PRs instead of developer slice")
        p.add_argument("--dry-run", action="store_true", help="Print actions without modifying git or GitHub")

    one_p = sub.add_parser("run-one", help="Run a single PR by number")
    one_p.add_argument("pr_number", type=int, help="PR number (1..120)")
    _add_exec_flags(one_p)

    all_p = sub.add_parser("run-all", help="Run all PRs assigned to this developer")
    all_p.add_argument("--start", type=int, default=1, help="Start PR number")
    all_p.add_argument("--end", type=int, default=120, help="End PR number")
    _add_exec_flags(all_p)

    args = parser.parse_args()
    prs = get_prs_for_developer(dev_id, include_all=getattr(args, "all_prs", False))

    if args.command == "list":
        for pr in prs:
            if args.phase and args.phase.lower() not in pr["phase"].lower():
                continue
            print(f"[{pr['number']:03d}] {pr['branch']:38s} | {pr['title']}")
        print(f"\nTotal: {len(prs)} PR(s)")
        return 0

    dev_name = os.getenv(git_name_env, default_git_name).strip()
    dev_email = os.getenv(git_email_env, default_git_email).strip()
    token = os.getenv(token_env, "").strip() or os.getenv("GITHUB_TOKEN", "").strip()

    if not dev_name or not dev_email:
        print(
            f"Error: Set {git_name_env} and {git_email_env} environment variables before running.",
            file=sys.stderr,
        )
        return 1

    if args.push and not token and not args.dry_run:
        print(
            f"Error: Set {token_env} (or GITHUB_TOKEN) environment variable when using --push.",
            file=sys.stderr,
        )
        return 1

    repo = None
    if args.push and not args.dry_run:
        repo = _detect_github_repo(args.repo or None)

    if args.command == "run-one":
        selected = [p for p in prs if p["number"] == args.pr_number]
        if not selected:
            print(
                f"PR #{args.pr_number} is not assigned to {dev_id} (pass --all-prs to override).",
                file=sys.stderr,
            )
            return 1
    else:
        selected = [p for p in prs if args.start <= p["number"] <= args.end]

    if not args.dry_run:
        _ensure_base_branch_ready(args.base, push=args.push, token=token)

    print(
        f"Running {len(selected)} PR(s) as {dev_name} <{dev_email}> "
        f"(base={args.base}, push={args.push}, merge={args.merge}, no_wait={args.no_wait})"
    )

    for pr in selected:
        process_pr(
            pr,
            dev_name=dev_name,
            dev_email=dev_email,
            token=token,
            repo=repo,
            base_branch=args.base,
            push=args.push,
            merge=args.merge,
            allow_empty=args.allow_empty,
            no_wait=args.no_wait,
            merge_method=args.merge_method,
            dry_run=args.dry_run,
        )

    print(f"\nCompleted {len(selected)} PR(s) successfully.")
    return 0
