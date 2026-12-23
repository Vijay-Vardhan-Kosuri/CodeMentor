# Security Policy & Architecture

## Controls Implemented
- **Authentication**: JWT Bearer tokens (`SimpleJWT`) with refresh token rotation and blacklisting on logout; optional TOTP MFA (`pyotp`).
- **Encryption at Rest**: AI provider API keys, MFA secrets, and GitHub OAuth tokens are encrypted using Fernet (`codementor/encryption.py`) and never returned in API payloads.
- **Upload & ZIP Safeguards**: File extension whitelist, per-file size caps, encoding detection (`chardet`), Zip-Slip path traversal rejection, and extracted size/file-count limits.
- **Isolated Test Execution**: Uploaded code is never executed inside the Django process; tests run in isolated temporary directories with minimal environments, strict timeouts, and optional `--network none` Docker containers.
- **Immutable Audit Logs**: `AuditLog.save()` and `AuditLog.delete()` raise `PermissionDenied` on any modification attempt.
