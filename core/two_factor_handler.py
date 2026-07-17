from __future__ import annotations

import asyncio
import logging
import random
from typing import Optional

from playwright.async_api import Page

from models import Account
from core.totp import current_code, normalize_secret, is_available

try:
    import pyotp
    _PYOTP_AVAILABLE = True
except ImportError:
    _PYOTP_AVAILABLE = False


class TwoFactorHandler:

    def __init__(self, settings: Optional[dict] = None):
        self._settings = settings or {}
        self._log = logging.getLogger("two_factor_handler")

    async def handle(self, page: Page, account: Account) -> dict:
        cur = page.url.lower()
        self._log.info("2FA handle: url=%s, totp_secret=%s", cur[-80:], "set" if account.has_2fa_secret else "none")
        if "/challenge/" not in cur and any(u in cur for u in (
            "myaccount.google.com", "mail.google.com",
            "accounts.google.com/signinoptions", "speedbump", "changepassword",
        )):
            self._log.info("2FA not needed (post-login url)")
            return {"status": "2FA_NOT_NEEDED", "page": page}

        ttype = await self._detect_type(page)
        self._log.info("2FA detected type=%s, has_secret=%s, pyotp=%s", ttype, account.has_2fa_secret, _PYOTP_AVAILABLE)

        # ponytail: dump page title + key text for debugging challenge pages
        try:
            title = await page.title()
            body_text = (await page.inner_text("body"))[:500]
            self._log.info("challenge page title=%s, body_preview=%s", title, body_text.replace("\n", " ")[:200])
            # log ALL buttons and links so we know what actions Google offers
            buttons = await page.query_selector_all('button, div[role="button"], a[href]')
            btn_texts = []
            for b in buttons[:15]:
                try:
                    t = (await b.text_content() or "").strip().replace("\n", " ")[:60]
                    if t:
                        btn_texts.append(t)
                except Exception:
                    pass
            if btn_texts:
                self._log.info("challenge page buttons/links: %s", btn_texts)
        except Exception:
            pass

        if ttype == "TOTP" and account.has_2fa_secret and _PYOTP_AVAILABLE:
            return await self._handle_totp_auto(page, account)
        ...

        if ttype == "TOTP" and account.has_2fa_secret and not _PYOTP_AVAILABLE:
            return {
                "status": "2FA_REQUIRED",
                "type": "TOTP",
                "action": "MANUAL_REQUIRED",
                "reason": "pyotp_not_installed",
                "secret": account.totp_secret,
            }

        if ttype == "SMS":
            # ponytail: re-auth challenge pages on app passwords often show phone
            # verification by default. If account has TOTP secret, try clicking
            # "Try another way" to switch to authenticator app / TOTP challenge.
            if account.has_2fa_secret and _PYOTP_AVAILABLE and "/challenge/" in cur:
                self._log.info("SMS on challenge page, attempting to switch to TOTP")
                switched = await self._try_switch_to_totp(page)
                if switched:
                    self._log.info("switched to TOTP via 'Try another way'")
                    return await self._handle_totp_auto(page, account)
                self._log.info("could not switch to TOTP, trying Google Prompt wait")
            # ponytail: may be a Google Prompt or phone verification — poll for redirect
            return await self._handle_sms(page, account)

        if ttype == "GOOGLE_PROMPT":
            return await self._handle_google_prompt(page, account)

        return {
            "status": "2FA_REQUIRED",
            "type": ttype,
            "action": "MANUAL_REQUIRED",
            "detail": f"unknown_2fa_type: {ttype}",
        }

    async def _detect_type(self, page: Page) -> str:
        html = await page.content()

        # modern Google 2FA page uses inputmode="numeric", older uses type="tel"
        otp_fields = await page.query_selector_all(
            'input[type="tel"], input[inputmode="numeric"], '
            'input[autocomplete="one-time-code"]'
        )
        has_otp_field = len(otp_fields) > 0
        self._log.info("detect_type: otp_fields=%d, url=%s", len(otp_fields), page.url[-60:])

        # check for TOTP: verification code input + authenticator app context
        if has_otp_field and (
            "Enter the code" in html
            or "Verification code" in html
            or "Google Authenticator" in html
            or "authenticator app" in html.lower()
            or "2-Step Verification" in html
        ):
            return "TOTP"

        if "phone" in html.lower() and "text" in html.lower():
            return "SMS"
        if "SMS" in html or "text message" in html.lower():
            return "SMS"

        # google prompt
        if "Google prompt" in html or "check your phone" in html.lower():
            return "GOOGLE_PROMPT"

        if "recovery email" in html.lower():
            return "RECOVERY_EMAIL"

        if "backup" in html.lower() and "code" in html.lower():
            return "BACKUP_CODES"

        if has_otp_field:
            return "TOTP"

        return "UNKNOWN"

    async def _handle_totp_auto(self, page: Page, account: Account) -> dict:
        secret = normalize_secret(account.totp_secret)
        try:
            code = pyotp.TOTP(secret).now()
        except Exception as e:
            self._log.error("totp code gen failed: %s", e)
            return {"status": "2FA_FAILED", "detail": "invalid_totp_secret"}
        # ponytail: try multiple selectors for the OTP input
        otp_selectors = [
            'input[type="tel"]',
            'input[inputmode="numeric"]',
            'input[autocomplete="one-time-code"]',
            'input[name*="code"]',
            'input[name*="otp"]',
            'input[id*="code"]',
            'input[id*="otp"]',
            'input[class*="code"]',
            'input[class*="otp"]',
        ]
        self._log.info("totp: code=%s, finding field...", code)
        field = None
        for sel in otp_selectors:
            field = await page.wait_for_selector(sel, timeout=3000)
            if field:
                self._log.info("totp: found field with selector=%s", sel)
                break
        if not field:
            self._log.error("totp: field not found after all selectors")
            return {"status": "2FA_FAILED", "detail": "totp_field_not_found"}

        await field.click()
        await asyncio.sleep(random.uniform(0.1, 0.3))
        await field.fill("")
        # ponytail: type each digit individually for proper JS event triggering
        for ch in code:
            await field.press(ch)
            await asyncio.sleep(random.uniform(0.05, 0.12))
        # ponytail: new Google 2FA often needs explicit Next after TOTP entry
        await asyncio.sleep(random.uniform(0.5, 1.0))
        await self._click_confirm(page)
        # ponytail: 2FA success = we advance PAST the code-entry page. The next
        # page may be myaccount OR an interstitial (forced password change,
        # consent, "verify it's you"). Requiring a myaccount redirect wrongly
        # failed the flow when Google routed to speedbump/changepassword.
        for _ in range(30):
            await asyncio.sleep(0.5)
            still = await self._still_on_2fa(page)
            if not still:
                self._log.info("totp: 2FA page navigated away")
                return {"status": "2FA_COMPLETE", "page": page}
        self._log.warning("totp: still on 2fa after 15s, retry click")
        # fallback: try clicking Next/Verify if auto-submit didn't fire
        await self._click_confirm(page)
        await asyncio.sleep(random.uniform(1.5, 3.0))
        if not await self._still_on_2fa(page):
            self._log.info("totp: 2FA complete after retry click")
            return {"status": "2FA_COMPLETE", "page": page}
        self._log.error("totp: 2FA code not accepted")
        return {"status": "2FA_FAILED", "detail": "totp_code_not_accepted"}

    async def _still_on_2fa(self, page: Page) -> bool:
        """True while the OTP code-entry field is still visible (2FA not passed).
        Once Google accepts the code it navigates away and the field vanishes —
        even if the destination is an interstitial like a password-change page."""
        cur = page.url.lower()
        # advanced to a clearly post-2FA page (but not a /challenge/ page)
        if "/challenge/" not in cur and any(u in cur for u in (
            "myaccount.google.com", "mail.google.com",
            "speedbump", "changepassword", "signinoptions",
        )):
            return False
        try:
            field = await page.query_selector(
                'input[type="tel"], input[inputmode="numeric"], '
                'input[autocomplete="one-time-code"]'
            )
        except Exception:
            # page navigated away -> execution context destroyed -> not on 2FA
            return False
        if not field:
            return False
        try:
            return await field.is_visible()
        except Exception:
            return True

    async def _handle_sms(self, page: Page, account: Account) -> dict:
        # poll for redirect (user enters code manually, we just wait)
        for _ in range(60):
            await asyncio.sleep(1)
            if await self._is_redirect_done(page):
                return {"status": "2FA_COMPLETE", "page": page}

        return {
            "status": "2FA_REQUIRED",
            "type": "SMS",
            "action": "MANUAL_REQUIRED",
            "detail": "sms_code_timeout_or_pending",
        }

    async def _handle_google_prompt(self, page: Page, account: Account) -> dict:
        for _ in range(60):
            await asyncio.sleep(2)
            if await self._is_redirect_done(page):
                return {"status": "2FA_COMPLETE", "page": page}

        return {
            "status": "2FA_REQUIRED",
            "type": "GOOGLE_PROMPT",
            "action": "MANUAL_REQUIRED",
            "detail": "prompt_timeout_or_pending",
        }

    async def _click_confirm(self, page: Page) -> None:
        selectors = [
            'button:has-text("Next")',
            'button:has-text("Verify")',
            'button:has-text("Confirm")',
            'div[role="button"]:has-text("Next")',
            'button:has-text("Далее")',
        ]
        for sel in selectors:
            btn = await page.query_selector(sel)
            if btn:
                await btn.click()
                return

    async def _try_switch_to_totp(self, page: Page) -> bool:
        """On a phone/SMS challenge page, try clicking 'Try another way' to
        reach the TOTP/authenticator-app option. Returns True if we
        successfully navigated to a TOTP input page."""
        try_switch_selectors = [
            'button:has-text("Try another way")',
            'button:has-text("Use another way")',
            'button:has-text("try another way")',
            'div[role="button"]:has-text("Try another way")',
            'a:has-text("Try another way")',
            'button:has-text("Show more options")',
        ]
        for sel in try_switch_selectors:
            btn = await page.query_selector(sel)
            if btn:
                self._log.info("found 'try another way' button: %s", sel)
                await btn.click()
                await asyncio.sleep(1.5)
                # now look for authenticator app option
                auth_selectors = [
                    'div[role="button"]:has-text("Google Authenticator")',
                    'button:has-text("authenticator")',
                    'div[role="button"]:has-text("authenticator")',
                    'a:has-text("authenticator")',
                    'button:has-text("Use your authenticator app")',
                    'div[role="option"]:has-text("authenticator")',
                ]
                for asel in auth_selectors:
                    auth_btn = await page.query_selector(asel)
                    if auth_btn:
                        self._log.info("found authenticator option: %s", asel)
                        await auth_btn.click()
                        await asyncio.sleep(1.5)
                        # check if we now have a TOTP input
                        return True
                # no explicit authenticator option — check if OTP field appeared
                otp = await page.query_selector(
                    'input[type="tel"], input[inputmode="numeric"]'
                )
                if otp:
                    return True
        return False

    async def _is_redirect_done(self, page: Page) -> bool:
        post_login_urls = [
            "myaccount.google.com",
            "mail.google.com",
            "accounts.google.com/signin/v2/",
            "accounts.google.com/signinoptions",
            "security.google.com",
        ]
        current = page.url
        return any(u in current for u in post_login_urls) and "challenge" not in current.lower()