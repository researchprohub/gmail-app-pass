from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import QObject, pyqtSignal

from models import Account, LicenseData, ProfileSettings
from constants import DEFAULT_SETTINGS


class AppController(QObject):
    """Central state hub — single source of truth for accounts, settings,
    license, and profile settings. Tabs receive one reference instead of
    scattered getter lambdas.

    Signals let any component react to state changes without tight coupling.
    """

    accounts_changed = pyqtSignal(int)
    settings_changed = pyqtSignal(str, object)
    license_changed = pyqtSignal(object)
    profile_settings_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._accounts: list[Account] = []
        self._settings: dict = dict(DEFAULT_SETTINGS)
        self._license: LicenseData = LicenseData()
        self._profile_settings: ProfileSettings = ProfileSettings()

    # ── Accounts ────────────────────────────────────────────────────

    @property
    def accounts(self) -> list[Account]:
        return self._accounts

    def set_accounts(self, accounts: list[Account]):
        self._accounts = list(accounts)
        self.accounts_changed.emit(len(self._accounts))

    def get_account(self, email: str) -> Account | None:
        for a in self._accounts:
            if a.email == email:
                return a
        return None

    def update_account(self, email: str, **kwargs):
        for a in self._accounts:
            if a.email == email:
                for k, v in kwargs.items():
                    setattr(a, k, v)
                self.accounts_changed.emit(len(self._accounts))
                return

    # ── Settings ────────────────────────────────────────────────────

    @property
    def settings(self) -> dict:
        return self._settings

    def update_setting(self, key: str, value: object):
        self._settings[key] = value
        self.settings_changed.emit(key, value)

    # ── License ─────────────────────────────────────────────────────

    @property
    def license_data(self) -> LicenseData:
        return self._license

    def set_license_data(self, data: LicenseData):
        self._license = data
        self.license_changed.emit(data)

    # ── Profile Settings ────────────────────────────────────────────

    @property
    def profile_settings(self) -> ProfileSettings:
        return self._profile_settings

    def set_profile_settings(self, ps: ProfileSettings):
        self._profile_settings = ps
        self.profile_settings_changed.emit()
