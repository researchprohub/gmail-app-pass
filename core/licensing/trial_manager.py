from __future__ import annotations

import json
import time

import requests

from constants import APP_VERSION, APP_DOMAIN
from core.licensing.hardware_fingerprint import HardwareFingerprint
from core.licensing.license_store import LicenseStore

VALIDATION_SERVER = f"https://api.{APP_DOMAIN}"
TRIAL_DAYS = 7


class TrialManager:

    def __init__(self):
        self._hw_fp = HardwareFingerprint()
        self._store = LicenseStore()

    def start_trial(self, email: str) -> dict:
        hw_id = self._hw_fp.generate()

        try:
            resp = requests.post(
                f"{VALIDATION_SERVER}/v1/trial/start",
                json={"email": email, "hardware_id": hw_id, "app_version": APP_VERSION},
                timeout=10,
            )
        except requests.RequestException:
            return {"status": "OFFLINE", "error": "Cannot connect to server."}

        data = resp.json()
        if resp.status_code == 409:
            return {"status": "TRIAL_USED", "error": "Trial already used on this machine."}

        trial_data = {
            "type": "TRIAL",
            "tier": "pro",
            "expiry": data.get("expiry", int(time.time()) + TRIAL_DAYS * 86400),
            "email": email,
            "hardware_id": hw_id,
            "trial_token": data.get("trial_token", ""),
            "last_online": int(time.time()),
            "seats": 1,
            "license_key": "",
        }
        self._store.save(trial_data, hw_id)
        return trial_data

    def get_trial_status(self) -> dict:
        hw_id = self._hw_fp.generate()
        trial = self._store.load(hw_id)
        if not trial or trial.get("type") != "TRIAL":
            return {"active": False}

        remaining = trial["expiry"] - time.time()
        days_left = max(0, int(remaining / 86400))
        hours_left = max(0, int(remaining / 3600))

        urgency = "high" if days_left <= 1 else "medium" if days_left <= 3 else "low"

        return {
            "active": remaining > 0,
            "days_left": days_left,
            "hours_left": hours_left,
            "urgency": urgency,
            "expiry": trial["expiry"],
            "email": trial.get("email", ""),
        }