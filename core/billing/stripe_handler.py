from __future__ import annotations

import time
import webbrowser
import threading

import requests
from PyQt6.QtCore import QThread, pyqtSignal

from constants import APP_DOMAIN

PRICE_IDS = {
    ("starter", "monthly"): "price_starter_monthly",
    ("starter", "annual"): "price_starter_annual",
    ("pro", "monthly"): "price_pro_monthly",
    ("pro", "annual"): "price_pro_annual",
    ("agency", "monthly"): "price_agency_monthly",
    ("agency", "annual"): "price_agency_annual",
    ("enterprise", "monthly"): "price_enterprise_monthly",
    ("enterprise", "annual"): "price_enterprise_annual",
    ("starter", "lifetime"): "price_ltd_starter",
    ("pro", "lifetime"): "price_ltd_pro",
    ("agency", "lifetime"): "price_ltd_agency",
}

PLAN_DISPLAY = {
    ("starter", "monthly"): ("Starter", "$29/mo"),
    ("starter", "annual"): ("Starter Annual", "$20/mo"),
    ("pro", "monthly"): ("Professional", "$69/mo"),
    ("pro", "annual"): ("Professional Annual", "$48/mo"),
    ("agency", "monthly"): ("Agency", "$149/mo"),
    ("agency", "annual"): ("Agency Annual", "$104/mo"),
    ("starter", "lifetime"): ("LTD Starter", "$99 one-time"),
    ("pro", "lifetime"): ("LTD Professional", "$199 one-time"),
    ("agency", "lifetime"): ("LTD Agency", "$399 one-time"),
}


class StripeCheckout(QThread):
    checkout_complete = pyqtSignal(str, str)
    checkout_failed = pyqtSignal(str)

    def __init__(self, tier: str, billing: str, email: str):
        super().__init__()
        self._tier = tier
        self._billing = billing
        self._email = email

    def run(self):
        try:
            resp = requests.post(
                f"https://api.{APP_DOMAIN}/v1/billing/checkout",
                json={"tier": self._tier, "billing": self._billing, "email": self._email},
                timeout=15,
            )
            data = resp.json()
            checkout_url = data.get("checkout_url")
            session_id = data.get("session_id")

            if checkout_url:
                webbrowser.open(checkout_url)

            for _ in range(120):
                self.sleep(5)
                status_resp = requests.get(
                    f"https://api.{APP_DOMAIN}/v1/billing/status/{session_id}",
                    timeout=10,
                )
                if status_resp.json().get("status") == "PAID":
                    license_key = status_resp.json().get("license_key", "")
                    self.checkout_complete.emit(license_key, self._tier)
                    return

            self.checkout_failed.emit("Payment timeout. Check your email for your license key.")

        except Exception as e:
            self.checkout_failed.emit(str(e))