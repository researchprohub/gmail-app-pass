from __future__ import annotations

import logging
from typing import Optional

from models import Account, ProfileSettings
from core.automation.base_engine import BaseEngine
from core.gmail_login import GmailLogin
from core.two_factor_handler import TwoFactorHandler
from core.profile_editor import ProfileEditor
from constants import GOOGLE_URLS

logger = logging.getLogger("profile_engine")


class ProfileEngine(BaseEngine):
    """Profile edit only: launch warm session → verify logged in → apply_batch.

    Skips accounts that hit terminal errors. Does NOT login or create app password.
    """

    _SKIP_STATUSES = frozenset({
        "WRONG_PASSWORD", "ACCOUNT_DISABLED", "ACCOUNT_NOT_FOUND",
        "ERROR", "COMPLETE",
    })

    def __init__(self, settings=None, vault=None, running_flag=None, paused_flag=None):
        super().__init__(settings, vault, running_flag, paused_flag)
        self._login = GmailLogin(self._settings, running_flag=self._running_flag)
        self._twofa = TwoFactorHandler(self._settings)
        self._profile = ProfileEditor(self._settings)

    async def run_account(self, account: Account, all_accounts=None) -> dict:
        if not self._running_flag():
            return {"status": "STOPPED"}
        if self._should_skip(account):
            logger.info("account %s skipped (status=%s)", account.email, account.status)
            return {"status": "SKIPPED", "detail": account.status}

        # ponytail: profile_settings is stored on the account list by the caller;
        # pass it via all_accounts kwarg — but simpler: caller sets it on us.
        profile_settings = getattr(self, "_profile_settings", None) or ProfileSettings()

        context = None
        try:
            context, page = await self._browser.launch_for_account(account)

            # ponytail: warm session — if not logged in, run login + 2FA
            cur = page.url.lower()
            if any(u in cur for u in ("accounts.google.com/signin", "accounts.google.com/v3/signin")):
                logger.info("account %s: not logged in, running login first", account.email)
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
                        return res
                elif ls == "LOGGED_IN":
                    res = await self._twofa.handle(page, account)
                    if res.get("status") in ("2FA_FAILED", "2FA_REQUIRED"):
                        account.status = "2FA_FAILED"
                        return res

            if not self._running_flag():
                return {"status": "STOPPED"}

            # PROFILE EDITS
            account.status = "EDITING_PROFILE"
            prof = await self._profile.apply_batch(page, account, profile_settings)
            account.status = "COMPLETE"
            await self._mark_warm(context, account)
            return {"status": "COMPLETE", "profile": prof}

        except Exception as e:
            logger.error("account %s failed: %s", account.email, e, exc_info=True)
            account.status = "ERROR"
            self._log_failure(account, "EXCEPTION", str(e), "")
            return {"status": "ERROR", "detail": str(e)}
        finally:
            await self._cleanup_context(context)
