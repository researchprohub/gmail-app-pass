from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from models import Account
from core.automation.automation_engine import AutomationEngine


class FakePage:
    async def close(self):
        pass


class FakeContext:
    def __init__(self):
        self._cloak_pid = None
        self._cloak_remote = None

    async def close(self):
        pass

    async def new_page(self):
        return FakePage()


class FakeBrowser:
    def __init__(self):
        self.calls = []
        self.mode = "local"

    async def launch_for_account(self, account):
        self.calls.append(("launch", account.email))
        return FakeContext(), FakePage()


class FakeLogin:
    async def login(self, page, email, password, account=None):
        return {"status": "LOGGED_IN"}


class Fake2FA:
    def __init__(self):
        self.called = False

    async def handle(self, page, account):
        self.called = True
        return {"status": "2FA_COMPLETE"}


class FakeAppPw:
    def __init__(self):
        self.called = False

    async def create(self, page, settings=None):
        self.called = True
        return {"status": "APP_PASSWORD_CREATED", "app_password": "abcd" * 4}


class FakeProfile:
    def __init__(self):
        self.called = False

    async def apply_batch(self, page, account, profile_settings):
        self.called = True
        return {"photo": "ok"}


class FakeVault:
    def __init__(self):
        self.marked = []

    def mark_logged_in(self, account, engine, locator, expires_at=0, extra=None):
        self.marked.append(account.email)

    def is_warm(self, account):
        return False


@pytest.mark.asyncio(loop_scope="function")
async def test_engine_runs_full_compulsory_chain():
    accs = [Account(email=f"u{i}@g.com", password="x") for i in range(3)]
    browser, login, tfa, apppw, profile, vault = (
        FakeBrowser(), FakeLogin(), Fake2FA(), FakeAppPw(), FakeProfile(), FakeVault()
    )
    engine = AutomationEngine(settings={'min_delay': 0})
    # inject fakes
    engine._browser = browser
    engine._login = login
    engine._twofa = tfa
    engine._app_pw = apppw
    engine._profile = profile
    engine._vault = vault

    results = await engine.run(accs, None, progress=None)

    # every account: all 4 stages invoked
    assert tfa.called and apppw.called and profile.called
    assert len(results) == 3
    for acc, res in zip(accs, results):
        assert res["status"] == "COMPLETE"
        assert acc.app_password == "abcd" * 4
        assert acc.status == "COMPLETE"
    # vault recorded every account (reuse)
    assert vault.marked == [a.email for a in accs]
    # launch called per account (no skip)
    assert len(browser.calls) == 3


@pytest.mark.asyncio(loop_scope="function")
async def test_engine_terminal_login_failure_does_not_crash_batch():
    accs = [Account(email="bad@g.com", password="x"), Account(email="ok@g.com", password="x")]
    browser = FakeBrowser()

    class FailLogin:
        async def login(self, page, email, password, account=None):
            if email == "bad@g.com":
                return {"status": "WRONG_PASSWORD"}
            return {"status": "LOGGED_IN"}

    engine = AutomationEngine(settings={'min_delay': 0})
    engine._browser = browser
    engine._login = FailLogin()
    engine._twofa = Fake2FA()
    engine._app_pw = FakeAppPw()
    engine._profile = FakeProfile()
    engine._vault = FakeVault()

    results = await engine.run(accs, None, progress=None)
    assert accs[0].status == "WRONG_PASSWORD"
    assert accs[1].status == "COMPLETE"
    assert len(results) == 2
