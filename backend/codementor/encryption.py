"""Symmetric encryption utilities for sensitive tokens (GitHub OAuth, AI keys)."""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def _get_fernet() -> Fernet:
    """Derive a valid 32-byte Fernet key from FIELD_ENCRYPTION_KEY or SECRET_KEY."""
    configured = getattr(settings, "FIELD_ENCRYPTION_KEY", "") or ""
    if configured:
        try:
            return Fernet(configured.encode("utf-8"))
        except Exception:
            pass
    digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
    derived_key = base64.urlsafe_b64encode(digest)
    return Fernet(derived_key)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a plaintext secret string for database storage."""
    if not plaintext:
        return ""
    token = _get_fernet().encrypt(plaintext.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a stored secret string; returns empty string if invalid."""
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""
