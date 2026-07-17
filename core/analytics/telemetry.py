from __future__ import annotations

import time
import hashlib
import threading
import platform

import requests

from constants import APP_VERSION, APP_DOMAIN
from core.licensing.hardware_fingerprint import HardwareFingerprint


class UsageTelemetry:

    EVENTS = {
        "app_launched": "User opened the application",
        "accounts_imported": "Accounts imported (count only)",
        "batch_started": "App password batch started",
        "batch_completed": "Batch completed",
        "feature_used": "Feature usage",
        "plan_upgrade_shown": "Upgrade dialog triggered",
        "crash_report": "Uncaught exception",
    }

    def __init__(self, settings: dict | None = None):
        self._settings = settings or {}
        self._hw_fp = HardwareFingerprint()

    def track(self, event: str, properties: dict | None = None):
        if not self._settings.get("telemetry_enabled", True):
            return

        anon_id = hashlib.sha256(self._hw_fp.generate().encode()).hexdigest()[:16]
        allowed_keys = {"feature", "event", "exception", "message", "version", "platform", "tier", "count"}
        safe_props = {k: v for k, v in (properties or {}).items()
                     if k in allowed_keys}

        payload = {
            "event": event,
            "anon_id": anon_id,
            "properties": safe_props,
            "version": APP_VERSION,
            "timestamp": int(time.time()),
        }

        def _post():
            try:
                requests.post(
                    f"https://api.{APP_DOMAIN}/v1/analytics/event",
                    json=payload, timeout=3,
                )
            except Exception:
                pass  # telemetry is best-effort; never break or log on failure

        threading.Thread(target=_post, daemon=True).start()

    def track_feature(self, feature: str):
        self.track("feature_used", {"feature": feature})

    def track_crash(self, exception_type: str, message: str):
        self.track("crash_report", {"exception": exception_type, "message": message[:200]})