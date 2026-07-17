from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from typing import Optional

from models import Account
from constants import DEFAULT_SETTINGS

try:
    from cloakbrowser import launch_async, launch_persistent_context_async
    _CLOAK_LIB_AVAILABLE = True
except ImportError:
    _CLOAK_LIB_AVAILABLE = False

try:
    from playwright.async_api import async_playwright
    from playwright.async_api import Browser as _PWBrowser
    _PLAYWRIGHT_AVAILABLE = True
except ImportError:
    _PLAYWRIGHT_AVAILABLE = False

if not _CLOAK_LIB_AVAILABLE and not _PLAYWRIGHT_AVAILABLE:
    raise ImportError("Neither cloakbrowser nor playwright is installed")

from core.cloak_remote import CloakRemoteClient

USER_DATA_ROOT = Path.home() / ".gmailsmtpforge" / "profiles"
USER_DATA_ROOT.mkdir(parents=True, exist_ok=True)


class BrowserManager:
    def __init__(self, settings: Optional[dict] = None):
        self._settings = {**DEFAULT_SETTINGS, **(settings or {})}
        self._headless: bool = self._settings["headless"]
        self._cli_args: list[str] = [
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        self._remote: Optional[CloakRemoteClient] = None
        self._mode = self._resolve_mode()

    def _resolve_mode(self) -> str:
        """auto | local | remote | playwright."""
        mode = self._settings.get("cloak_mode", "auto")
        if mode == "auto":
            if self._settings.get("cloak_manager_url") and self._settings.get("cloak_license"):
                return "remote"
            if _CLOAK_LIB_AVAILABLE:
                return "local"
            return "playwright"
        return mode

    @property
    def mode(self) -> str:
        return self._mode

    def _proxy_config(self, account: Account) -> dict | None:
        proxy = account.proxy or self._settings.get("proxy_default", "")
        if not proxy:
            return None
        return {"server": proxy}

    def _device_profile(self) -> dict:
        """Hook for subsystem 4 (simulated Android Gmail app).

        Returns extra launch kwargs + a spoofed user-agent + GAIA-style
        headers so Google treats the session as the native Android Gmail app
        and offers Google Prompt (device confirmation) instead of codes.
        """
        profile = self._settings.get("device_profile", "")
        if profile != "android":
            return {}
        ua = (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7 Build/TQ3A.230805.001) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36 "
            "Gmail/2023.06.18.567381098"
        )
        return {
            "user_agent": ua,
            "extra_http_headers": {
                "X-Requested-With": "com.google.android.gm",
                "User-Agent": ua,
            },
        }

    def _profile_dir(self, account: Account) -> Path:
        return USER_DATA_ROOT / account.email_hash

    async def launch_for_account(self, account: Account):
        proxy = self._proxy_config(account)

        if self._mode == "remote":
            return await self._launch_remote(account, proxy)
        if self._mode == "local" and _CLOAK_LIB_AVAILABLE:
            return await self._launch_local(account, proxy)
        return await self._launch_playwright(account, proxy)

    async def _launch_remote(self, account: Account, proxy):
        if self._remote is None:
            self._remote = CloakRemoteClient(self._settings["cloak_manager_url"])
        if not self._remote.health():
            # ponytail: manager down -> fall back to plain playwright if present
            if _PLAYWRIGHT_AVAILABLE:
                return await self._launch_playwright(account, proxy)
            raise RuntimeError("CloakBrowser manager unreachable and no fallback available")

        name = f"forge-{account.email_hash[:12]}"
        pid = self._remote.create_profile(name, proxy=proxy or "", platform="windows")
        cdp_rel = self._remote.launch_profile(pid)
        cdp_rel = self._remote.wait_for_cdp(pid)
        cdp_url = self._remote.cdp_connect_url(cdp_rel)

        from playwright.async_api import async_playwright
        pw = await async_playwright().start()
        browser = await pw.chromium.connect_over_cdp(cdp_url)
        context = browser.contexts[0] if browser.contexts else await browser.new_context()
        context._cloak_pid = pid
        context._cloak_remote = self._remote
        context._pw_handle = pw
        page = await context.new_page()
        return context, page

    async def _launch_local(self, account: Account, proxy):
        profile_dir = self._profile_dir(account)
        profile_dir.mkdir(parents=True, exist_ok=True)
        cloak_key = self._settings.get("cloak_license", "")
        dev = self._device_profile()
        kwargs = dict(
            user_data_dir=str(profile_dir),
            headless=self._headless,
            proxy=proxy,
            humanize=self._settings["humanize"],
            args=self._cli_args,
        )
        if cloak_key:
            kwargs["license"] = cloak_key
        if dev.get("user_agent"):
            kwargs["user_agent"] = dev["user_agent"]
        context = await launch_persistent_context_async(**kwargs)
        if dev.get("extra_http_headers"):
            await context.set_extra_http_headers(dev["extra_http_headers"])
        page = await context.new_page()
        return context, page

    async def _launch_playwright(self, account: Account, proxy):
        profile_dir = self._profile_dir(account)
        profile_dir.mkdir(parents=True, exist_ok=True)
        dev = self._device_profile()
        pw = await async_playwright().start()
        browser = await pw.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=self._headless,
            proxy=proxy,
            args=self._cli_args,
            **({"user_agent": dev["user_agent"]} if dev.get("user_agent") else {}),
        )
        browser._pw_handle = pw
        context = browser
        if dev.get("extra_http_headers"):
            await context.set_extra_http_headers(dev["extra_http_headers"])
        page = await context.new_page()
        return context, page

    async def process_queue(
        self,
        accounts: list[Account],
        process_func,
        delay: Optional[int] = None,
    ):
        delay = delay or self._settings["min_delay"]
        results = []

        for i, account in enumerate(accounts):
            account.status = "QUEUED"
            context, page = await self.launch_for_account(account)
            try:
                result = await process_func(page, account, self._settings)
                results.append(result)
            finally:
                await page.close()
                if hasattr(context, "close"):
                    await context.close()
                # stop the remote container profile if we launched one
                pid = getattr(context, "_cloak_pid", None)
                remote = getattr(context, "_cloak_remote", None)
                if pid and remote:
                    remote.stop_profile(pid)
                if self._settings["clear_cache_between"] and self._mode == "local":
                    self._cleanup_profile(account)

            if i < len(accounts) - 1:
                await asyncio.sleep(delay)

        return results

    def _cleanup_profile(self, account: Account) -> None:
        profile_dir = self._profile_dir(account)
        cache_dirs = ["Cache", "Code Cache", "GPUCache"]
        for name in cache_dirs:
            p = profile_dir / name
            if p.exists():
                shutil.rmtree(p, ignore_errors=True)
