from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Optional

from models import Account
from constants import GOOGLE_URLS
from core.browser_manager import BrowserManager
from core.session_vault import SessionVault


class CookieManager:
    """Export/import browser session cookies so a warm Gmail login can be
    moved between machines or restored without re-authenticating.

    Cookies are read from / written to a live Playwright context (which
    reuses the persistent profile dir in local/playwright mode).
    """

    def __init__(self, settings: Optional[dict] = None, vault: Optional[SessionVault] = None,
                 export_dir: str = "cookies"):
        self._settings = settings or {}
        self._browser = BrowserManager(self._settings)
        self._vault = vault or SessionVault()
        self._export_dir = Path(export_dir)
        self._export_dir.mkdir(parents=True, exist_ok=True)
        self._log = logging.getLogger("cookies")

    def export_path(self, account: Account) -> Path:
        return self._export_dir / f"{account.email_hash}.json"

    async def export_account(self, account: Account) -> str:
        context, page = await self._browser.launch_for_account(account)
        try:
            cookies = await context.cookies()
            path = self.export_path(account)
            path.write_text(json.dumps(cookies, indent=2), encoding="utf-8")
            self._log.info("Exported %d cookies for %s", len(cookies), account.email)
            return str(path)
        finally:
            try:
                await context.close()
            except Exception:
                pass
            pid = getattr(context, "_cloak_pid", None)
            remote = getattr(context, "_cloak_remote", None)
            if pid and remote:
                remote.stop_profile(pid)

    async def import_account(self, account: Account, path: str) -> bool:
        cookies = json.loads(Path(path).read_text(encoding="utf-8"))
        context, page = await self._browser.launch_for_account(account)
        try:
            await context.add_cookies(cookies)
            await page.goto(GOOGLE_URLS["LOGIN"], wait_until="domcontentloaded")
            await page.wait_for_timeout(2500)
            # a logged-in session redirects away from the signin page
            logged_in = "accounts.google.com" not in page.url
            if logged_in:
                locator = getattr(context, "_cloak_pid", None) or account.email_hash
                self._vault.mark_logged_in(account, self._browser.mode, str(locator))
            self._log.info("Imported cookies for %s -> logged_in=%s", account.email, logged_in)
            return logged_in
        finally:
            try:
                await context.close()
            except Exception:
                pass
            pid = getattr(context, "_cloak_pid", None)
            remote = getattr(context, "_cloak_remote", None)
            if pid and remote:
                remote.stop_profile(pid)

    def export_all(self, accounts: list[Account]) -> list[str]:
        paths = []
        for acc in accounts:
            try:
                paths.append(asyncio.run(self.export_account(acc)))
            except Exception as e:
                self._log.warning("Export failed for %s: %s", acc.email, e)
        return paths

    def import_all(self, accounts: list[Account], folder: str) -> dict:
        results = {}
        folder_p = Path(folder)
        for acc in accounts:
            p = folder_p / f"{acc.email_hash}.json"
            if p.exists():
                try:
                    results[acc.email] = asyncio.run(self.import_account(acc, str(p)))
                except Exception as e:
                    self._log.warning("Import failed for %s: %s", acc.email, e)
                    results[acc.email] = False
        return results
