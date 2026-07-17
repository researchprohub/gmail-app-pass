from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Account, ProfileSettings
from core.profile_editor import ProfileEditor
from core.export_manager import ExportManager


def test_account_to_dict_masks():
    a = Account(email="t@t.com", password="secr1t", totp_secret="JBSWY3DPEHPK3PXP",
                app_password="abcd" * 4)
    raw = a.to_dict(mask_secrets=False)
    assert raw["password"] == "secr1t"
    assert raw["totp_secret"] == "JBSWY3DPEHPK3PXP"
    assert raw["app_password"] == "abcdabcdabcdabcd"
    masked = a.to_dict(mask_secrets=True)
    assert masked["password"] == "••••••"
    assert masked["totp_secret"] == "••••••"
    assert masked["app_password"] == "••••••"
    assert masked["email"] == "t@t.com"  # not masked


def test_account_email_hash():
    a = Account(email="user@gmail.com", password="x")
    h = a.email_hash
    assert len(h) == 12
    assert all(c in "0123456789abcdef" for c in h)


def test_account_properties():
    a = Account(email="a@b.com", password="x", totp_secret="JBSWY3DPEHPK3PXP",
                recovery_email="recover@b.com")
    assert a.has_2fa_secret
    assert a.has_recovery_email
    assert not a.is_ready
    a.status = "COMPLETE"
    assert a.is_ready


def test_profile_editor_resolve_template():
    pe = ProfileEditor()
    acc = Account(email="jake@blues.com", password="x",
                  display_name_first="Jake", display_name_last="Blues")
    ps = ProfileSettings()
    result = pe.resolve_template("Hello {first} {last}", acc, ps)
    assert result == "Hello Jake Blues"


def test_profile_editor_random_vars():
    pe = ProfileEditor()
    acc = Account(email="x@y.com", password="x")
    ps = ProfileSettings()
    r1 = pe.resolve_template("{random_first} {random_last}", acc, ps)
    r2 = pe.resolve_template("{random_first} {random_last}", acc, ps)
    parts1 = r1.split()
    parts2 = r2.split()
    assert len(parts1) == 2
    assert len(parts2) == 2


def test_profile_editor_counter():
    pe = ProfileEditor()
    acc = Account(email="x@y.com", password="x")
    ps = ProfileSettings()
    r1 = pe.resolve_template("{counter}", acc, ps)
    r2 = pe.resolve_template("{counter}", acc, ps)
    assert r1 == "1"
    assert r2 == "2"


def test_export_manager_creates_files():
    with tempfile.TemporaryDirectory() as tmp:
        mgr = ExportManager(db_path=os.path.join(tmp, "test.db"))
        acc = Account(email="exp@test.com", password="pwd", app_password="apppw123")
        paths = mgr.export_account(acc, tmp)
        assert os.path.exists(paths["csv"])
        assert os.path.exists(paths["txt"])
        csv_content = open(paths["csv"]).read()
        assert "exp@test.com" in csv_content
        txt_content = open(paths["txt"]).read()
        assert "apppw123" in txt_content


def test_export_manager_sqlite_error_does_not_crash():
    with tempfile.TemporaryDirectory() as tmp:
        bad_db = os.path.join(tmp, "nonexistent", "sub", "db.db")
        mgr = ExportManager(db_path=bad_db)
        acc = Account(email="safe@test.com", password="pwd")
        paths = mgr.export_account(acc, tmp)
        assert "csv" in paths
