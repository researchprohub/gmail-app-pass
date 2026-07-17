from __future__ import annotations

import asyncio
import random
from typing import Optional

from playwright.async_api import Page

from constants import GOOGLE_URLS

RANDOM_FIRST_NAMES = [
    "James", "John", "Robert", "Michael", "William", "David", "Richard",
    "Joseph", "Thomas", "Charles", "Mary", "Patricia", "Jennifer", "Linda",
    "Barbara", "Elizabeth", "Susan", "Jessica", "Sarah", "Karen", "Emily",
    "Daniel", "Matthew", "Anthony", "Mark", "Donald", "Steven", "Paul",
    "Andrew", "Joshua", "Kenneth", "Kevin", "Brian", "George", "Edward",
]
RANDOM_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Anderson", "Taylor", "Thomas",
    "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White",
    "Harris", "Clark", "Lewis", "Robinson", "Walker", "Young", "Allen",
    "King", "Wright", "Scott", "Torres", "Hill", "Green", "Adams",
]


class ProfileEditor:

    def __init__(self, settings: Optional[dict] = None):
        self._settings = settings or {}
        self._counter = 0

    async def change_profile_photo(self, page: Page, photo_path: str) -> dict:
        try:
            await page.goto(GOOGLE_URLS["PERSONAL_INFO"], wait_until="domcontentloaded")
            await self._random_delay()

            photo_el = await page.query_selector(
                'a[href*="profile-photo"], '
                'div[data-profile-photo], '
                'button[aria-label*="photo"], '
                'img[alt*="profile"]'
            )
            if not photo_el:
                return {"status": "PHOTO_ELEMENT_NOT_FOUND", "error": True}
            await photo_el.click()
            await self._random_delay(longer=True)

            file_input = await page.wait_for_selector(
                'input[type="file"]', timeout=10000
            )
            if not file_input:
                return {"status": "FILE_INPUT_NOT_FOUND", "error": True}
            await file_input.set_input_files(photo_path)
            await self._random_delay(longer=True)

            save_btn = await page.query_selector(
                'button:has-text("Save"), button:has-text("Done"), '
                'button:has-text("Set as profile")'
            )
            if save_btn:
                await save_btn.click()
                await self._random_delay()

            return {"status": "PHOTO_CHANGED", "error": False}
        except Exception as e:
            return {"status": "PHOTO_FAILED", "error": True, "detail": str(e)}

    async def change_display_name(self, page: Page, first_name: str, last_name: str) -> dict:
        try:
            await page.goto(GOOGLE_URLS["PERSONAL_INFO"], wait_until="domcontentloaded")
            await self._random_delay()

            name_section = await page.query_selector(
                'a[href*="name"], a[href*="Name"], '
                'div[data-name-section]'
            )
            if not name_section:
                return {"status": "NAME_SECTION_NOT_FOUND", "error": True}
            await name_section.click()
            await self._random_delay()

            first_input = await page.wait_for_selector(
                'input[name="firstName"], input[aria-label="First name"]',
                timeout=10000,
            )
            last_input = await page.wait_for_selector(
                'input[name="lastName"], input[aria-label="Last name"]',
                timeout=10000,
            )

            if first_input:
                await first_input.click()
                await self._jitter(50, 150)
                await first_input.fill("")
                await first_input.type(first_name, delay=random.randint(30, 80))
            if last_input:
                await last_input.click()
                await self._jitter(50, 150)
                await last_input.fill("")
                await last_input.type(last_name, delay=random.randint(30, 80))

            await self._random_delay()
            save_btn = await page.query_selector(
                'button:has-text("Save"), button:has-text("Done")'
            )
            if save_btn:
                await save_btn.click()
                await self._random_delay()

            return {"status": "NAME_CHANGED", "error": False}
        except Exception as e:
            return {"status": "NAME_FAILED", "error": True, "detail": str(e)}

    async def change_signature(self, page: Page, signature_html: str) -> dict:
        try:
            await page.goto(GOOGLE_URLS["GMAIL_SETTINGS"], wait_until="domcontentloaded")
            await self._random_delay(longer=True)
            await page.wait_for_timeout(3000)

            sig_editor = await page.query_selector(
                'div[aria-label*="Signature"], '
                'div[contenteditable="true"][role="textbox"], '
                'div[g_editable="true"]'
            )
            if not sig_editor:
                return {"status": "SIGNATURE_EDITOR_NOT_FOUND", "error": True}

            await sig_editor.click()
            await self._jitter(100, 300)
            await sig_editor.fill("")

            await sig_editor.click()
            await page.evaluate(
                """(el, html) => { el.innerHTML = html; el.dispatchEvent(new Event('input')); }""",
                sig_editor, signature_html,
            )
            await self._random_delay()

            save_btn = await page.query_selector(
                'button:has-text("Save Changes"), '
                'button[guidedhelpid="save_changes_button"]'
            )
            if save_btn:
                await save_btn.click()
                await self._random_delay(longer=True)

            return {"status": "SIGNATURE_CHANGED", "error": False}
        except Exception as e:
            return {"status": "SIGNATURE_FAILED", "error": True, "detail": str(e)}

    async def set_reply_to(self, page: Page, reply_to_email: str) -> dict:
        try:
            await page.goto(GOOGLE_URLS["GMAIL_ACCOUNTS"], wait_until="domcontentloaded")
            await self._random_delay(longer=True)
            await page.wait_for_timeout(3000)

            edit_info = await page.query_selector(
                'span:has-text("edit info"), a:has-text("edit info"), '
                'button:has-text("edit info")'
            )
            if not edit_info:
                return {"status": "EDIT_INFO_NOT_FOUND", "error": True}
            await edit_info.click()
            await self._random_delay()

            reply_input = await page.wait_for_selector(
                'input[name="replyTo"], input[aria-label*="Reply-to"]',
                timeout=10000,
            )
            if not reply_input:
                return {"status": "REPLY_TO_FIELD_NOT_FOUND", "error": True}

            await reply_input.click()
            await self._jitter(50, 150)
            await reply_input.fill("")
            await reply_input.type(reply_to_email, delay=random.randint(20, 60))
            await self._random_delay()

            save_btn = await page.query_selector(
                'button:has-text("Save"), button:has-text("OK"), '
                'button:has-text("Save Changes")'
            )
            if save_btn:
                await save_btn.click()
                await self._random_delay()

            return {"status": "REPLY_TO_SET", "error": False}
        except Exception as e:
            return {"status": "REPLY_TO_FAILED", "error": True, "detail": str(e)}

    def resolve_template(self, template: str, account, profile_settings) -> str:
        """Replace template variables in a string."""
        import re

        self._counter += 1
        first = account.display_name_first or ""
        last = account.display_name_last or ""
        full = f"{first} {last}".strip()
        random_first = random.choice(RANDOM_FIRST_NAMES)
        random_last = random.choice(RANDOM_LAST_NAMES)

        replacements = {
            "{email}": account.email.split("@")[0] if account.email else "",
            "{name}": full or account.email.split("@")[0],
            "{first}": first,
            "{last}": last,
            "{phone}": "",
            "{company}": "",
            "{title}": "",
            "{website}": "",
            "{random_first}": random_first,
            "{random_last}": random_last,
            "{counter}": str(self._counter),
        }
        for key, val in replacements.items():
            template = template.replace(key, val)
        return template

    async def apply_batch(self, page, account, profile_settings) -> dict:
        """Apply all enabled profile changes to one account."""
        results = {}

        if profile_settings.change_photo and profile_settings.photo_path:
            results["photo"] = await self.change_profile_photo(page, profile_settings.photo_path)

        if profile_settings.change_name:
            first = self.resolve_template(profile_settings.name_first, account, profile_settings)
            last = self.resolve_template(profile_settings.name_last, account, profile_settings)
            results["name"] = await self.change_display_name(page, first, last)

        if profile_settings.change_signature and profile_settings.signature_html:
            sig = self.resolve_template(profile_settings.signature_html, account, profile_settings)
            results["signature"] = await self.change_signature(page, sig)

        if profile_settings.change_reply_to and profile_settings.reply_to_address:
            reply = self.resolve_template(profile_settings.reply_to_address, account, profile_settings)
            results["reply_to"] = await self.set_reply_to(page, reply)

        return results

    async def _random_delay(self, longer: bool = False) -> None:
        ms = random.randint(1000, 2000) if not longer else random.randint(2000, 4000)
        await asyncio.sleep(ms / 1000)

    async def _jitter(self, lo: int, hi: int) -> None:
        await asyncio.sleep(random.randint(lo, hi) / 1000)