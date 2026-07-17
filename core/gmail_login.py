from __future__ import annotations

import asyncio
import random
import secrets
import string
import time
import logging
from typing import Optional

logger = logging.getLogger("gmail_login")

from playwright.async_api import Page

from constants import GOOGLE_URLS
from core.captcha_solver import extract_sitekey, inject_token, solve_recaptcha


class GmailLogin:

    def __init__(self, settings: Optional[dict] = None, running_flag=None):
        self._settings = settings or {}
        self._account = None
        self._running_flag = running_flag or (lambda: True)
        self._min_delay: int = self._settings.get("min_delay", 30)
        self._max_delay: int = self._settings.get("max_delay", 120)
        self._captcha_api_key: str = self._settings.get("captcha_api_key", "") or ""
        self._captcha_provider: str = self._settings.get("captcha_provider", "2captcha")
        logger.info("GmailLogin initialized: provider=%s, key_configured=%s",
                     self._captcha_provider, bool(self._captcha_api_key))

    async def login(self, page: Page, email: str, password: str, account=None) -> dict:
        self._account = account
        url = GOOGLE_URLS["LOGIN"]
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception:
            try:
                await page.goto(url, wait_until="load", timeout=60000)
            except Exception as e:
                logger.error("goto failed: %s", e)
                return await self._fail("NAVIGATION_FAILED", page, str(e))

        # warm-session check: already logged in -> skip to post-login
        cur = page.url.lower()
        if any(u in cur for u in (
            "myaccount.google.com", "mail.google.com",
            "accounts.google.com/signin/v2/", "accounts.google.com/signinoptions",
        )):
            logger.info("warm session detected (already logged in) for %s", email)
            return {"status": "LOGGED_IN", "detail": "warm_session", "page": page}

        # --- email step ---
        # Google's v3 signin page lazy-renders #identifierId via JS after
        # domcontentloaded; prefer the id selector (mounts earlier than the
        # generic [type=email] query which only resolves once the form is live).
        try:
            email_input = await page.wait_for_selector(
                '#identifierId, input[type="email"]', timeout=45000
            )
        except Exception as e:
            try:
                cur_url = page.url
                title = await page.title()
                html = await page.content()
                snippet = html[:800].replace("\n", " ")
            except Exception:
                cur_url = title = snippet = "?"
            logger.error(
                "email field timeout: url=%s title=%s snippet=%s err=%s",
                cur_url, title, snippet, e
            )
            return await self._fail("EMAIL_FIELD_NOT_FOUND", page, str(e))
        if not email_input:
            return await self._fail("EMAIL_FIELD_NOT_FOUND", page)
        await self._type_like_human(email_input, email)
        await self._click_next(page)

        # --- detect errors post-email ---
        error = await self._detect_post_email_errors(page)
        if error:
            return error

        # --- password step ---
        try:
            password_input = await page.wait_for_selector(
                'input[name="Passwd"], input[type="password"]', timeout=45000
            )
        except Exception as e:
            try:
                cur_url = page.url
                title = await page.title()
                html = await page.content()
                snippet = html[:800].replace("\n", " ")
            except Exception:
                cur_url = title = snippet = "?"
            logger.error(
                "password field timeout: url=%s title=%s snippet=%s err=%s",
                cur_url, title, snippet, e
            )
            return await self._fail("PASSWORD_FIELD_NOT_FOUND", page, str(e))
        if not password_input:
            return await self._fail("PASSWORD_FIELD_NOT_FOUND", page)
        await self._type_like_human(password_input, password)
        await self._click_next(page)
        await self._random_delay(longer=True)

        # --- recovery email confirmation (may appear after password) ---
        rec_result = await self._handle_recovery_confirm(page, account)
        if rec_result:
            return rec_result

        # --- detect post-login state ---
        return await self._detect_post_login_state(page)

    async def _handle_recovery_confirm(self, page: Page, account) -> dict | None:
        """Google may ask to confirm the recovery email mid-login.

        Shows a partial recovery address and either:
          (a) a text input to type the full recovery email, or
          (b) a 'Confirm' / 'Yes' button when it already knows it.
        Auto-fills using account.recovery_email when available.
        Returns a result dict only if it acted and the flow resolved
        (success -> 2FA or LOGGED_IN), else None to continue normal flow.
        """
        html = await page.content()
        is_recovery_step = (
            "recovery email" in html.lower()
            or "confirm your recovery" in html.lower()
            or "recovery address" in html.lower()
        )
        if not is_recovery_step:
            return None

        # case (a): type the full recovery email into a text field
        email_field = await page.query_selector('input[type="email"]')
        if email_field and account.has_recovery_email:
            await self._type_like_human(email_field, account.recovery_email)
            await self._click_next(page)
            await self._random_delay()
            # re-check: might now be at 2FA or logged in
            if await self._detect_2fa(page):
                return {"status": "2FA_REQUIRED", "page": page}
            if await self._detect_logged_in(page):
                return {"status": "LOGGED_IN", "page": page}
            return None

        # case (b): confirm button (Google already knows the address)
        confirm = await page.query_selector(
            'button:has-text("Confirm"), button:has-text("Yes"), '
            'button:has-text("Continue"), div[role="button"]:has-text("Confirm")'
        )
        if confirm:
            await confirm.click()
            await self._random_delay()
            if await self._detect_2fa(page):
                return {"status": "2FA_REQUIRED", "page": page}
            if await self._detect_logged_in(page):
                return {"status": "LOGGED_IN", "page": page}
            return None

        # recovery step present but we can't act (no recovery email / unknown UI)
        if not account.has_recovery_email:
            return {"status": "RECOVERY_CONFIRM_REQUIRED", "page": page}
        return None

    async def _type_like_human(self, field, text: str) -> None:
        await field.click()
        await self._jitter(50, 150)
        await field.fill("")
        for ch in text:
            await field.press(ch)
            await asyncio.sleep(random.uniform(0.05, 0.12))

    async def _click_next(self, page: Page) -> None:
        next_btn = await page.wait_for_selector(
            'button:has-text("Next"), button:has-text("Далее"), '
            'button:has-text("Weiter"), button:has-text("Suivant"), '
            'div[role="button"]:has-text("Next")',
            timeout=10000,
        )
        if next_btn:
            await next_btn.click()
        await self._random_delay()

    async def _detect_post_email_errors(self, page: Page) -> dict | None:
        msg = await self._grab_error_text(page)
        if msg:
            if "couldn't find" in msg.lower() or "account not found" in msg.lower():
                return await self._fail("ACCOUNT_NOT_FOUND", page, msg)
        if await self._detect_captcha(page):
            logger.warning("captcha detected after email, waiting for manual solve...")
            if not await self._wait_for_captcha(page):
                return await self._fail("CAPTCHA_DETECTED", page)
            logger.info("captcha resolved, continuing")
        return None

    async def _detect_post_login_state(self, page: Page) -> dict:
        msg = await self._grab_error_text(page)
        if msg:
            if "wrong password" in msg.lower() or "incorrect password" in msg.lower():
                return await self._fail("WRONG_PASSWORD", page, msg)
            if "disabled" in msg.lower() or "deactivated" in msg.lower():
                return await self._fail("ACCOUNT_DISABLED", page, msg)
            if "unusual" in msg.lower() or "verify" in msg.lower():
                return await self._fail("UNUSUAL_ACTIVITY", page, msg)

        # handle non-blocking info pages (password changed, new device, etc.)
        if await self._handle_info_page(page):
            # re-evaluate after Continue click
            if await self._detect_2fa(page):
                return {"status": "2FA_REQUIRED", "page": page}
            if await self._detect_logged_in(page):
                return {"status": "LOGGED_IN", "page": page}

        if await self._detect_captcha(page):
            logger.warning("captcha detected after password, waiting for manual solve...")
            if not await self._wait_for_captcha(page):
                return await self._fail("CAPTCHA_DETECTED", page)
            logger.info("captcha resolved after password, rechecking state")

        # forced password change (Google requires a new password)
        if await self._handle_password_change(page, self._account):
            if await self._detect_2fa(page):
                return {"status": "2FA_REQUIRED", "page": page}
            if await self._detect_logged_in(page):
                return {"status": "LOGGED_IN", "page": page}

        # check for 2FA prompt
        if await self._detect_2fa(page):
            return {"status": "2FA_REQUIRED", "page": page}

        # success: look for profile avatar or gmail presence
        if await self._detect_logged_in(page):
            return {"status": "LOGGED_IN", "page": page}

        return await self._fail("UNKNOWN_STATE", page)

    @staticmethod
    def _generate_password(length: int = 16) -> str:
        """Generate a strong password: upper, lower, digits, symbols."""
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        while True:
            pw = "".join(secrets.choice(alphabet) for _ in range(length))
            if (any(c.islower() for c in pw) and any(c.isupper() for c in pw)
                    and any(c.isdigit() for c in pw)
                    and any(c in "!@#$%^&*" for c in pw)):
                return pw

    async def _handle_password_change(self, page: Page, account) -> bool:
        """Detect Google's forced password-change page, set a new password,
        and persist it to the account. Returns True if it acted."""
        html = (await page.content()).lower()
        cur = page.url.lower()
        change_markers = [
            "change your password", "create a new password",
            "update your password", "create a strong password",
            "choose a strong password", "your password was compromised",
        ]
        url_markers = ["changepassword", "speedbump/changepassword", "changepw"]
        is_change = (any(m in html for m in change_markers)
                     or any(m in cur for m in url_markers))
        if not is_change:
            return False

        # find the two password fields (new + confirm)
        pw_fields = await page.query_selector_all(
            'input[type="password"]:not([aria-hidden="true"])'
        )
        visible = []
        for f in pw_fields:
            try:
                if await f.is_visible():
                    visible.append(f)
            except Exception:
                pass
        if len(visible) < 1:
            logger.warning("password-change page detected but no visible field")
            return False

        # use the user-configured password if set, else auto-generate a strong one
        new_pw = self._settings.get("change_password_value", "") or self._generate_password()
        logger.info("forced password change detected for %s, setting new password (configured=%s)",
                     getattr(account, "email", "?"),
                     bool(self._settings.get("change_password_value", "")))
        try:
            await self._type_like_human(visible[0], new_pw)
            if len(visible) > 1:
                await self._type_like_human(visible[1], new_pw)
            await self._click_next(page)
            await self._random_delay(longer=True)
        except Exception as e:
            logger.error("failed to submit new password: %s", e)
            return False

        # persist the new password to the account object (saved by caller)
        if account is not None:
            account.password = new_pw
            account.error_message = "password_changed"
            logger.info("account %s password updated and will be saved",
                         getattr(account, "email", "?"))
        return True

    async def _handle_info_page(self, page: Page) -> bool:
        """Detect and dismiss non-blocking Google info pages after login.

        Returns True if it acted (clicked Continue etc.), caller should re-check state.
        """
        html = await page.content()
        info_markers = [
            "your password was changed",
            "password was changed",
            "you recently changed your password",
            "new device",
            "signed in on a new device",
        ]
        if not any(m in html.lower() for m in info_markers):
            return False
        btn = await page.query_selector(
            'button:has-text("Continue"), '
            'button:has-text("Got it"), '
            'button:has-text("OK"), '
            'a:has-text("Continue")'
        )
        if btn:
            logger.info("dismissing info page: %s",
                        next((m for m in info_markers if m in html.lower()), "?"))
            await btn.click()
            await self._random_delay(longer=True)
            return True
        return False

    async def _detect_logged_in(self, page: Page) -> bool:
        selectors = [
            'a[href*="myaccount.google.com"]',
            'img[aria-label*="Google Account"]',
            'a[aria-label*="Google Account"]',
            'a[href*="mail.google.com"]',
        ]
        for sel in selectors:
            if await self._visible(page, sel):
                return True
        return "myaccount.google.com" in page.url or "mail.google.com" in page.url

    async def _detect_2fa(self, page: Page) -> bool:
        markers = [
            'input[type="tel"]',  # TOTP/SMS code input
            'input[inputmode="numeric"]',
            "Enter the code",
            "Verification code",
            "2-Step Verification",
            "Google Authenticator",
            "authenticator app",
            "Confirm your recovery",
            "check your phone",
            "Google prompt",
        ]
        html = await page.content()
        for marker in markers:
            if marker in html:
                return True
        return False

    async def _detect_captcha(self, page: Page) -> bool:
        # ponytail: password challenge page is not a captcha
        cur = page.url
        if "/challenge/pwd" in cur:
            return False
        # ponytail: real Google captcha uses recaptcha iframe or #ca element;
        # "challenge" alone is a false positive (signin/challenge/pwd URL).
        real_markers = [
            "recaptcha", "g-recaptcha", "not a robot", "/recaptcha",
            "confirm you're not a robot", "verify you're not a robot",
            "unusual traffic",
        ]
        html = await page.content()
        if any(s in html.lower() for s in real_markers):
            return True
        # explicit captcha container element
        if await page.query_selector('iframe[src*="recaptcha"], #ca, div.g-recaptcha'):
            return True
        return False

    async def _wait_for_captcha(self, page: Page, timeout: int = 120) -> bool:
        logger.info("waiting for captcha/challenge to resolve (timeout=%ds)", timeout)
        logger.debug("captcha_api_key configured: %s", bool(self._captcha_api_key))

        # ponytail: Google challenge pages sometimes auto-resolve after CloakBrowser
        # stealth checks complete; wait a moment before trying API
        await asyncio.sleep(3)

        # ponytail: try clicking "Verify" / expected challenge interaction buttons
        # before attempting API solve — may trigger reCAPTCHA to become ready
        challenge_btns = [
            'button:has-text("Verify")',
            'button:has-text("Try again")',
            'iframe[title*="recaptcha"]',
            'iframe[title*="challenge"]',
        ]
        for sel in challenge_btns:
            el = await page.query_selector(sel)
            if el:
                try:
                    await el.click()
                    logger.info("clicked challenge button: %s", sel)
                    await asyncio.sleep(2)
                except Exception:
                    pass

        # ── automated solving when API key is configured ──
        if self._captcha_api_key:
            # ponytail: Google sign-in pages use Enterprise reCAPTCHA — try that first
            is_google_url = "google.com" in page.url or "accounts.google.com" in page.url
            sitekey = await extract_sitekey(page)
            if sitekey:
                # 2captcha has distinct enterprise/standard types (Google login uses
                # Enterprise, so try that first); omocaptcha has ONE type, so the
                # enterprise flag is ignored there — no duplicate calls.
                is_2captcha = self._captcha_provider == "2captcha"
                # capture browser user-agent + cookies for IP-consistent solving
                ua = await page.evaluate("navigator.userAgent") if is_2captcha else ""
                ck = ""
                if is_2captcha:
                    try:
                        raw = await page.context.cookies()
                        ck = "; ".join(f"{c['name']}={c['value']}" for c in raw)
                    except Exception:
                        pass
                proxy_str = self._account.proxy if self._account and self._account.proxy else ""
                for attempt in range(3):
                    if not self._running_flag():
                        logger.info("captcha solve aborted (stop requested)")
                        return False
                    if attempt > 0:
                        await asyncio.sleep(3)
                    logger.info(
                        "solving captcha via %s (attempt %d/3, sitekey=%s, url=%s)",
                        self._captcha_provider, attempt + 1, sitekey, page.url,
                    )
                    token = solve_recaptcha(
                        sitekey, page.url,
                        self._captcha_api_key,
                        provider=self._captcha_provider,
                        timeout=120,
                        enterprise=(is_2captcha and is_google_url),
                        user_agent=ua, cookies=ck, proxy=proxy_str,
                    )
                    if not token and is_2captcha:
                        # flip enterprise/standard on 2captcha only
                        logger.info("retrying with alternate 2captcha task type...")
                        token = solve_recaptcha(
                            sitekey, page.url,
                            self._captcha_api_key,
                            provider=self._captcha_provider,
                            timeout=120,
                            enterprise=(not (is_google_url)),
                            user_agent=ua, cookies=ck, proxy=proxy_str,
                        )
                    if token:
                        logger.info("token received (%d chars), injecting...", len(token))
                        await inject_token(page, token)
                        await asyncio.sleep(2)
                        # try clicking submit/next buttons
                        verify = await page.query_selector(
                            'button:has-text("Next"):not([disabled]), '
                            'button:has-text("Verify"):not([disabled]), '
                            'button:has-text("Submit"):not([disabled]), '
                            'button:has-text("Continue"):not([disabled]), '
                            'button[aria-label*="Verify"]:not([disabled]), '
                            'div[role="button"]:has-text("Next"):not([disabled]), '
                            '#recaptcha-verify-button:not([disabled])'
                        )
                        if verify:
                            await verify.click()
                            logger.info("clicked submit/next button after token injection")
                        else:
                            # fallback: try submitting the nearest form
                            await page.evaluate(
                                """() => {
                                const forms = document.querySelectorAll('form');
                                for (const f of forms) {
                                    try { f.dispatchEvent(new Event('submit', {bubbles:true,cancelable:true})); } catch(e) {}
                                }
                            }"""
                            )
                            logger.info("no enabled button found, tried form submit fallback")
                        # wait up to 10s for Google to process the token and redirect
                        for _ in range(10):
                            await asyncio.sleep(1)
                            if not self._running_flag():
                                return False
                            if not await self._detect_captcha(page):
                                logger.info("captcha solved automatically")
                                return True
                            cur_url = page.url
                            if "challenge" not in cur_url and "recaptcha" not in cur_url:
                                logger.info("captcha resolved (navigated away)")
                                return True
                logger.warning("auto-solve failed after 3 attempts")
            else:
                logger.warning("no sitekey found on page — challenge may be Google's own "
                               "behavioral check (CloakBrowser should resolve it)")

        # ── manual / stealth-wait fallback ──
        deadline = time.monotonic() + timeout
        logger.warning("waiting up to %ds for challenge to resolve...", timeout)
        while time.monotonic() < deadline:
            if not self._running_flag():
                logger.info("captcha wait aborted (stop requested)")
                return False
            await asyncio.sleep(3)
            if not await self._detect_captcha(page):
                logger.info("challenge page resolved (captcha markers gone)")
                return True
            cur = page.url
            if "challenge" not in cur and "recaptcha" not in cur:
                logger.info("challenge page resolved (navigated away from challenge URL)")
                return True
            # ponytail: try clicking any new Verify button that appeared
            verify_btn = await page.query_selector(
                'button:has-text("Verify"), button:has-text("Try again")'
            )
            if verify_btn:
                try:
                    await verify_btn.click()
                    logger.info("clicked verify during fallback wait")
                    await asyncio.sleep(2)
                except Exception:
                    pass
        logger.warning("challenge not resolved within %ds", timeout)
        return False

    async def _grab_error_text(self, page: Page) -> Optional[str]:
        selectors = [
            '[role="alert"]',
            '.error-msg',
            '[jsname="B34EJ"]',
            'div[jsname="B34EJ"]',
            '[class*="error"]',
        ]
        for sel in selectors:
            el = await self._visible(page, sel)
            if el:
                text = await el.text_content()
                if text and len(text.strip()) > 3:
                    return text.strip()
        return None

    async def _fail(self, status: str, page: Page, detail: str = "") -> dict:
        try:
            url = page.url if page else "?"
        except Exception:
            url = "?"
        logger.warning("login step failed: status=%s detail=%s url=%s", status, detail, url)
        return {"status": status, "detail": detail, "page": page}

    async def _random_delay(self, longer: bool = False) -> None:
        lo = self._min_delay if not longer else self._max_delay // 2
        hi = self._max_delay if not longer else self._max_delay
        await asyncio.sleep(random.randint(lo, hi) / 1000)

    async def _jitter(self, lo: int, hi: int) -> None:
        await asyncio.sleep(random.randint(lo, hi) / 1000)

    @staticmethod
    async def _visible(page: Page, selector: str):
        try:
            el = await page.wait_for_selector(selector, state="attached", timeout=2000)
            return el
        except Exception:
            return None