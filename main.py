from __future__ import annotations

import sys
import os
import json
import logging
import traceback

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

from constants import APP_NAME, APP_VERSION, DEFAULT_SETTINGS
from core.app_controller import AppController
from gui.main_window import MainWindow
from gui.logo import app_icon, logo_pixmap, apply_native_icon
from gui.tab_accounts import AccountsTab
from gui.tab_app_passwords import AppPasswordsTab
from gui.tab_profile_editor import ProfileEditorTab
from gui.tab_settings import SettingsTab
from gui.tab_dashboard import DashboardTab
from gui.tab_cookies import CookiesTab
from gui.tab_profiles import ProfilesTab
from core.licensing.license_engine import LicenseEngine, LicenseError
from core.analytics.telemetry import UsageTelemetry


from core.logging_setup import setup_logging


def load_settings() -> dict:
    os.makedirs("config", exist_ok=True)
    path = "config/settings.json"
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return {**DEFAULT_SETTINGS, **json.load(f)}
        except Exception:
            logging.getLogger("main").warning("Corrupt config/settings.json, using defaults")
    return dict(DEFAULT_SETTINGS)


def main():
    setup_logging()
    logger = logging.getLogger("main")
    logger.info(f"Starting {APP_NAME} v{APP_VERSION}")

    settings = load_settings()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Forge Labs LLC")
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            f"ForgeLabs.GmailSMTPForgePro.{APP_VERSION}"
        )
    except Exception:
        pass
    app.setWindowIcon(app_icon())

    telemetry = UsageTelemetry(settings)
    telemetry.track("app_launched")

    license_engine = LicenseEngine()
    license_data = None
    try:
        license_data = license_engine.validate_startup()
        logger.info(f"License valid: tier={license_data.get('tier')}")
    except LicenseError as e:
        logger.warning(f"License check failed: {e.code} — {e.message}")

    ctrl = AppController()
    ctrl.set_accounts([])
    for k, v in settings.items():
        ctrl.update_setting(k, v)

    window = MainWindow()
    window.setWindowIcon(app_icon())
    window.show()

    try:
        hwnd = int(window.winId())
        apply_native_icon(hwnd)
    except Exception:
        pass

    tabs = _build_tabs(ctrl, logger)
    _register_tabs(window, tabs)
    _wire_signals(ctrl, window, tabs)
    ctrl.accounts_changed.emit(len(ctrl.accounts))

    if license_data:
        tabs.settings.update_license_display(license_data)
        cloak_key = license_data.get("cloak_license", "")
        if cloak_key:
            ctrl.update_setting("cloak_license", cloak_key)

    def global_exception_handler(exc_type, exc_value, exc_tb):
        logger.critical("Unhandled exception:", exc_info=(exc_type, exc_value, exc_tb))
        telemetry.track_crash(str(exc_type), str(exc_value)[:200])
        QMessageBox.critical(
            None, "Error",
            f"An unexpected error occurred:\n\n{exc_value}\n\nCheck logs for details."
        )
    sys.excepthook = global_exception_handler

    window.show()
    exit_code = app.exec()
    logger.info(f"{APP_NAME} shutting down, exit code: {exit_code}")
    sys.exit(exit_code)


def _build_tabs(ctrl: AppController, logger) -> _TabBundle:
    from core.metrics_store import MetricsStore
    from core.session_vault import SessionVault

    accounts_tab = AccountsTab(ctrl)
    logger.info("AccountsTab built")

    app_passwords_tab = AppPasswordsTab(ctrl, accounts_tab)
    logger.info("AppPasswordsTab built")

    profile_tab = ProfileEditorTab(ctrl)
    logger.info("ProfileEditorTab built")

    dashboard_tab = DashboardTab(ctrl, profile_tab=profile_tab)
    logger.info("DashboardTab built")

    cookies_tab = CookiesTab(ctrl)
    logger.info("CookiesTab built")

    profiles_tab = ProfilesTab(ctrl)
    logger.info("ProfilesTab built")

    settings_tab = SettingsTab()
    logger.info("SettingsTab built")

    return _TabBundle(
        accounts=accounts_tab,
        app_passwords=app_passwords_tab,
        profile=profile_tab,
        dashboard=dashboard_tab,
        cookies=cookies_tab,
        profiles=profiles_tab,
        settings=settings_tab,
    )


class _TabBundle:
    __slots__ = ("accounts", "app_passwords", "profile", "dashboard",
                 "cookies", "profiles", "settings")

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


def _register_tabs(window: MainWindow, tabs: _TabBundle):
    window.register_accounts_tab(tabs.accounts)
    window.register_app_passwords_tab(tabs.app_passwords, lambda: tabs.accounts.accounts())
    window.register_profile_tab(tabs.profile)
    window.register_dashboard_tab(tabs.dashboard)
    window.register_cookies_tab(tabs.cookies)
    window.register_profiles_tab(tabs.profiles)
    window.register_settings_tab(tabs.settings)


def _wire_signals(ctrl: AppController, window: MainWindow, tabs: _TabBundle):
    ctrl.accounts_changed.connect(lambda n: window.set_accounts_count(n))

    ctrl.accounts_changed.connect(
        lambda _: tabs.app_passwords.set_accounts(ctrl.accounts)
    )

    ctrl.accounts_changed.connect(
        lambda _: tabs.cookies._refresh_table()
    )

    ctrl.accounts_changed.connect(
        lambda _: tabs.dashboard.refresh()
    )

    window._update_accounts_count(len(ctrl.accounts))


if __name__ == "__main__":
    main()
