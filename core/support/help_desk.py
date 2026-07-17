from __future__ import annotations

import platform
import webbrowser

import requests

from constants import APP_VERSION, APP_DOMAIN


class SupportSystem:

    def submit_ticket(self, subject: str, description: str, email: str = "") -> dict:
        try:
            resp = requests.post(
                f"https://support.{APP_DOMAIN}/api/v2/tickets",
                json={
                    "subject": subject,
                    "description": description,
                    "email": email,
                    "custom_fields": {
                        "app_version": APP_VERSION,
                        "os_info": platform.platform(),
                    },
                },
                timeout=15,
            )
            return resp.json()
        except Exception:
            return {"error": "Cannot submit ticket. Visit gmailsmtpforge.com/support."}

    def open_knowledge_base(self, article: str = ""):
        url = f"https://docs.{APP_DOMAIN}/{article}" if article else f"https://docs.{APP_DOMAIN}"
        webbrowser.open(url)

    def open_discord(self):
        webbrowser.open(f"https://discord.gg/{APP_DOMAIN}")

    def open_status_page(self):
        webbrowser.open(f"https://status.{APP_DOMAIN}")