from __future__ import annotations

import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Account
from core.session_vault import SessionVault


def _tmp_vault(monkeypatch):
    d = tempfile.mkdtemp()
    p = os.path.join(d, ".forge_sessions")
    monkeypatch.setattr("core.session_vault.VAULT_PATH", p)
    return SessionVault(hardware_id="test-hw")


def test_vault_roundtrip_and_warm(monkeypatch):
    v = _tmp_vault(monkeypatch)
    acc = Account(email="a@gmail.com", password="x")
    assert not v.is_warm(acc)
    v.mark_logged_in(acc, "local", "/tmp/prof", expires_at=0)
    assert v.is_warm(acc)
    # reload from disk (simulate restart) — VAULT_PATH is already monkeypatched
    v2 = SessionVault(hardware_id="test-hw")
    assert v2.is_warm(acc)
    rec = v2.get(acc)
    assert rec["engine"] == "local" and rec["locator"] == "/tmp/prof"


def test_vault_expiry(monkeypatch):
    v = _tmp_vault(monkeypatch)
    acc = Account(email="b@gmail.com", password="x")
    v.mark_logged_in(acc, "local", "/tmp/p", expires_at=1)  # already past
    assert not v.is_warm(acc)


def test_vault_invalidate(monkeypatch):
    v = _tmp_vault(monkeypatch)
    acc = Account(email="c@gmail.com", password="x")
    v.mark_logged_in(acc, "local", "/tmp/p")
    assert v.is_warm(acc)
    v.invalidate(acc)
    assert not v.is_warm(acc)
