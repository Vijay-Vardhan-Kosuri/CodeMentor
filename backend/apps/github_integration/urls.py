"""GitHub OAuth & REST API client, repository browsing, commit/PR inspection, and import."""
import base64
import hashlib
import os
from urllib.parse import urlencode

import httpx
from django.conf import settings
from django.urls import path
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai_engine.llm_client import (
    AIProviderCallError,
    AIProviderNotConfiguredError,
    AIProviderQuotaError,
    execute_ai_task,
)
from apps.audit_logs.services import log_audit_event
from apps.github_integration.models import GitHubConnection, GitHubRepository
from apps.notifications.services import create_notification
from apps.permissions.drf_permissions import HasRBACPermission
from apps.projects.models import SUPPORTED_LANGUAGES, Project, ProjectFile

GITHUB_API_BASE = "https://api.github.com"


def _github_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _get_user_github_token(user) -> tuple[GitHubConnection | None, str]:
    conn = GitHubConnection.objects.filter(user=user, is_valid=True).first()
    if not conn:
        return None, ""
    return conn, conn.get_token()


def _handle_github_response(resp: httpx.Response, conn: GitHubConnection | None = None):
    if resp.status_code in (401, 403):
        if conn:
            conn.is_valid = False
            conn.save(update_fields=["is_valid"])
        return Response(
            {"code": "github_auth_invalid", "detail": "GitHub authorization is invalid or revoked."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    if resp.status_code >= 400:
        return Response(
            {"detail": f"GitHub API error ({resp.status_code}): {resp.text[:300]}"},
            status=status.HTTP_502_BAD_GATEWAY,
        )
    return None


class GitHubStatusView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "github.connect"

    def get(self, request):
        conn = GitHubConnection.objects.filter(user=request.user).first()
        oauth_configured = bool(getattr(settings, "GITHUB_CLIENT_ID", ""))
        oauth_url = ""
        if oauth_configured:
            params = urlencode(
                {
                    "client_id": settings.GITHUB_CLIENT_ID,
                    "redirect_uri": settings.GITHUB_REDIRECT_URI,
                    "scope": "repo read:user",
                }
            )
            oauth_url = f"https://github.com/login/oauth/authorize?{params}"

        return Response(
            {
                "connected": bool(conn and conn.is_valid),
                "github_username": conn.github_username if conn else None,
                "scopes": conn.scopes if conn else None,
                "connected_at": conn.connected_at if conn else None,
                "oauth_configured": oauth_configured,
                "oauth_authorize_url": oauth_url,
            }
        )


class GitHubConnectView(APIView):
    """Connect GitHub via OAuth code exchange or an authorized GitHub token."""

    permission_classes = [HasRBACPermission]
    required_permission = "github.connect"

    def post(self, request):
        code = request.data.get("code", "").strip()
        personal_token = request.data.get("access_token", "").strip()

        token = personal_token
        scopes = "repo,read:user"

        if code and not token:
            client_id = getattr(settings, "GITHUB_CLIENT_ID", "")
            client_secret = getattr(settings, "GITHUB_CLIENT_SECRET", "")
            if not client_id or not client_secret:
                return Response(
                    {"detail": "GitHub OAuth client credentials are not configured on the server."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            with httpx.Client(timeout=15.0) as client:
                token_resp = client.post(
                    "https://github.com/login/oauth/access_token",
                    headers={"Accept": "application/json"},
                    json={
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "code": code,
                        "redirect_uri": settings.GITHUB_REDIRECT_URI,
                    },
                )
                token_data = token_resp.json()
                token = token_data.get("access_token", "")
                scopes = token_data.get("scope", scopes)
                if not token:
                    return Response(
                        {"detail": token_data.get("error_description", "OAuth code exchange failed.")},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

        if not token:
            return Response(
                {"detail": "Provide a GitHub OAuth code or personal access token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with httpx.Client(timeout=15.0) as client:
            user_resp = client.get(f"{GITHUB_API_BASE}/user", headers=_github_headers(token))
        if user_resp.status_code != 200:
            return Response(
                {"detail": "Failed to verify GitHub token with GitHub API."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        gh_user = user_resp.json()
        conn, _ = GitHubConnection.objects.update_or_create(
            user=request.user,
            defaults={
                "github_user_id": str(gh_user.get("id", "")),
                "github_username": gh_user.get("login", "unknown"),
                "scopes": scopes,
                "is_valid": True,
                "access_token_encrypted": "",
            },
        )
        conn.set_token(token)
        conn.save()
        create_notification(
            user=request.user,
            title="GitHub account connected",
            message=f"Connected GitHub user @{conn.github_username}.",
            category="github",
            link="/github",
        )
        log_audit_event(
            actor=request.user,
            action="github.connected",
            resource_type="github_connection",
            resource_id=str(conn.id),
            metadata={"github_username": conn.github_username},
        )
        return Response({"connected": True, "github_username": conn.github_username})

    def delete(self, request):
        GitHubConnection.objects.filter(user=request.user).delete()
        return Response({"connected": False})


class GitHubReposListView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "github.connect"

    def get(self, request):
        conn, token = _get_user_github_token(request.user)
        if not token:
            return Response(
                {"detail": "No active GitHub connection found."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(
                f"{GITHUB_API_BASE}/user/repos",
                headers=_github_headers(token),
                params={"sort": "updated", "per_page": 50},
            )
        err = _handle_github_response(resp, conn)
        if err:
            return err
        repos = [
            {
                "id": r["id"],
                "full_name": r["full_name"],
                "name": r["name"],
                "private": r["private"],
                "default_branch": r.get("default_branch", "main"),
                "language": r.get("language") or "",
                "description": r.get("description") or "",
                "html_url": r.get("html_url") or "",
                "updated_at": r.get("updated_at"),
            }
            for r in resp.json()
        ]
        return Response({"results": repos})


class GitHubRepoFilesView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "github.analyze"

    def get(self, request, owner, repo):
        conn, token = _get_user_github_token(request.user)
        if not token:
            return Response({"detail": "No active GitHub connection."}, status=status.HTTP_400_BAD_REQUEST)
        branch = request.query_params.get("branch", "main")
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{branch}",
                headers=_github_headers(token),
                params={"recursive": "1"},
            )
        err = _handle_github_response(resp, conn)
        if err:
            return err
        tree = [
            {"path": item["path"], "size": item.get("size", 0)}
            for item in resp.json().get("tree", [])
            if item.get("type") == "blob"
        ][:300]
        return Response({"repository": f"{owner}/{repo}", "branch": branch, "files": tree})


class GitHubRepoImportView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "github.analyze"

    def post(self, request, owner, repo):
        conn, token = _get_user_github_token(request.user)
        if not token:
            return Response({"detail": "No active GitHub connection."}, status=status.HTTP_400_BAD_REQUEST)
        branch = request.data.get("branch", "main")
        paths = request.data.get("paths", [])
        if not paths:
            return Response({"detail": "Select at least one file path to import."}, status=status.HTTP_400_BAD_REQUEST)

        project = Project.objects.create(
            name=f"{owner}/{repo}",
            description=f"Imported from GitHub ({owner}/{repo}@{branch})",
            owner=request.user,
            source_type="github",
            github_repo_full_name=f"{owner}/{repo}",
        )
        imported = []
        with httpx.Client(timeout=20.0) as client:
            for file_path in paths[:25]:
                resp = client.get(
                    f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{file_path}",
                    headers=_github_headers(token),
                    params={"ref": branch},
                )
                if resp.status_code != 200:
                    continue
                payload = resp.json()
                encoded = payload.get("content", "")
                if not encoded:
                    continue
                content = base64.b64decode(encoded).decode("utf-8", errors="replace")
                _, ext = os.path.splitext(file_path.lower())
                language = SUPPORTED_LANGUAGES.get(ext, "plaintext")
                pf = ProjectFile.objects.create(
                    project=project,
                    file_name=os.path.basename(file_path),
                    relative_path=file_path,
                    language=language,
                    content=content,
                    size_bytes=len(content.encode("utf-8")),
                    line_count=len(content.splitlines()) or 1,
                    sha256_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                )
                imported.append({"id": str(pf.id), "relative_path": pf.relative_path, "language": pf.language})

        if imported:
            project.primary_language = imported[0]["language"]
            project.save(update_fields=["primary_language"])
        GitHubRepository.objects.update_or_create(
            user=request.user,
            full_name=f"{owner}/{repo}",
            defaults={
                "default_branch": branch,
                "linked_project": project,
                "last_synced_at": timezone.now(),
            },
        )
        return Response(
            {"project_id": str(project.id), "imported_count": len(imported), "files": imported},
            status=status.HTTP_201_CREATED,
        )


class GitHubCommitsAndPRsView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "github.analyze"

    def get(self, request, owner, repo):
        conn, token = _get_user_github_token(request.user)
        if not token:
            return Response({"detail": "No active GitHub connection."}, status=status.HTTP_400_BAD_REQUEST)
        with httpx.Client(timeout=20.0) as client:
            commits_resp = client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits",
                headers=_github_headers(token),
                params={"per_page": 15},
            )
            err = _handle_github_response(commits_resp, conn)
            if err:
                return err
            prs_resp = client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls",
                headers=_github_headers(token),
                params={"state": "open", "per_page": 15},
            )
        commits = [
            {
                "sha": c["sha"][:7],
                "full_sha": c["sha"],
                "message": c["commit"]["message"],
                "author": c["commit"]["author"]["name"],
                "date": c["commit"]["author"]["date"],
            }
            for c in commits_resp.json()
        ]
        pulls = []
        if prs_resp.status_code == 200:
            pulls = [
                {
                    "number": pr["number"],
                    "title": pr["title"],
                    "state": pr["state"],
                    "author": pr["user"]["login"],
                    "created_at": pr["created_at"],
                }
                for pr in prs_resp.json()
            ]
        return Response({"commits": commits, "pull_requests": pulls})


class GitHubReviewPRView(APIView):
    permission_classes = [HasRBACPermission]
    required_permission = "github.analyze"

    def post(self, request, owner, repo, pr_number):
        conn, token = _get_user_github_token(request.user)
        if not token:
            return Response({"detail": "No active GitHub connection."}, status=status.HTTP_400_BAD_REQUEST)
        with httpx.Client(timeout=20.0) as client:
            files_resp = client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls/{pr_number}/files",
                headers=_github_headers(token),
            )
        err = _handle_github_response(files_resp, conn)
        if err:
            return err
        patches = "\n\n".join(
            f"File: {f['filename']}\n{f.get('patch', '')}" for f in files_resp.json()[:10]
        )
        try:
            ai_resp = execute_ai_task(
                user=request.user,
                task_type="code_review",
                variables={
                    "language": "diff",
                    "title": f"{owner}/{repo} PR #{pr_number}",
                    "code": patches[:15000],
                },
            )
        except AIProviderNotConfiguredError as exc:
            return Response({"code": "ai_provider_not_configured", "detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderQuotaError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except AIProviderCallError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(
            {
                "repository": f"{owner}/{repo}",
                "pr_number": pr_number,
                "review": ai_resp["result"],
            }
        )


urlpatterns = [
    path("status/", GitHubStatusView.as_view(), name="github-status"),
    path("connect/", GitHubConnectView.as_view(), name="github-connect"),
    path("repos/", GitHubReposListView.as_view(), name="github-repos"),
    path("repos/<str:owner>/<str:repo>/files/", GitHubRepoFilesView.as_view(), name="github-repo-files"),
    path("repos/<str:owner>/<str:repo>/import/", GitHubRepoImportView.as_view(), name="github-repo-import"),
    path("repos/<str:owner>/<str:repo>/activity/", GitHubCommitsAndPRsView.as_view(), name="github-repo-activity"),
    path("repos/<str:owner>/<str:repo>/pulls/<int:pr_number>/review/", GitHubReviewPRView.as_view(), name="github-pr-review"),
]
