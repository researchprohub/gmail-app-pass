from __future__ import annotations

import json
import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QCheckBox,
    QPushButton, QLabel, QLineEdit, QSpinBox, QRadioButton,
    QButtonGroup, QFileDialog, QMessageBox, QFormLayout,
    QTableWidget, QTableWidgetItem,
)
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QDesktopServices

from constants import DEFAULT_SETTINGS, APP_NAME, APP_VERSION, APP_DOMAIN
from gui.page_shell import page_shell


class SettingsTab(QWidget):
    settings_changed = pyqtSignal(dict)

    def __init__(self, settings_path: str = "config/settings.json"):
        super().__init__()
        self._settings_path = settings_path
        self._settings = dict(DEFAULT_SETTINGS)
        self._load()
        self._setup_ui()
        self._apply_settings_to_ui()

    def _setup_ui(self):
        root, content, header = page_shell(
            "⚙", "Settings",
            "Configure browser, timing, export, security, and licensing")

        # ── Browser Settings ──
        browser = QGroupBox("Browser Settings")
        browser.setProperty("card", "true")
        blay = QFormLayout(browser)

        self._license_key = QLineEdit()
        self._license_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._license_key.setPlaceholderText("FORGE-XXXX-XXXX-XXXX-XXXX-XXXX")
        blay.addRow("CloakBrowser License Key:", self._license_key)

        headless_layout = QHBoxLayout()
        self._headless_headed = QRadioButton("Headed (visible)")
        self._headless_headless = QRadioButton("Headless (hidden)")
        headless_layout.addWidget(self._headless_headed)
        headless_layout.addWidget(self._headless_headless)
        blay.addRow("Browser Mode:", headless_layout)

        self._humanize = QCheckBox("Enable human-like interactions (humanize=True)")
        blay.addRow(self._humanize)

        engine_row = QHBoxLayout()
        self._engine_auto = QRadioButton("Auto")
        self._engine_local = QRadioButton("Local CloakBrowser")
        self._engine_remote = QRadioButton("Self-hosted")
        self._engine_pw = QRadioButton("Playwright")
        engine_row.addWidget(self._engine_auto)
        engine_row.addWidget(self._engine_local)
        engine_row.addWidget(self._engine_remote)
        engine_row.addWidget(self._engine_pw)
        blay.addRow("Browser Engine:", engine_row)

        self._manager_url = QLineEdit()
        self._manager_url.setPlaceholderText("http://localhost:8080")
        blay.addRow("Manager URL:", self._manager_url)

        self._proxy_default = QLineEdit()
        self._proxy_default.setPlaceholderText("socks5://user:pass@host:port")
        blay.addRow("Default Proxy:", self._proxy_default)
        content.addWidget(browser)

        # ── Timing Settings ──
        timing = QGroupBox("Timing Settings")
        timing.setProperty("card", "true")
        tlay = QFormLayout(timing)

        delay_row = QHBoxLayout()
        self._min_delay = QSpinBox()
        self._min_delay.setRange(5, 600)
        self._min_delay.setSuffix(" sec")
        self._max_delay = QSpinBox()
        self._max_delay.setRange(10, 1200)
        self._max_delay.setSuffix(" sec")
        delay_row.addWidget(QLabel("Min:"))
        delay_row.addWidget(self._min_delay)
        delay_row.addWidget(QLabel("Max:"))
        delay_row.addWidget(self._max_delay)
        tlay.addRow("Delay between accounts:", delay_row)

        self._page_timeout = QSpinBox()
        self._page_timeout.setRange(5, 120)
        self._page_timeout.setSuffix(" sec")
        tlay.addRow("Page load timeout:", self._page_timeout)

        self._operation_timeout = QSpinBox()
        self._operation_timeout.setRange(30, 900)
        self._operation_timeout.setSuffix(" sec")
        tlay.addRow("Max operation timeout:", self._operation_timeout)

        self._max_retries = QSpinBox()
        self._max_retries.setRange(0, 10)
        tlay.addRow("Max retries per account:", self._max_retries)
        content.addWidget(timing)

        # ── Export Settings ──
        export = QGroupBox("Export Settings")
        export.setProperty("card", "true")
        elay = QFormLayout(export)

        export_fmts = QHBoxLayout()
        self._export_csv = QCheckBox("CSV")
        self._export_txt = QCheckBox("TXT")
        self._export_json = QCheckBox("JSON")
        export_fmts.addWidget(self._export_csv)
        export_fmts.addWidget(self._export_txt)
        export_fmts.addWidget(self._export_json)
        export_fmts.addStretch()
        elay.addRow("Auto-export format:", export_fmts)

        exp_dir_row = QHBoxLayout()
        self._export_dir = QLineEdit()
        self._export_dir.setPlaceholderText("exports")
        exp_browse = QPushButton("Browse")
        exp_browse.clicked.connect(lambda: self._browse_dir(self._export_dir))
        exp_dir_row.addWidget(self._export_dir)
        exp_dir_row.addWidget(exp_browse)
        elay.addRow("Export directory:", exp_dir_row)

        sep_row = QHBoxLayout()
        sep_row.addWidget(QLabel("CSV delimiter:"))
        self._csv_delimiter = QLineEdit()
        self._csv_delimiter.setMaxLength(3)
        self._csv_delimiter.setFixedWidth(60)
        self._csv_delimiter.setText(",")
        sep_row.addWidget(self._csv_delimiter)
        sep_row.addWidget(QLabel("TXT delimiter:"))
        self._txt_delimiter = QLineEdit()
        self._txt_delimiter.setMaxLength(3)
        self._txt_delimiter.setFixedWidth(60)
        self._txt_delimiter.setText(":")
        sep_row.addWidget(self._txt_delimiter)
        sep_row.addStretch()
        elay.addRow(sep_row)
        content.addWidget(export)

        # ── Security ──
        sec = QGroupBox("Security")
        sec.setProperty("card", "true")
        slay = QFormLayout(sec)

        self._encrypt_passwords = QCheckBox("Encrypt stored passwords")
        slay.addRow(self._encrypt_passwords)

        self._clear_cache = QCheckBox("Clear browser cache between accounts")
        slay.addRow(self._clear_cache)

        self._screenshots = QCheckBox("Take screenshots on error")
        slay.addRow(self._screenshots)

        self._telemetry = QCheckBox("Send anonymous usage telemetry")
        slay.addRow(self._telemetry)
        content.addWidget(sec)

        # ── CAPTCHA Solving ──
        captcha_grp = QGroupBox("CAPTCHA Solving")
        captcha_grp.setProperty("card", "true")
        clay = QFormLayout(captcha_grp)

        self._captcha_api_key = QLineEdit()
        self._captcha_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._captcha_api_key.setPlaceholderText("2Captcha or OMOCaptcha API key")
        clay.addRow("API Key:", self._captcha_api_key)

        provider_row = QHBoxLayout()
        self._captcha_2c = QRadioButton("2Captcha")
        self._captcha_omo = QRadioButton("OMOCaptcha")
        provider_row.addWidget(self._captcha_2c)
        provider_row.addWidget(self._captcha_omo)
        provider_row.addStretch()
        clay.addRow("Provider:", provider_row)

        captcha_hint = QLabel(
            "When set, reCAPTCHA challenges are solved automatically via API. "
            "Get a key at 2captcha.com or omocaptcha.com"
        )
        captcha_hint.setProperty("hint", "true")
        captcha_hint.setWordWrap(True)
        clay.addRow(captcha_hint)
        content.addWidget(captcha_grp)

        # ── Forced Password Change ──
        pwchg_grp = QGroupBox("Forced Password Change")
        pwchg_grp.setProperty("card", "true")
        play = QFormLayout(pwchg_grp)

        self._new_password = QLineEdit()
        self._new_password.setEchoMode(QLineEdit.EchoMode.Password)
        self._new_password.setPlaceholderText("Leave blank to auto-generate a strong password")
        play.addRow("New Password:", self._new_password)

        pwchg_hint = QLabel(
            "When Google forces a password change during login, this password "
            "is set and saved back to the account list. If blank, a strong "
            "16-char password is generated automatically."
        )
        pwchg_hint.setProperty("hint", "true")
        pwchg_hint.setWordWrap(True)
        play.addRow(pwchg_hint)
        content.addWidget(pwchg_grp)

        # ── License & Billing ──
        self._setup_license_section(content)

        # ── Save / Reset ──
        btn_row = QHBoxLayout()
        save_btn = QPushButton("Save Settings")
        save_btn.setProperty("primary", "true")
        save_btn.setProperty("compact", "true")
        save_btn.clicked.connect(self._save)
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.setProperty("compact", "true")
        reset_btn.clicked.connect(self._reset_defaults)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(reset_btn)
        btn_row.addStretch()
        content.addLayout(btn_row)

        # ── Version info ──
        ver = QLabel(f"{APP_NAME} v{APP_VERSION}")
        ver.setProperty("hint", "true")
        ver.setAlignment(Qt.AlignmentFlag.AlignRight)
        content.addWidget(ver)

        content.addStretch()

        top = QVBoxLayout(self)
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(root)

    def _setup_license_section(self, content):
        license_grp = QGroupBox("License & Billing")
        license_grp.setProperty("card", "true")
        llay = QVBoxLayout(license_grp)
        llay.setContentsMargins(16, 20, 16, 16)
        llay.setSpacing(12)

        plan_row = QHBoxLayout()
        plan_row.setSpacing(12)
        self._plan_badge = QLabel("TRIAL")
        self._plan_badge.setStyleSheet("color:#FDBA74; background:rgba(249,115,22,0.12); border:1px solid rgba(249,115,22,0.25); border-radius:6px; padding:4px 14px; font-size:12px; font-weight:800;")
        plan_row.addWidget(self._plan_badge)
        self._plan_display = QLabel("No license activated")
        self._plan_display.setStyleSheet("font-size:14px; font-weight:600; color:#F6F7F9;")
        plan_row.addWidget(self._plan_display)
        plan_row.addStretch()
        llay.addLayout(plan_row)

        status_row = QHBoxLayout()
        self._plan_status = QLabel("")
        self._plan_status.setStyleSheet("font-size:12px; color:#9CA3AF;")
        status_row.addWidget(self._plan_status)
        self._device_slots = QLabel("")
        self._device_slots.setStyleSheet("font-size:12px; color:#6B7280;")
        status_row.addWidget(self._device_slots)
        status_row.addStretch()
        llay.addLayout(status_row)

        tiers = QGroupBox()
        tiers.setProperty("card", "true")
        tl = QVBoxLayout(tiers)
        tl.setContentsMargins(0, 0, 0, 0)
        table = QTableWidget(5, 3)
        table.setHorizontalHeaderLabels(["", "Starter", "Pro"])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setMaximumHeight(200)
        for r, (feat, starter, pro) in enumerate([("Accounts","10","Unlimited"),("Auto 2FA","Yes","Yes"),("Profiles","Basic","Advanced"),("Cookies","Manual","Auto-managed"),("Support","Email","Priority")]):
            table.setItem(r, 0, QTableWidgetItem(f"  {feat}"))
            table.setItem(r, 1, QTableWidgetItem(f"  {starter}"))
            table.setItem(r, 2, QTableWidgetItem(f"  {pro}"))
        table.resizeColumnsToContents()
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        tl.addWidget(table)
        llay.addWidget(tiers)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        upgrade_btn = QPushButton("Upgrade Plan")
        upgrade_btn.setProperty("primary", "true")
        manage_btn = QPushButton("Manage Billing")
        manage_btn.setProperty("ghost", "true")
        actions.addWidget(upgrade_btn)
        actions.addWidget(manage_btn)
        actions.addStretch()
        llay.addLayout(actions)

        activate_group = QGroupBox("Activate License Key")
        activate_group.setProperty("card", "true")
        al = QHBoxLayout(activate_group)
        al.setContentsMargins(12, 12, 12, 12)
        al.setSpacing(8)
        self._activate_key = QLineEdit()
        self._activate_key.setPlaceholderText("License key")
        self._activate_email = QLineEdit()
        self._activate_email.setPlaceholderText("Email")
        activate_btn = QPushButton("Activate")
        activate_btn.setProperty("primary", "true")
        activate_btn.setProperty("compact", "true")
        al.addWidget(self._activate_key)
        al.addWidget(self._activate_email)
        al.addWidget(activate_btn)
        llay.addWidget(activate_group)

        deactivate_btn = QPushButton("Deactivate This Device")
        deactivate_btn.setProperty("ghost", "true")
        deactivate_btn.setProperty("compact", "true")
        llay.addWidget(deactivate_btn)

        cloak_row = QHBoxLayout()
        get_cloak_btn = QPushButton("Get CloakBrowser")
        get_cloak_btn.setProperty("primary", "true")
        get_cloak_btn.setToolTip("Add stealth browser engine for fingerprint-resistant automation")
        cloak_row.addWidget(get_cloak_btn)
        self._cloak_status = QLabel("Not installed - falls back to plain Playwright")
        self._cloak_status.setStyleSheet("font-size:12px; color:#6B7280;")
        cloak_row.addWidget(self._cloak_status)
        cloak_row.addStretch()
        llay.addLayout(cloak_row)

        get_cloak_btn.clicked.connect(self._open_cloak_store)
        activate_btn.clicked.connect(self._do_activate)
        content.addWidget(license_grp)

    def _browse_dir(self, field: QLineEdit):
        path = QFileDialog.getExistingDirectory(self, "Select Directory", field.text() or "exports")
        if path:
            field.setText(path)

    def _open_cloak_store(self):
        url = f"https://{APP_DOMAIN}/cloakbrowser"
        QDesktopServices.openUrl(QUrl(url))

    def get_settings(self) -> dict:
        return dict(self._settings)

    def _apply_settings_to_ui(self):
        s = self._settings
        self._headless_headed.setChecked(not s.get("headless", False))
        self._headless_headless.setChecked(s.get("headless", False))
        self._humanize.setChecked(s.get("humanize", True))
        self._proxy_default.setText(s.get("proxy_default", ""))
        self._min_delay.setValue(s.get("min_delay", 30))
        self._max_delay.setValue(s.get("max_delay", 120))
        self._page_timeout.setValue(s.get("page_timeout", 30000) // 1000)
        self._operation_timeout.setValue(s.get("operation_timeout", 300))
        self._max_retries.setValue(s.get("max_retries", 3))
        self._export_csv.setChecked(s.get("auto_export_csv", True))
        self._export_txt.setChecked(s.get("auto_export_txt", True))
        self._export_json.setChecked(s.get("auto_export_json", False))
        self._export_dir.setText(s.get("export_dir", "exports"))
        self._csv_delimiter.setText(s.get("csv_delimiter", ","))
        self._txt_delimiter.setText(s.get("txt_delimiter", ":"))
        self._encrypt_passwords.setChecked(s.get("encrypt_passwords", True))
        self._clear_cache.setChecked(s.get("clear_cache_between", True))
        self._screenshots.setChecked(s.get("take_screenshots_on_error", True))
        self._telemetry.setChecked(s.get("telemetry_enabled", True))
        cloak = s.get("cloak_license", "")
        if cloak:
            self._cloak_status.setText(f"CloakBrowser active — key {cloak[:8]}…")
        else:
            self._cloak_status.setText("Not installed — falls back to plain Playwright")

        mode = s.get("cloak_mode", "auto")
        self._engine_auto.setChecked(mode == "auto")
        self._engine_local.setChecked(mode == "local")
        self._engine_remote.setChecked(mode == "remote")
        self._engine_pw.setChecked(mode == "playwright")
        self._manager_url.setText(s.get("cloak_manager_url", "http://localhost:8080"))

        captcha_key = s.get("captcha_api_key", "")
        self._captcha_api_key.setText("*****" if captcha_key else "")
        self._captcha_api_key._real_key = captcha_key
        prov = s.get("captcha_provider", "2captcha")
        self._captcha_2c.setChecked(prov == "2captcha")
        self._captcha_omo.setChecked(prov == "omocaptcha")

        new_pw = s.get("change_password_value", "")
        self._new_password.setText("*****" if new_pw else "")
        self._new_password._real_pw = new_pw

    def _collect_from_ui(self) -> dict:
        return {
            "headless": self._headless_headless.isChecked(),
            "humanize": self._humanize.isChecked(),
            "min_delay": self._min_delay.value(),
            "max_delay": self._max_delay.value(),
            "max_retries": self._max_retries.value(),
            "page_timeout": self._page_timeout.value() * 1000,
            "operation_timeout": self._operation_timeout.value(),
            "auto_export_csv": self._export_csv.isChecked(),
            "auto_export_txt": self._export_txt.isChecked(),
            "auto_export_json": self._export_json.isChecked(),
            "export_dir": self._export_dir.text() or "exports",
            "csv_delimiter": self._csv_delimiter.text() or ",",
            "txt_delimiter": self._txt_delimiter.text() or ":",
            "encrypt_passwords": self._encrypt_passwords.isChecked(),
            "clear_cache_between": self._clear_cache.isChecked(),
            "take_screenshots_on_error": self._screenshots.isChecked(),
            "telemetry_enabled": self._telemetry.isChecked(),
            "cloak_license": self._settings.get("cloak_license", ""),
            "cloak_mode": (
                "local" if self._engine_local.isChecked() else
                "remote" if self._engine_remote.isChecked() else
                "playwright" if self._engine_pw.isChecked() else "auto"
            ),
            "cloak_manager_url": self._manager_url.text().strip() or "http://localhost:8080",
            "proxy_default": self._proxy_default.text(),
            "app_name_label": self._settings.get("app_name_label", "SMTP Client"),
            "theme": self._settings.get("theme", "dark"),
            "update_channel": self._settings.get("update_channel", "stable"),
            "captcha_api_key": (
                self._captcha_api_key._real_key
                if self._captcha_api_key.text() == "*****"
                else self._captcha_api_key.text()
            ),
            "captcha_provider": (
                "omocaptcha" if self._captcha_omo.isChecked() else "2captcha"
            ),
            "change_password_value": (
                getattr(self._new_password, "_real_pw", "")
                if self._new_password.text() == "*****"
                else self._new_password.text()
            ),
        }

    def _save(self):
        self._settings = self._collect_from_ui()
        os.makedirs(os.path.dirname(self._settings_path), exist_ok=True)
        try:
            with open(self._settings_path, "w") as f:
                json.dump(self._settings, f, indent=2)
            # verify persistence by reading back
            with open(self._settings_path, "r") as f:
                verified = json.load(f)
            if verified != self._settings:
                raise IOError("verification mismatch")
            self.settings_changed.emit(self._settings)
            QMessageBox.information(
                self, "Settings Saved",
                "Settings saved and verified successfully.")
        except Exception as e:
            QMessageBox.critical(
                self, "Save Failed",
                f"Failed to save settings:\n{e}\n\nCheck that config/ is writable.")
            logging.getLogger("settings").error("save failed: %s", e, exc_info=True)

    def _load(self):
        if os.path.exists(self._settings_path):
            try:
                with open(self._settings_path, "r") as f:
                    stored = json.load(f)
                    self._settings = {**DEFAULT_SETTINGS, **stored}
            except Exception:
                self._settings = dict(DEFAULT_SETTINGS)

    def _reset_defaults(self):
        self._settings = dict(DEFAULT_SETTINGS)
        self._apply_settings_to_ui()

    def update_license_display(self, license_data: dict | None):
        if not license_data:
            self._plan_badge.setText("TRIAL")
            self._plan_display.setText("No license activated")
            self._plan_status.setText("")
            return
        tier = license_data.get("tier", "starter").upper()
        plan_type = license_data.get("license_type", "TRIAL").upper()
        self._plan_badge.setText(tier)
        self._plan_display.setText(plan_type)
        self._plan_status.setText("Active")
        seats = license_data.get("seats", 1)
        used = license_data.get("devices_used", 1)
        self._device_slots.setText(f"Device Slots: {used}/{seats} used")

    def _do_activate(self):
        key = self._activate_key.text().strip()
        email = self._activate_email.text().strip()
        if not key or not email:
            QMessageBox.warning(self, "Activation", "Enter a license key and email address.")
            return
        try:
            from core.licensing.license_engine import LicenseEngine
            eng = LicenseEngine()
            result = eng.activate(key, email)
            self.update_license_display(result)
            QMessageBox.information(self, "Activated", f"License activated: {result.get('tier', 'unknown')}")
        except Exception as e:
            QMessageBox.critical(self, "Activation Failed", str(e))