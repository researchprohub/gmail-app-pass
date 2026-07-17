from __future__ import annotations

import logging
from typing import Optional

from models import Account
from core.automation.base_engine import BaseEngine
from core.gmail_login import GmailLogin
from core.two_factor_handler import TwoFactorHandler
from core.app_password_creator import AppPasswordCreator

logger = logging.getLogger("app_password_engine")


class AppPasswordEngine(BaseEngine):
    """App password only: launch warm session → navigate to apppasswords →

    re-auth (password + 2FA retry) → fill name → Create → extract → Done.

    Skips accounts that already have an app password or terminal errors.
    Does NOT login or edit profile.
    """

    _SKIP_STATUSES = frozenset({
        "COMPLETE", "APP_PASSWORD_CREATED",
        "WRONG_PASSWORD", "ACCOUNT_DISABLED", "ACCOUNT_NOT_FOUND",
        "ERROR",
    })

    def __init__(self, settings=None, vault=None, running_flag=None, paused_flag=None):
        super().__init__(settings, vault, running_flag, paused_flag)
        self._login = GmailLogin(self._settings, running_flag=self._running_flag)
        self._twofa = TwoFactorHandler(self._settings)
        self._app_pw = AppPasswordCreator(self._settings)

    async def run_account(self, account: Account, all_accounts=None) -> dict:
        if not self._running_flag():
            return {"status": "STOPPED"}
        if self._should_skip(account):
            logger.info("account %s skipped (status=%s)", account.email, account.status)
            return {"status": "SKIPPED", "detail": account.status}
        context = None
        try:
            context, page = await self._browser.launch_for_account(account)

            # ponytail: warm session — persistent profile dir has cookies.
            # If Google redirected to a login page, run login + 2FA first.
            cur = page.url.lower()
            if any(u in cur for u in ("accounts.google.com/signin", "accounts.google.com/v3/signin")):
                logger.info("account %s: not logged in warm session, running login first", account.email)
                account.status = "LOGGING_IN"
                res = await self._login.login(page, account.email, account.password, account)
                ls = res.get("status")
                if ls in ("WRONG_PASSWORD", "ACCOUNT_DISABLED", "ACCOUNT_NOT_FOUND"):
                    account.status = ls
                    self._log_failure(account, ls, res.get("detail", ""), page.url)
                    return res
                if ls == "2FA_REQUIRED":
                    res = await self._twofa.handle(page, account)
                    if res.get("status") in ("2FA_FAILED", "2FA_REQUIRED"):
                        account.status = "2FA_FAILED"
                        self._log_failure(account, res.get("status", "2FA_FAILED"), res.get("detail", ""), page.url)
                        return res
                elif ls == "LOGGED_IN":
                    res = await self._twofa.handle(page, account)
                    if res.get("status") in ("2FA_FAILED", "2FA_REQUIRED"):
                        account.status = "2FA_FAILED"
                        return res

            if not self._running_flag():
                return {"status": "STOPPED"}

            # APP PASSWORD
            account.status = "CREATING_APP_PASSWORD"
            res = await self._app_pw.create(page, self._settings, account_password=account.password)
            for _reauth_attempt in range(3):
                if res.get("status") != "REAUTH_2FA_REQUIRED":
                    break
                logger.info("account %s: 2FA re-auth needed (attempt %d/3)", account.email, _reauth_attempt + 1)
                twofa_res = await self._twofa.handle(page, account)
                if twofa_res.get("status") != "2FA_COMPLETE":
                    break
                logger.info("account %s: 2FA re-auth done, retrying app passwords", account.email)
                res = await self._app_pw.create(page, self._settings, skip_nav=True, account_password=account.password)

            if res.get("status") == "APP_PASSWORD_CREATED":
                account.app_password = res.get("app_password")
                account.status = "APP_PASSWORD_CREATED"
                await self._mark_warm(context, account)
            else:
                account.status = res.get("status", "APP_PASSWORD_FAILED")
                self._log_failure(account, account.status, res.get("detail", ""), page.url)

            return res

        except Exception as e:
            logger.error("account %s failed: %s", account.email, e, exc_info=True)
            account.status = "ERROR"
            self._log_failure(account, "EXCEPTION", str(e), "")
            return {"status": "ERROR", "detail": str(e)}
        finally:
            await self._cleanup_context(context)
