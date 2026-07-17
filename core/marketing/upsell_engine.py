from __future__ import annotations

import time

from constants import APP_VERSION, APP_DOMAIN


class UpsellEngine:

    TRIGGERS = {
        "hit_account_limit": {
            "condition": "accounts_loaded >= plan_limit",
            "message": "You've loaded {count} accounts — your plan supports {limit}. Upgrade to process all {count} at once.",
            "cta": "Upgrade to Agency",
            "tier_target": "agency",
        },
        "totp_manual_attempt": {
            "condition": "action == '2fa_setup' and not has_totp_feature",
            "message": "You're manually entering 2FA codes. Professional plan auto-fills TOTP codes.",
            "cta": "Automate 2FA — Upgrade to Pro",
            "tier_target": "pro",
        },
        "first_batch_complete": {
            "condition": "batch_complete and total_processed >= 10",
            "message": "You just processed {n} accounts! Share Forge and earn 30% commission.",
            "cta": "Get Your Referral Link",
            "action": "show_affiliate",
        },
        "export_format_locked": {
            "condition": "tried_json_export and tier == 'starter'",
            "message": "JSON export requires Professional plan. CSV & TXT are available now.",
            "cta": "Enable JSON Export — Upgrade",
            "tier_target": "pro",
        },
    }

    def __init__(self):
        self._last_shown: dict[str, float] = {}

    def evaluate(self, trigger_name: str, context: dict) -> dict | None:
        trigger = self.TRIGGERS.get(trigger_name)
        if not trigger:
            return None

        if not self._evaluate_condition(trigger["condition"], context):
            return None

        last = self._last_shown.get(trigger_name, 0)
        if time.time() - last < 86400:
            return None

        self._last_shown[trigger_name] = time.time()
        return trigger

    def _evaluate_condition(self, condition: str, context: dict) -> bool:
        try:
            return bool(eval(condition, {}, context))
        except Exception:
            return False

    def should_show(self, trigger_name: str, context: dict) -> bool:
        return self.evaluate(trigger_name, context) is not None