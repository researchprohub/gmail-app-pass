from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Account


def test_engine_stop_flag_halts_batch():
    import asyncio
    from core.automation.automation_engine import AutomationEngine

    class FakePage:
        async def close(self):
            pass

    class FakeContext:
        _pw_handle = None
        _cloak_pid = None
        _cloak_remote = None
        async def close(self):
            pass
        async def new_page(self):
            return FakePage()

    class FakeBrowser:
        mode = "local"
        async def launch_for_account(self, account):
            return FakeContext(), FakePage()

    class FakeLogin:
        async def login(self, page, email, password, account=None):
            return {"status": "LOGGED_IN"}

    class Fake2FA:
        async def handle(self, page, account):
            return {"status": "2FA_COMPLETE"}

    class FakeAppPw:
        async def create(self, page, settings=None):
            return {"status": "APP_PASSWORD_CREATED", "app_password": "abcd" * 4}

    class FakeProfile:
        async def apply_batch(self, page, account, profile_settings):
            return {"photo": "ok"}

    class FakeVault:
        def mark_logged_in(self, account, engine, locator, expires_at=0, extra=None):
            pass

    accs = [Account(email=f"u{i}@g.com", password="x") for i in range(5)]

    state = {"running": True}
    engine = AutomationEngine(settings={"min_delay": 0}, running_flag=lambda: state["running"])
    engine._browser = FakeBrowser()
    engine._login = FakeLogin()
    engine._twofa = Fake2FA()
    engine._app_pw = FakeAppPw()
    engine._profile = FakeProfile()
    engine._vault = FakeVault()

    async def drive():
        results = []
        for i, acc in enumerate(accs):
            res = await engine.run_account(acc, None)
            results.append(res)
            if i == 1:
                state["running"] = False  # simulate Stop click
        return results

    results = asyncio.run(drive())
    assert len(results) == 5
    assert results[0]["status"] == "COMPLETE"
    assert results[2]["status"] == "STOPPED"
    assert results[4]["status"] == "STOPPED"


if __name__ == "__main__":
    test_engine_stop_flag_halts_batch()
    print("OK")
