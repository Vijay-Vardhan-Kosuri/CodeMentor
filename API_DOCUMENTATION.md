# API Documentation

Base URL: `/api/v1/` (All endpoints require `Authorization: Bearer <access_token>` unless noted).

## Authentication (`/api/v1/auth/`)
- `POST /register/` — Register a new Developer account (`AllowAny`).
- `POST /login/` — Authenticate and obtain JWT access + refresh tokens (`AllowAny`).
- `POST /refresh/` — Rotate refresh token and issue new access token (`AllowAny`).
- `POST /logout/` — Blacklist refresh token.
- `POST /verify-email/` — Verify email with token.
- `POST /password-reset/` & `POST /password-reset/confirm/` — Password reset flow.
- `POST /change-password/` — Update authenticated user password.
- `POST /mfa/setup/`, `POST /mfa/enable/`, `POST /mfa/disable/` — TOTP MFA management.
- `GET /me/` — Current user profile, role, and permission codes.

## Projects & Uploads (`/api/v1/projects/`, `/api/v1/uploads/`, `/api/v1/parser/`)
- `GET/POST /projects/`, `GET/PATCH/DELETE /projects/{id}/`
- `GET /projects/{id}/files/`, `POST /projects/{id}/create-file/`, `POST /projects/{id}/create-folder/`
- `POST /projects/{id}/archive/`, `GET /projects/{id}/download/`
- `POST /uploads/files/`, `POST /uploads/zip/`
- `POST /parser/parse/`

## Code Intelligence (`/api/v1/analysis/`, `/api/v1/explanations/`, `/api/v1/debugging/`, `/api/v1/optimization/`)
- `POST /analysis/run/`, `GET /analysis/`, `POST /analysis/findings/{finding_id}/resolve/`
- `POST /explanations/explain/`, `GET /explanations/`
- `POST /debugging/diagnose/`, `POST /debugging/{id}/accept/`, `POST /debugging/{id}/reject/`
- `POST /optimization/optimize/`, `GET /optimization/`

## Unit Tests & Security (`/api/v1/test-generation/`, `/api/v1/test-execution/`, `/api/v1/security/`)
- `POST /test-generation/generate/`, `GET /test-generation/{id}/download/`
- `POST /test-execution/run/`, `GET /test-execution/`
- `POST /security/scan/`, `GET /security/`

## GitHub & Code Review (`/api/v1/github/`, `/api/v1/reviews/`)
- `GET /github/status/`, `POST/DELETE /github/connect/`, `GET /github/repos/`
- `GET /github/repos/{owner}/{repo}/files/`, `POST /github/repos/{owner}/{repo}/import/`
- `GET /github/repos/{owner}/{repo}/activity/`, `POST /github/repos/{owner}/{repo}/pulls/{pr_number}/review/`
- `GET/POST /reviews/`, `POST /reviews/{id}/run-ai-review/`, `POST /reviews/{id}/comments/`, `POST /reviews/{id}/approve/`, `POST /reviews/{id}/request-changes/`

## Administration, Analytics, Reports & Support
- `/users/`, `/roles/`, `/permissions/catalog/`, `/permissions/resource-grants/`
- `/organizations/`, `/teams/`, `/ai-providers/`, `/ai-engine/prompts/`, `/ai-engine/logs/`
- `/subscriptions/plans/`, `/subscriptions/my-subscription/`, `/usage/me/`
- `/notifications/`, `/analytics/dashboard/`, `/reports/{id}/export/json/`, `/reports/{id}/export/pdf/`, `/reports/compare/`
- `/audit-logs/`, `/settings/`, `/support/`
