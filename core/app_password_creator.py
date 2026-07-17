from __future__ import annotations

import asyncio
import logging
import re
import random
from typing import Optional

from playwright.async_api import Page

from constants import GOOGLE_URLS


class AppPasswordCreator:

    def __init__(self, settings: Optional[dict] = None):
        self._settings = settings or {}
        self._log = logging.getLogger("app_password_creator")
        self._app_name: str = self._settings.get(
            "app_name_label", "SMTP Client"
        )

    async def create(self, page: Page, settings: Optional[dict] = None,
                     skip_nav: bool = False, account_password: str = "") -> dict:
        merged = {**self._settings, **(settings or {})}
        app_name: str = merged.get("app_name_label", self._app_name)
        self._account_password = account_password or merged.get("password", "")

        if not skip_nav:
            await page.goto(GOOGLE_URLS["APP_PASSWORDS"], wait_until="domcontentloaded")
            self._log.info("navigated to app passwords, url=%s", page.url[-80:])
            await self._random_delay()
        else:
            self._log.info("skip_nav: using current page url=%s", page.url[-80:])
            await asyncio.sleep(1)

        # --- handle re-login prompt ---
        try:
            needs = await self._needs_reauth(page)
        except Exception:
            await asyncio.sleep(2)
            needs = await self._needs_reauth(page)
        if needs:
            self._log.warning("reauth required after navigation")
            result = await self._handle_reauth(page)
            if result:
                return result
            # ponytail: password was accepted, wait for page to fully settle
            try:
                await page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                await asyncio.sleep(3)
            self._log.info("post-reauth: url=%s", page.url[-80:])

        # --- detect availability ---
        try:
            block = await self._detect_block(page)
        except Exception:
            # ponytail: page may still be navigating after password re-auth
            await asyncio.sleep(2)
            try:
                block = await self._detect_block(page)
            except Exception:
                block = None
        if block:
            self._log.warning("block detected: %s, url=%s", block, page.url[-80:])
            return block

        # --- fill app name ---
        # ponytail: Google's app passwords page uses varied selectors across UI versions.
        name_field = None
        selectors_to_try = [
            'input[aria-label="App name"]',
            'input[name="appName"]',
            'input[aria-describedby]',
            # ponytail: Google's MDC uses auto-generated IDs; exclude search bar
            'input[type="text"]:not([aria-label*="Search"])',
            '#app-password-section input[type="text"]',
            'form input[type="text"]:not([aria-label*="Search"])',
            'input[type="text"]:visible',
            'input:not([type="hidden"]):visible',
        ]
        for sel in selectors_to_try:
            try:
                name_field = await page.wait_for_selector(sel, timeout=4000)
                if name_field and await name_field.is_visible():
                    self._log.info("app name field found via: %s", sel)
                    break
            except Exception:
                continue
        if not name_field:
            # dump all visible text inputs for debugging
            try:
                inputs = await page.query_selector_all('input[type="text"], input:not([type="hidden"])')
                for inp in inputs:
                    attrs = {}
                    for a in ["aria-label", "name", "placeholder", "type", "id", "class"]:
                        try:
                            v = await inp.get_attribute(a)
                            if v:
                                attrs[a] = v[:40]
                        except Exception:
                            pass
                    self._log.warning("input found: %s", attrs)
                body = (await page.inner_text("body", timeout=3000))[:600]
                self._log.warning("no visible app name field. body: %s", body.replace("\n", " ")[:400])
            except Exception:
                pass
            # take screenshot for manual debugging
            try:
                import os
                import datetime
                ss_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs", "screenshots")
                os.makedirs(ss_dir, exist_ok=True)
                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                path = os.path.join(ss_dir, f"app_pw_field_not_found_{ts}.png")
                await page.screenshot(path=path, full_page=True)
                self._log.warning("screenshot saved: %s", path)
            except Exception:
                pass
            return await self._fail("APP_NAME_FIELD_NOT_FOUND", page)

        await name_field.click()
        await self._jitter(50, 150)
        await name_field.fill(app_name)
        await self._random_delay()

        # --- click Create ---
        create_btn = await page.wait_for_selector(
            'button:has-text("Create"), '
            'input[type="submit"][value*="Create"], '
            'button[aria-label*="Create"], '
            'button[aria-label*="Generate"], '
            'span:has-text("Create"), '
            'div[role="button"]:has-text("Create")',
            timeout=10000,
        )
        if not create_btn:
            return await self._fail("CREATE_BUTTON_NOT_FOUND", page)
        await create_btn.click()
        await self._random_delay(longer=True)

        # --- extract password ---
        password = await self._extract(app_name, page)
        if not password:
            page_url = page.url
            # dump page text for debug
            try:
                body = (await page.inner_text("body", timeout=3000))[:600]
                self._log.warning("extraction failed on url=%s body=%s", page_url[-80:], body.replace("\n", " ")[:300])
            except Exception:
                pass
            # screenshot
            try:
                import os, datetime
                ss_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs", "screenshots")
                os.makedirs(ss_dir, exist_ok=True)
                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                path = os.path.join(ss_dir, f"extraction_failed_{ts}.png")
                await page.screenshot(path=path, full_page=True)
            except Exception:
                pass
            return await self._fail("PASSWORD_EXTRACTION_FAILED", page)

        # --- click Done AFTER extraction ---
        await self._click_done(page)

        return {
            "status": "APP_PASSWORD_CREATED",
            "app_password": password,
            "app_name": app_name,
        }

    async def _extract(self, app_name: str, page: Page) -> Optional[str]:
        await self._random_delay(longer=True)

        # ponytail: use visible text FIRST — full HTML has false positives like "apppasswordsview"
        visible_text = await page.inner_text("body", timeout=5000)

        # google shows it like: "abcd efgh ijkl mnop"
        match = re.search(r"\b([a-z]{4}\s[a-z]{4}\s[a-z]{4}\s[a-z]{4})\b", visible_text)
        if match:
            self._log.info("password extracted via visible 4x4")
            return match.group(1).replace(" ", "")

        match = re.search(r"\b([a-z]{16})\b", visible_text)
        if match:
            self._log.info("password extracted via visible 16-char")
            return match.group(1)

        # fallback: look within dialog elements
        el = await page.query_selector(
            'div[role="dialog"] code, '
            'div[role="dialog"] [class*="password"], '
            'div[role="dialog"] [class*="app-password"], '
            'span[class*="password"], '
            '[class*="generated"]',
        )
        if el:
            text = await el.text_content()
            text = re.sub(r"\s+", "", text)
            if len(text) == 16:
                self._log.info("password extracted via dialog element")
                return text

        # last resort: raw HTML (risks false positives — validate carefully)
        content = await page.content()
        match = re.search(r"\b([a-z]{4}\s[a-z]{4}\s[a-z]{4}\s[a-z]{4})\b", content)
        if match:
            self._log.info("password extracted via html 4x4")
            return match.group(1).replace(" ", "")

        self._log.warning("extraction: no pattern matched. visible: %s",
                          visible_text.replace("\n", " ")[:300])
        return None

    async def _click_done(self, page: Page) -> None:
        done = await page.query_selector(
            'button:has-text("Done"), '
            'div[role="button"]:has-text("Done"), '
            'button:has-text("Готово")',
        )
        if done:
            await done.click()
        await self._random_delay()

    async def _needs_reauth(self, page: Page) -> bool:
        cur = page.url.lower()
        # ponytail: Google redirects to challenge pages when re-auth is needed
        if "/challenge/" in cur:
            self._log.info("reauth needed: challenge page detected (%s)", cur[-60:])
            return True
        # ponytail: check ONLY visible password fields (Google has hidden ones on every page)
        pw_field = await page.query_selector(
            'input[type="password"]:not([aria-hidden="true"]):not([tabindex="-1"])'
        )
        if not pw_field:
            return False
        visible = await pw_field.is_visible()
        if not visible:
            return False
        text = await page.content()
        return "sign" in text.lower() or "verify" in text.lower()

    async def _handle_reauth(self, page: Page) -> dict | None:
        cur = page.url.lower()
        # ponytail: check for password field FIRST — Google's /challenge/pw pages
        # ask for the account password, not 2FA. Only treat /challenge/totp and
        # /challenge/sms as 2FA pages.
        pw_field = await page.query_selector(
            'input[type="password"]:not([aria-hidden="true"]):not([tabindex="-1"])'
        )
        if pw_field:
            visible = False
            try:
                visible = await pw_field.is_visible()
            except Exception:
                pass
            if visible:
                self._log.info("reauth: password field visible, entering account password")
                try:
                    await pw_field.click()
                    await pw_field.fill(self._account_password)
                    await asyncio.sleep(0.5)
                    # click Next
                    next_btn = await page.query_selector(
                        '#passwordNext button, button:has-text("Next"), '
                        'div[role="button"]:has-text("Next"), #submit'
                    )
                    if next_btn:
                        await next_btn.click()
                        # ponytail: wait for URL to actually change after password submission
                        orig_url = page.url.lower()
                        for _wait in range(12):  # up to 12s
                            await asyncio.sleep(1)
                            cur_url = page.url.lower()
                            if cur_url != orig_url:
                                break
                        # check if we advanced past the challenge
                        new_cur = page.url.lower()
                        self._log.info(
                            "reauth: post-password url=%s (was=%s)", new_cur[-80:], orig_url[-80:]
                        )
                        # log page diagnostics
                        try:
                            body_text = (await page.inner_text("body", timeout=3000))[:300]
                            self._log.info("reauth: page body preview: %s", body_text.replace("\n", " ")[:200])
                        except Exception:
                            pass
                        if "/challenge/" not in new_cur and (
                            "myaccount.google.com" in new_cur or "apppasswords" in new_cur
                        ):
                            self._log.info("reauth: password accepted, advanced to app passwords")
                            return None  # signal to caller: continue with create()
                        if "/challenge/pwd" in new_cur:
                            # still on password page — password may be wrong or form didn't submit
                            self._log.warning("reauth: still on password challenge after submission")
                            # check if there's an error on the page
                            try:
                                err_el = await page.query_selector('[data-error], .o6cuMc, .dBSQfb')
                                if err_el:
                                    err_text = await err_el.inner_text()
                                    self._log.warning("reauth: error on page: %s", err_text[:100])
                            except Exception:
                                pass
                            return {"status": "REAUTH_REQUIRED", "detail": "password_may_be_wrong", "page": page}
                        if "/challenge/totp" in new_cur or "/challenge/sms" in new_cur:
                            self._log.info("reauth: 2FA challenge appeared after password")
                            return {"status": "REAUTH_2FA_REQUIRED", "detail": "challenge_page", "page": page}
                except Exception as e:
                    self._log.warning("reauth: password entry failed: %s", e)
                return {"status": "REAUTH_REQUIRED", "detail": "password_needed", "page": page}
        # ponytail: TOTP/2FA challenge — needs re-authentication, not password
        if "/challenge/totp" in cur or "/challenge/sms" in cur:
            self._log.info("reauth: 2FA challenge page (no password field)")
            return {"status": "REAUTH_2FA_REQUIRED", "detail": "challenge_page", "page": page}
        # generic /challenge/ page — might be password or unknown
        if "/challenge/" in cur:
            self._log.info("reauth: unknown challenge page, no password field found")
            return {"status": "REAUTH_2FA_REQUIRED", "detail": "unknown_challenge", "page": page}
        return None

    async def _detect_block(self, page: Page) -> dict | None:
        content = await page.content()
        if "not available" in content.lower():
            return await self._fail("APP_PASSWORDS_NOT_AVAILABLE", page)
        if "workspace" in content.lower() and "admin" in content.lower():
            return await self._fail("WORKSPACE_ADMIN_RESTRICTED", page)
        if "app passwords" not in content.lower():
            return await self._fail("APP_PASSWORDS_PAGE_FAILED", page)
        return None

    async def _fail(self, status: str, page: Page, detail: str = "") -> dict:
        return {"status": status, "detail": detail, "page": page}

    async def _random_delay(self, longer: bool = False) -> None:
        ms = random.randint(1000, 2000) if not longer else random.randint(2000, 4000)
        await asyncio.sleep(ms / 1000)

    async def _jitter(self, lo: int, hi: int) -> None:
        await asyncio.sleep(random.randint(lo, hi) / 1000)