from __future__ import annotations

import asyncio
import json
import os
import logging
from typing import Callable, Optional

from models import Account
from core.browser_manager import BrowserManager
from core.session_vault import SessionVault

logger = logging.getLogger("automation_base")

FAILURE_LOG = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "data", "failures.jsonl"
)


class BaseEngine:
    """Shared base: skip-set is per-subclass, run loop + failure log are common."""

    _SKIP_STATUSES: frozenset = frozenset()

    def __init__(self, settings: Optional[dict] = None, vault: Optional[SessionVault] = None,
                 running_flag: Optional[Callable] = None,
                 paused_flag: Optional[Callable] = None):
        self._settings = settings or {}
        self._running_flag = running_flag or (lambda: True)
        self._paused_flag = paused_flag or (lambda: False)
        self._browser = BrowserManager(self._settings)
        self._vault = vault or SessionVault()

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

    async def run(self, accounts: list[Account], progress: Optional[Callable] = None) -> list[dict]:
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
            res = await self.run_account(account, accounts)
            results.append(res)
            if progress:
                await _maybe_await(progress(i + 1, total, account.status, res))
            if i < total - 1:
                import random
                min_d = self._settings.get("min_delay", 30)
                max_d = self._settings.get("max_delay", 120)
                delay = min_d if max_d <= min_d else random.randint(min_d, max_d)
                await asyncio.sleep(delay)
        return results

    async def _mark_warm(self, context, account: Account):
        locator = getattr(context, "_cloak_pid", None) or account.email_hash
        self._vault.mark_logged_in(account, self._browser.mode, str(locator))

    async def _cleanup_context(self, context):
        if context is None:
            return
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

    async def run_account(self, account: Account, all_accounts: list[Account]) -> dict:
        """Override in subclass."""
        raise NotImplementedError


async def _maybe_await(value):
    if hasattr(value, "__await__"):
        await value
