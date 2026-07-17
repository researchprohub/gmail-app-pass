from __future__ import annotations

import json
import os
import base64
import hashlib
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

SALT = b"\x9f\x3c\xa1\x7b\xe4\x28\xd0\x56"
LICENSE_PATH = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "GmailSMTPForge", ".forge_license")
REGISTRY_KEY = r"SOFTWARE\GmailSMTPForge\License"


class LicenseStore:
    """Encrypted local license storage. Key derived from hardware_id — machine-bound."""

    def _derive_key(self, hardware_id: str) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(), length=32, salt=SALT, iterations=480000,
        )
        return base64.urlsafe_b64encode(kdf.derive(hardware_id.encode()))

    def save(self, license_data: dict, hardware_id: str):
        key = self._derive_key(hardware_id)
        fernet = Fernet(key)
        payload = json.dumps(license_data).encode()
        encrypted = fernet.encrypt(payload)

        os.makedirs(os.path.dirname(LICENSE_PATH), exist_ok=True)
        with open(LICENSE_PATH, "wb") as f:
            f.write(encrypted)

        try:
            import winreg
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as k:
                winreg.SetValueEx(k, "Data", 0, winreg.REG_BINARY, encrypted)
                winreg.SetValueEx(k, "Checksum", 0, winreg.REG_SZ, hashlib.sha256(encrypted).hexdigest())
        except Exception:
            pass

    def load(self, hardware_id: str) -> Optional[dict]:
        encrypted = None
        if os.path.exists(LICENSE_PATH):
            with open(LICENSE_PATH, "rb") as f:
                encrypted = f.read()
        else:
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as k:
                    encrypted, _ = winreg.QueryValueEx(k, "Data")
            except Exception:
                pass

        if not encrypted:
            return None

        try:
            key = self._derive_key(hardware_id)
            fernet = Fernet(key)
            decrypted = fernet.decrypt(encrypted)
            return json.loads(decrypted)
        except (InvalidToken, json.JSONDecodeError):
            return None

    def delete(self):
        if os.path.exists(LICENSE_PATH):
            os.remove(LICENSE_PATH)
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_ALL_ACCESS) as k:
                winreg.DeleteValue(k, "Data")
                winreg.DeleteValue(k, "Checksum")
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY)
        except Exception:
            pass