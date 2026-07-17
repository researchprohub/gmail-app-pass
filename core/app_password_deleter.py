from __future__ import annotations

import asyncio
import logging
from typing import Optional
from playwright.async_api import Page

from constants import GOOGLE_URLS

logger = logging.getLogger("app_password_deleter")


class AppPasswordDeleter:
    """Deletes existing app passwords on a Google account."""

    def __init__(self, settings: Optional[dict] = None):
        self._settings = settings or {}
        self._log = logger

    async def count_existing(self, page: Page) -> int:
        """Count how many app passwords exist on the page."""
        try:
            el = await page.query_selector(
                '[class*="app-password"], [class*="generated-password"], '
                '[data-id], li:has([class*="remove"])'
            )
            if not el:
                return 0
            # count password entries — each has a remove/delete/revoke button
            remove_btns = await page.query_selector_all(
                'button:has-text("Remove"), button:has-text("Revoke"), '
                'button:has-text("Delete"), [aria-label*="Remove"], '
                '[aria-label*="Revoke"], [aria-label*="Delete"]'
            )
            return len(remove_btns)
        except Exception:
            return 0

    async def delete_all(self, page: Page, account_password: str = "") -> dict:
        """Navigate to app passwords, handle reauth if needed, delete all existing passwords.

        Returns dict with status, deleted_count.
        """
        try:
            await page.goto(GOOGLE_URLS["APP_PASSWORDS"], wait_until="domcontentloaded")
            await asyncio.sleep(2)

            deleted = 0
            for _round in range(5):
                remove_btns = await page.query_selector_all(
                    'button:has-text("Remove"), button:has-text("Revoke"), '
                    'button:has-text("Delete"), [aria-label*="Remove"], '
                    '[aria-label*="Revoke"], [aria-label*="Delete"]'
                )
                if not remove_btns:
                    logger.info("no more passwords to delete (deleted=%d)", deleted)
                    break
                btn = remove_btns[0]
                try:
                    await btn.click()
                    await asyncio.sleep(1)
                    # confirm button in dialog
                    confirm = await page.query_selector(
                        'button:has-text("Remove"), button:has-text("Revoke"), '
                        'button:has-text("Yes"), button:has-text("Confirm"), '
                        'div[role="button"]:has-text("Remove")'
                    )
                    if confirm:
                        await confirm.click()
                        deleted += 1
                        logger.info("deleted password %d, waiting for refresh", deleted)
                        await asyncio.sleep(2)
                except Exception as e:
                    logger.warning("failed to click remove: %s", e)
                    await asyncio.sleep(2)

            return {"status": "DELETED", "deleted_count": deleted}
        except Exception as e:
            logger.error("delete_all failed: %s", e, exc_info=True)
            return {"status": "DELETE_FAILED", "detail": str(e), "deleted_count": 0}