from __future__ import annotations

import logging
from typing import Optional

from models import Account
from core.automation.base_engine import BaseEngine
from core.gmail_login import GmailLogin
from core.two_factor_handler import TwoFactorHandler

logger = logging.getLogger("login_engine")


class LoginEngine(BaseEngine):
    """Login only: GmailLogin → 2FA → record warm session.

    Skips terminal errors only. Does NOT create app password or edit profile.
    Sets status to LOGGED_IN on success.
    """

    _SKIP_STATUSES = frozenset({
        "WRONG_PASSWORD", "ACCOUNT_DISABLED", "ACCOUNT_NOT_FOUND",
        "ERROR", "LOGGED_IN",
    })

    def __init__(self, settings=None, vault=None, running_flag=None, paused_flag=None):
        super().__init__(settings, vault, running_flag, paused_flag)
        self._login = GmailLogin(self._settings, running_flag=self._running_flag)
        self._twofa = TwoFactorHandler(self._settings)

    async def run_account(self, account: Account, all_accounts=None) -> dict:
        if not self._running_flag():
            return {"status": "STOPPED"}
        if self._should_skip(account):
            logger.info("account %s skipped (status=%s)", account.email, account.status)
            return {"status": "SKIPPED", "detail": account.status}
        context = None
        try:
            context, page = await self._browser.launch_for_account(account)

            # 1) LOGIN
            if not self._running_flag():
                return {"status": "STOPPED"}
            account.status = "LOGGING_IN"
            res = await self._login.login(page, account.email, account.password, account)
            login_status = res.get("status")
            if login_status in ("WRONG_PASSWORD", "ACCOUNT_DISABLED", "ACCOUNT_NOT_FOUND"):
                account.status = login_status
                self._log_failure(account, login_status, res.get("detail", ""), page.url)
                return res
            if login_status == "RECOVERY_CONFIRM_REQUIRED":
                account.status = login_status
                return res

            # 2) 2FA
            if not self._running_flag():
                return {"status": "STOPPED"}
            account.status = "CHECKING_2FA"
            if login_status == "2FA_REQUIRED":
                logger.info("account %s: 2FA detected", account.email)
                try:
                    res = await self._twofa.handle(page, account)
                except Exception as e:
                    logger.error("account %s: 2FA handler crashed: %s", account.email, e, exc_info=True)
                    account.status = "2FA_FAILED"
                    self._log_failure(account, "2FA_HANDLER_CRASH", str(e), page.url)
                    return {"status": "2FA_FAILED", "detail": str(e)}
                if res.get("status") in ("2FA_FAILED", "2FA_REQUIRED"):
                    account.status = "2FA_FAILED"
                    self._log_failure(account, res.get("status", "2FA_FAILED"), res.get("detail", ""), page.url)
                    return res
                account.status = "2FA_COMPLETE"
            elif login_status == "LOGGED_IN":
                res = await self._twofa.handle(page, account)
                if res.get("status") in ("2FA_FAILED", "2FA_REQUIRED"):
                    account.status = "2FA_FAILED"
                    self._log_failure(account, res.get("status", "2FA_FAILED"), res.get("detail", ""), page.url)
                    return res
                logger.info("account %s: already logged in, no 2FA needed", account.email)
            else:
                account.status = login_status or "LOGIN_FAILED"
                self._log_failure(account, login_status or "LOGIN_FAILED", res.get("detail", ""), page.url)
                return res

            # 2b) forced password change may appear after 2FA
            try:
                if await self._login._handle_password_change(page, account):
                    logger.info("account %s: password changed post-2FA", account.email)
            except Exception as e:
                logger.warning("post-2FA password-change check failed: %s", e)

            # 3) record warm session
            account.status = "LOGGED_IN"
            await self._mark_warm(context, account)
            return {"status": "LOGGED_IN"}

        except Exception as e:
            logger.error("account %s failed: %s", account.email, e, exc_info=True)
            account.status = "ERROR"
            self._log_failure(account, "EXCEPTION", str(e), "")
            return {"status": "ERROR", "detail": str(e)}
        finally:
            await self._cleanup_context(context)
