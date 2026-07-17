from __future__ import annotations

import time

try:
    import pyotp
    _PYOTP_AVAILABLE = True
except ImportError:
    _PYOTP_AVAILABLE = False


def normalize_secret(secret: str) -> str:
    """TOTP secrets are base32; uppercase and strip spaces/dashes."""
    return secret.strip().upper().replace(" ", "").replace("-", "")


def current_code(secret: str) -> str | None:
    if not _PYOTP_AVAILABLE or not secret:
        return None
    try:
        return pyotp.TOTP(normalize_secret(secret)).now()
    except Exception:
        return None


def seconds_remaining(period: int = 30) -> int:
    return period - (int(time.time()) % period)


def is_available() -> bool:
    return _PYOTP_AVAILABLE
