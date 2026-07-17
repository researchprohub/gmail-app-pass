from __future__ import annotations

import asyncio
import json
import os
import time
import logging
from typing import Callable, Optional

logger = logging.getLogger("automation_engine")

from models import Account
from core.browser_manager import BrowserManager
from core.gmail_login import GmailLogin
from core.two_factor_handler import TwoFactorHandler
from core.app_password_creator import AppPasswordCreator
from core.profile_editor import ProfileEditor
from core.session_vault import SessionVault
from constants import GOOGLE_URLS

FAILURE_LOG = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "data", "failures.jsonl"
)


class AutomationEngine:
    """Runs the compulsory per-account pipeline:

        GmailLogin -> TwoFactorHandler -> AppPasswordCreator -> ProfileEditor

    Every stage is invoked for every account. ProfileEditor sub-edits still
    honor their per-field toggles. Sessions are recorded in a SessionVault so
    they can be reused later without re-authenticating.
    """

    _SKIP_STATUSES = frozenset({
        "COMPLETE", "APP_PASSWORD_CREATED", "WRONG_PASSWORD",
        "ACCOUNT_DISABLED", "ACCOUNT_NOT_FOUND", "ERROR",
    })

    def __init__(self, settings: Optional[dict] = None, vault: Optional[SessionVault] = None,
                 running_flag: Optional[callable] = None,
                 paused_flag: Optional[callable] = None):
        self._settings = settings or {}
        self._running_flag = running_flag or (lambda: True)
        self._browser = BrowserManager(self._settings)
        self._login = GmailLogin(self._settings, running_flag=self._running_flag)
        self._twofa = TwoFactorHandler(self._settings)
        self._app_pw = AppPasswordCreator(self._settings)
        self._profile = ProfileEditor(self._settings)
        self._vault = vault or SessionVault()
        self._max_retries = self._settings.get("max_retries", 3)
        self._paused_flag = paused_flag or (lambda: False)

    def _should_skip(self, account: Account) -> bool:
        return account.status in self._SKIP_STATUSES

    @staticmethod
    def _log_failure(account: Account, status: str, detail: str = "", url: str = ""):
        import datetime
        os.makedirs(os.path.dirname(FAILURE_LOG), exist_ok=True)
        entry = {
            "email": account.email,
            "status": status,
            "detail": detail,
            "url": url,
            "timestamp": datetime.datetime.now().isoformat(),
        }
        try:
            with open(FAILURE_LOG, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception:
            pass

    async def run_account(self, account: Account, profile_settings) -> dict:
        if not self._running_flag():
            return {"status": "STOPPED"}
        if self._should_skip(account):
            logger.info("account %s skipped (status=%s)", account.email, account.status)
            return {"status": "SKIPPED", "detail": account.status}
        context = None
        pw_handle = None
        try:
            context, page = await self._browser.launch_for_account(account)

            # 1) LOGIN (recovery auto-fill happens inside when prompted)
            if not self._running_flag():
                return {"status": "STOPPED"}
            res = await self._login.login(page, account.email, account.password, account)
            login_status = res.get("status")
            if login_status in ("WRONG_PASSWORD", "ACCOUNT_DISABLED", "ACCOUNT_NOT_FOUND"):
                logger.info("account %s login: %s", account.email, login_status)
                account.status = login_status
                self._log_failure(account, login_status, res.get("detail", ""), page.url)
                return res
            if login_status == "RECOVERY_CONFIRM_REQUIRED":
                logger.info("account %s login: %s", account.email, login_status)
                account.status = login_status
                return res

            # 2) 2FA — detected during login or post-login
            if not self._running_flag():
                return {"status": "STOPPED"}
            if login_status == "2FA_REQUIRED":
                logger.info("account %s: 2FA detected, handing off to 2FA handler", account.email)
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
            elif login_status == "LOGGED_IN":
                res = await self._twofa.handle(page, account)
                if res.get("status") in ("2FA_FAILED", "2FA_REQUIRED"):
                    account.status = "2FA_FAILED"
                    self._log_failure(account, res.get("status", "2FA_FAILED"), res.get("detail", ""), page.url)
                    return res
                if res.get("status") == "2FA_NOT_NEEDED":
                    logger.info("account %s: already logged in, no 2FA needed", account.email)
            else:
                logger.info("account %s login: %s (detail=%s)", account.email, login_status, res.get("detail"))
                account.status = login_status or "LOGIN_FAILED"
                self._log_failure(account, login_status or "LOGIN_FAILED", res.get("detail", ""), page.url)
                return res

            # 2b) forced password change may appear after 2FA
            try:
                if await self._login._handle_password_change(page, account):
                    logger.info("account %s: password changed post-2FA, new password saved", account.email)
            except Exception as e:
                logger.warning("post-2FA password-change check failed: %s", e)

            # 3) APP PASSWORD (compulsory) with automatic 2FA re-auth retry
            if not self._running_flag():
                return {"status": "STOPPED"}
            # ponytail: verify page is still alive before navigating
            try:
                await page.evaluate("1")
            except Exception:
                logger.info("page died after login/2FA, returning LOGGED_IN for retry")
                self._log_failure(account, "PAGE_DIED", "page closed after login/2FA", page.url)
                return {"status": "LOGGED_IN", "detail": "page_died", "page_eligible_for_restart": True}
            res = await self._app_pw.create(page, self._settings, account_password=account.password)
            # ponytail: if Google demands 2FA again on the sensitive page, solve it and retry
            for _reauth_attempt in range(3):
                if res.get("status") != "REAUTH_2FA_REQUIRED":
                    break
                logger.info("account %s: 2FA re-auth needed (attempt %d/3)", account.email, _reauth_attempt + 1)
                twofa_res = await self._twofa.handle(page, account)
                if twofa_res.get("status") != "2FA_COMPLETE":
                    break
                logger.info("account %s: 2FA re-auth completed, retrying app passwords", account.email)
                # ponytail: don't re-navigate — Google already redirected us back
                res = await self._app_pw.create(page, self._settings, skip_nav=True, account_password=account.password)
            if res.get("status") == "APP_PASSWORD_CREATED":
                account.app_password = res.get("app_password")
                account.status = "APP_PASSWORD_CREATED"
            else:
                account.status = res.get("status", "APP_PASSWORD_FAILED")
                self._log_failure(account, account.status, res.get("detail", ""), page.url)
                # password_may_be_wrong = password was entered but page didn't advance — fail account
                if res.get("detail") == "password_may_be_wrong":
                    return res
                if res.get("status") not in ("REAUTH_REQUIRED",):
                    return res

            # 4) PROFILE EDITS (compulsory step; sub-edits respect toggles)
            if not self._running_flag():
                return {"status": "STOPPED"}
            prof = await self._profile.apply_batch(page, account, profile_settings)
            account.status = "COMPLETE"

            # record warm session for reuse
            locator = getattr(context, "_cloak_pid", None) or account.email_hash
            engine_name = self._browser.mode
            self._vault.mark_logged_in(account, engine_name, str(locator))

            return {"status": "COMPLETE", "app_password": account.app_password, "profile": prof}

        except Exception as e:  # never abort the batch
            logger.error("account %s failed with exception: %s", account.email, e, exc_info=True)
            account.status = "ERROR"
            self._log_failure(account, "EXCEPTION", str(e), "")
            return {"status": "ERROR", "detail": str(e)}
        finally:
            if context is not None:
                try:
                    await context.close()
                except Exception:
                    pass
                pid = getattr(context, "_cloak_pid", None)
                remote = getattr(context, "_cloak_remote", None)
                if pid and remote:
                    remote.stop_profile(pid)
                pw_handle = getattr(context, "_pw_handle", None)
                if pw_handle:
                    try:
                        await pw_handle.stop()
                    except Exception:
                        pass

    async def run(self, accounts: list[Account], profile_settings,
                  progress: Optional[Callable] = None) -> list[dict]:
        results = []
        total = len(accounts)
        for i, account in enumerate(accounts):
            if not self._running_flag():
                account.status = "STOPPED"
                results.append({"status": "STOPPED"})
                break
            while self._paused_flag():
                if not self._running_flag():
                    account.status = "STOPPED"
                    results.append({"status": "STOPPED"})
                    return results
                await asyncio.sleep(0.5)
            account.status = "QUEUED"
            res = await self.run_account(account, profile_settings)
            results.append(res)
            if progress:
                await _maybe_await(progress(i + 1, total, account.status, res))
            if i < total - 1:
                min_d = self._settings.get("min_delay", 30)
                max_d = self._settings.get("max_delay", 120)
                delay = min_d if max_d <= min_d else __import__("random").randint(min_d, max_d)
                await asyncio.sleep(delay)
        return results


async def _maybe_await(value):
    if hasattr(value, "__await__"):
        await value
