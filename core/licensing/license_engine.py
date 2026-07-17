from __future__ import annotations

import json
import time
import hashlib
import platform
from typing import Optional

import requests

from constants import APP_VERSION, APP_DOMAIN
from core.licensing.hardware_fingerprint import HardwareFingerprint
from core.licensing.license_store import LicenseStore
from core.licensing.anti_tamper import AntiTamperGuard

VALIDATION_SERVER = f"https://api.{APP_DOMAIN}/v1/license"
OFFLINE_GRACE_DAYS = 7
HEARTBEAT_INTERVAL = 86400  # 24 hours

FEATURE_GATES = {
    "starter":    ["basic_export", "manual_2fa", "basic_profile", "app_password_25", "smtp_test"],
    "pro":        ["csv_txt_export", "totp_2fa", "sms_2fa", "full_profile", "app_password_150", "2_devices", "priority_queue"],
    "agency":     ["json_export", "all_2fa", "proxy_manager", "team_seats_3", "app_password_500"],
    "enterprise": ["api_export", "webhooks", "unlimited_accounts", "team_seats_10", "priority_support", "dedicated_slack"],
    "ltd":        ["json_export", "all_2fa", "proxy_manager", "team_seats_3", "app_password_500"],
}

ACCOUNT_LIMITS = {
    "starter": 25, "pro": 150, "agency": 500, "enterprise": 999999, "ltd": 500,
}


class LicenseEngine:

    def __init__(self):
        self._hw_fp = HardwareFingerprint()
        self._store = LicenseStore()
        self._guard = AntiTamperGuard()
        self._cached_license: Optional[dict] = None
        self._last_online_validation = 0

    def activate(self, license_key: str, email: str) -> dict:
        if not self._validate_format(license_key):
            raise LicenseError("INVALID_FORMAT", "License key format is invalid.")

        self._guard.verify_binary_integrity()
        hw_id = self._hw_fp.generate()

        try:
            response = requests.post(
                f"{VALIDATION_SERVER}/activate",
                json={
                    "license_key": license_key,
                    "email": email,
                    "hardware_id": hw_id,
                    "machine_name": platform.node(),
                    "os_info": platform.platform(),
                    "app_version": APP_VERSION,
                    "activation_time": int(time.time()),
                },
                headers={"X-Product": "GMAILSMTPFORGE"},
                timeout=15,
            )
        except requests.RequestException:
            raise LicenseError("SERVER_ERROR", "Cannot reach licensing server.")

        data = response.json()
        if response.status_code == 200:
            data["hardware_id"] = hw_id
            data["last_online"] = int(time.time())
            # cloak license may be nested or at top-level of the response
            cloak = data.get("cloak_license") or (
                data.get("license_data", {}) or {}
            ).get("cloak_license")
            if cloak:
                data["cloak_license"] = cloak
            self._store.save(data, hw_id)
            self._cached_license = data
            self._last_online_validation = time.time()
            return {
                "status": "ACTIVATED",
                "tier": data.get("tier", "starter"),
                "expiry": data.get("expiry", 0),
                "seats": data.get("seats", 1),
                "devices_used": data.get("devices_used", 1),
                "devices_allowed": data.get("devices_allowed", 1),
                "cloak_license": data.get("cloak_license", ""),
            }
        elif response.status_code == 409:
            raise LicenseError("DEVICE_LIMIT", "Maximum devices reached.")
        elif response.status_code == 402:
            raise LicenseError("EXPIRED", "License has expired.")
        elif response.status_code == 403:
            raise LicenseError("INVALID_KEY", "License key not found.")
        elif response.status_code == 423:
            raise LicenseError("BANNED", "License has been revoked.")
        else:
            raise LicenseError("SERVER_ERROR", f"Server error: {response.status_code}")

    def validate_startup(self) -> dict:
        self._guard.verify_binary_integrity()

        hw_id = self._hw_fp.generate()
        local = self._store.load(hw_id)
        if not local:
            raise LicenseError("NOT_ACTIVATED", "No license found.")

        if not hmac.compare_digest(hw_id, local.get("hardware_id", "")):
            raise LicenseError("HW_MISMATCH", "Hardware mismatch detected.")

        expiry = local.get("expiry", 0)
        if expiry != 0 and time.time() > expiry:
            raise LicenseError("EXPIRED", "License has expired.")

        time_since = time.time() - local.get("last_online", 0)
        if time_since > HEARTBEAT_INTERVAL:
            try:
                self._send_heartbeat(local)
            except requests.RequestException:
                offline_days = time_since / 86400
                if offline_days > OFFLINE_GRACE_DAYS:
                    raise LicenseError("OFFLINE_TOO_LONG", "Cannot verify license. Connect to internet.")

        self._cached_license = local
        return local

    def check_feature(self, feature: str) -> bool:
        if not self._cached_license:
            return False
        tier = self._cached_license.get("tier", "starter")
        allowed = FEATURE_GATES.get(tier, [])
        return feature in allowed

    def get_account_limit(self) -> int:
        if not self._cached_license:
            return 0
        tier = self._cached_license.get("tier", "starter")
        return ACCOUNT_LIMITS.get(tier, 0)

    def deactivate(self):
        if not self._cached_license:
            return
        try:
            requests.post(
                f"{VALIDATION_SERVER}/deactivate",
                json={
                    "license_key": self._cached_license.get("license_key"),
                    "hardware_id": self._hw_fp.generate(),
                },
                timeout=10,
            )
        except Exception:
            pass
        self._store.delete()
        self._cached_license = None

    def get_license_data(self) -> Optional[dict]:
        return self._cached_license

    def get_cloak_license(self) -> str:
        if self._cached_license:
            return self._cached_license.get("cloak_license", "")
        return ""

    def _send_heartbeat(self, license_data: dict):
        requests.post(
            f"{VALIDATION_SERVER}/heartbeat",
            json={
                "license_key": license_data.get("license_key"),
                "hardware_id": license_data.get("hardware_id"),
                "app_version": APP_VERSION,
                "timestamp": int(time.time()),
            },
            timeout=5,
        )
        license_data["last_online"] = int(time.time())
        self._store.save(license_data, license_data["hardware_id"])
        self._cached_license = license_data

    def _validate_format(self, key: str) -> bool:
        parts = key.split("-")
        return parts[0] == "FORGE" and len(parts) == 6


class LicenseError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")