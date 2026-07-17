from __future__ import annotations

import base64
import logging
import time
from typing import Optional

import requests

logger = logging.getLogger("captcha_solver")

BASE_URLS = {
    "2captcha": "https://api.2captcha.com",
    "omocaptcha": "https://api.omocaptcha.com",
}

TASK_PATHS = {
    "2captcha": ("/createTask", "/getTaskResult"),
    "omocaptcha": ("/v2/createTask", "/v2/getTaskResult"),
}


def _parse_proxy(proxy: str) -> dict | None:
    """Parse a proxy string (http://user:pass@host:port) into 2captcha fields."""
    if not proxy:
        return None
    try:
        from urllib.parse import urlparse
        p = urlparse(proxy if "://" in proxy else f"http://{proxy}")
        addr = p.hostname
        port = p.port or 80
        result = {"proxyType": p.scheme or "http", "proxyAddress": addr, "proxyPort": port}
        if p.username:
            result["proxyLogin"] = p.username
        if p.password:
            result["proxyPassword"] = p.password
        return result
    except Exception as e:
        logger.warning("failed to parse proxy '%s': %s", proxy, e)
        return None


def solve_recaptcha(
    sitekey: str,
    page_url: str,
    api_key: str,
    provider: str = "2captcha",
    timeout: int = 300,
    enterprise: bool = False,
    user_agent: str = "",
    cookies: str = "",
    proxy: str = "",
) -> Optional[str]:
    if not api_key:
        return None
    base = BASE_URLS.get(provider)
    paths = TASK_PATHS.get(provider)
    if not base or not paths:
        logger.error("unknown captcha provider: %s", provider)
        return None

    create_path, result_path = paths

    if provider == "2captcha":
        # 2captcha uses distinct enterprise/standard task types
        if proxy:
            task_type = "RecaptchaV2EnterpriseTask" if enterprise else "RecaptchaV2Task"
        else:
            task_type = "RecaptchaV2EnterpriseTaskProxyless" if enterprise else "RecaptchaV2TaskProxyless"
        token_field = "gRecaptchaResponse"
        poll_interval = 5
    else:
        task_type = "RecaptchaV2TokenTask"
        token_field = "gRecaptchaResponse"
        poll_interval = 3

    task = {
        "type": task_type,
        "websiteURL": page_url,
        "websiteKey": sitekey,
    }
    # For 2captcha Enterprise tasks on Google sign-in, pass the browser's
    # userAgent and cookies so the solving worker matches — otherwise Google
    # detects the IP mismatch and rejects the token with "Something went wrong".
    # For 2captcha Enterprise tasks on Google sign-in, pass the browser's
    # userAgent and cookies so the solving worker matches — otherwise Google
    # detects the IP mismatch and rejects the token with "Something went wrong".
    if provider == "2captcha" and enterprise:
        if user_agent:
            task["userAgent"] = user_agent
        if cookies:
            task["cookies"] = cookies
    # For accounts with proxies, pass proxy fields so 2captcha worker uses
    # the same IP as the browser — critical for Google sign-in IP matching.
    if provider == "2captcha" and proxy:
        pp = _parse_proxy(proxy)
        if pp:
            task.update(pp)

    payload = {
        "clientKey": api_key,
        "task": task,
    }

    try:
        r = requests.post(f"{base}{create_path}", json=payload, timeout=30)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        logger.error("captcha createTask failed: %s", e)
        return None

    if data.get("errorId", 0) != 0:
        code = data.get("errorCode")
        desc = data.get("errorDescription")
        logger.error("captcha API error: %s - %s", code, desc)
        if code == "ERROR_TASK_IS_MAINTENANCE":
            logger.error(
                "PROVIDER '%s' reCAPTCHA solver is UNDER MAINTENANCE. "
                "Switch provider (Settings -> CAPTCHA -> 2Captcha) or retry later.",
                provider,
            )
        elif code in ("ERROR_KEY_DOES_NOT_EXIST", "ERROR_WRONG_USER_KEY", "ERROR_ZERO_BALANCE"):
            logger.error(
                "PROVIDER '%s' API key problem (%s). Check the key/balance in Settings.",
                provider, code,
            )
        return None

    task_id = data.get("taskId")
    if not task_id:
        logger.error("no taskId in response")
        return None

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(poll_interval)
        try:
            r = requests.post(
                f"{base}{result_path}",
                json={"clientKey": api_key, "taskId": task_id},
                timeout=30,
            )
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            logger.warning("captcha poll error: %s", e)
            continue

        if data.get("errorId", 0) != 0:
            logger.error("captcha poll API error: %s", data)
            return None

        status = data.get("status")
        if status == "ready":
            solution = data.get("solution", {}) or {}
            token = solution.get(token_field)
            if token:
                logger.info(
                    "captcha solved (task %s, provider %s)", task_id, provider
                )
                return token
            logger.error("captcha ready but no token in solution: %s", solution)
            return None
        if status == "fail":
            logger.error("captcha task failed (task %s)", task_id)
            return None

    logger.warning("captcha timeout after %ds", timeout)
    return None


async def extract_sitekey(page) -> Optional[str]:
    try:
        import playwright.async_api
        if not isinstance(page, playwright.async_api.Page):
            return None
    except ImportError:
        pass
    try:
        sitekey = await page.evaluate("""() => {
            const el = document.querySelector('[data-sitekey]');
            if (el) return el.getAttribute('data-sitekey');
            const iframe = document.querySelector('iframe[src*="recaptcha"]');
            if (iframe) {
                const m = iframe.src.match(/[?&]k=([^&]+)/);
                if (m) return m[1];
            }
            const qs = new URLSearchParams(window.location.search);
            const k = qs.get('k');
            if (k) return k;
            const scripts = document.querySelectorAll('script:not([src])');
            for (const s of scripts) {
                const m = s.textContent.match(/['\"]sitekey['\"]\\s*:\\s*['\"]([^'\"]+)['\"]/);
                if (m) return m[1];
            }
            return null;
        }""")
        if sitekey:
            return sitekey
    except Exception as e:
        logger.warning("failed to extract sitekey via JS: %s", e)

    # ponytail: fallback — scan raw HTML via Python for reCAPTCHA parameters
    try:
        import re
        html = await page.content()
        if html:
            patterns = [
                r'["\']sitekey["\']\s*:\s*["\']([^"\']+)["\']',
                r'data-sitekey=["\']([^"\']+)["\']',
                r'[?&]k=([^&\s"\'<]+)',
            ]
            for p in patterns:
                m = re.search(p, html)
                if m:
                    return m.group(1)
    except Exception as e:
        logger.warning("failed to extract sitekey from HTML: %s", e)

    # ponytail: well-known Google sign-in reCAPTCHA v2 sitekey
    logger.info("sitekey not found, trying known Google sign-in key")
    return "6Le-wvkSAAAAAPBMRTvw0Q4Muexq9bi0DJwx_mJ-"


async def inject_token(page, token: str) -> bool:
    # Google enforces Trusted Types, which blocks `innerHTML = ...`. Use
    # `.value` / `.textContent` (both allowed) to fill the response textarea(s),
    # then exhaustively walk the reCAPTCHA client tree for callbacks, AND try
    # grecaptcha.enterprise.render/explicit calls as alternate paths.
    try:
        await page.evaluate(
            """(t) => {
            const fill = (el) => {
                if (!el) return;
                try { el.value = t; } catch (e) {}
                try { el.textContent = t; } catch (e) {}
                el.style.display = '';
            };
            const textarea = document.getElementById('g-recaptcha-response');
            fill(textarea);
            const forceDispatch = (el, name) => {
                if (!el) return;
                el.dispatchEvent(new Event(name, {bubbles: true}));
            };

            const walk = (obj, depth) => {
                if (!obj || typeof obj !== 'object' || depth > 6) return;
                try {
                    Object.getOwnPropertyNames(obj).forEach(key => {
                        try {
                            const val = obj[key];
                            if (key === 'callback' && typeof val === 'function') {
                                try { val(t); } catch (e) {}
                            }
                            walk(val, depth + 1);
                        } catch (e) {}
                    });
                } catch (e) {}
            };
            // walk EVERY ___grecaptcha_cfg entry exhaustively
            Object.keys(window).forEach(k => {
                if (k.startsWith('___grecaptcha_cfg')) walk(window[k], 0);
            });

            // try grecaptcha.enterprise.render as an alternative (Google sign-in
            // uses the enterprise API internally)
            try {
                const gr = window.grecaptcha;
                if (gr && gr.enterprise) {
                    const ee = gr.enterprise;
                    try { ee.render(document.querySelector('[data-sitekey]') || document.querySelector('.g-recaptcha')); } catch (e) {}
                    try { ee.execute(); } catch (e) {}
                    try { ee.reset(); } catch (e) {}
                }
                if (gr) {
                    try { gr.render(document.querySelector('[data-sitekey]')); } catch (e) {}
                    try { gr.execute(); } catch (e) {}
                    try { gr.reset(); } catch (e) {}
                }
            } catch (e) {}

            // also try direct DOM events on the textarea to trigger Google's response handler
            forceDispatch(textarea, 'change');
            forceDispatch(textarea, 'input');
        }""",
            token,
        )
        return True
    except Exception as e:
        logger.warning("failed to inject captcha token: %s", e)
        return False
