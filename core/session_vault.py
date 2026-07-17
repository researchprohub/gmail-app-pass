from __future__ import annotations

import json
import os
import time
import base64
import hashlib
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

SALT = b"\x4a\x1c\x9e\xb3\x77\x02\x5d\xf1"
VAULT_PATH = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "GmailSMTPForge", ".forge_sessions"
)


class SessionVault:
    """Encrypted, machine-bound record of which accounts have a warm (logged-in)
    browser session and where that session lives, so sessions can be reused
    later without re-authenticating.

    A session is 'warm' only if it has not expired; the engine still verifies
    by navigating to a Google page before trusting it (defends against stale
    cookies).
    """

    def __init__(self, hardware_id: str = ""):
        self._hw_id = hardware_id or self._default_hw_id()
        self._sessions: dict[str, dict] = {}
        self._load()

    @staticmethod
    def _default_hw_id() -> str:
        import platform
        return hashlib.sha256(platform.node().encode()).hexdigest()

    def _derive_key(self, hardware_id: str) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(), length=32, salt=SALT, iterations=480000,
        )
        return base64.urlsafe_b64encode(kdf.derive(hardware_id.encode()))

    def _load(self):
        if not os.path.exists(VAULT_PATH):
            return
        try:
            with open(VAULT_PATH, "rb") as f:
                encrypted = f.read()
            fernet = Fernet(self._derive_key(self._hw_id))
            data = json.loads(fernet.decrypt(encrypted))
            self._sessions = data.get("sessions", {})
        except (InvalidToken, json.JSONDecodeError, Exception):
            self._sessions = {}

    def _save(self):
        os.makedirs(os.path.dirname(VAULT_PATH), exist_ok=True)
        fernet = Fernet(self._derive_key(self._hw_id))
        payload = json.dumps({"sessions": self._sessions}).encode()
        with open(VAULT_PATH, "wb") as f:
            f.write(fernet.encrypt(payload))

    def _key(self, account) -> str:
        return account.email_hash

    def mark_logged_in(self, account, engine: str, locator: str,
                       expires_at: int = 0, extra: Optional[dict] = None):
        self._sessions[self._key(account)] = {
            "email": account.email,
            "engine": engine,
            "locator": locator,            # local profile dir or remote container_id
            "logged_in": True,
            "expires_at": expires_at,      # 0 = no expiry
            "last_used": int(time.time()),
            "extra": extra or {},
        }
        self._save()

    def invalidate(self, account):
        k = self._key(account)
        if k in self._sessions:
            del self._sessions[k]
            self._save()

    def is_warm(self, account) -> bool:
        rec = self._sessions.get(self._key(account))
        if not rec or not rec.get("logged_in"):
            return False
        exp = rec.get("expires_at", 0)
        if exp and time.time() > exp:
            return False
        return True

    def get(self, account) -> Optional[dict]:
        return self._sessions.get(self._key(account))

    def all(self) -> dict:
        return dict(self._sessions)
