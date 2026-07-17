from __future__ import annotations

import smtplib
from email.mime.text import MIMEText
from typing import Optional


class SMTPTester:
    """Test SMTP connectivity to Gmail with smtplib."""

    SMTP_HOST = "smtp.gmail.com"
    SMTP_PORT = 587

    def test_single(self, email: str, app_password: str, send_test: bool = False) -> dict:
        result = {"email": email, "status": "ERROR", "error": None}

        try:
            with smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()

                try:
                    server.login(email, app_password)
                except smtplib.SMTPAuthenticationError as e:
                    result["status"] = "AUTH_FAILED"
                    result["error"] = str(e)
                    return result

                result["status"] = "CONNECTED"

                if send_test:
                    msg = MIMEText(f"SMTP test from Gmail SMTP Forge Pro for {email}")
                    msg["From"] = email
                    msg["To"] = email
                    msg["Subject"] = "SMTP Connection Test"
                    server.send_message(msg)
                    result["status"] = "SENT"
        except smtplib.SMTPException as e:
            result["error"] = str(e)
        except OSError as e:
            result["error"] = str(e)

        return result

    def test_batch(self, accounts: list[tuple[str, str]], send_test: bool = False) -> list[dict]:
        return [self.test_single(email, pw, send_test) for email, pw in accounts]