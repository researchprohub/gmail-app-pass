from __future__ import annotations

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton,
    QGroupBox, QTextEdit, QDialogButtonBox,
)
from PyQt6.QtCore import Qt

from models import Account
from core.session_vault import SessionVault


class AccountDrillDown(QDialog):
    """Per-account detail modal: identity, status, secrets (masked),
    session warmth, and a free-form activity note log.
    """

    def __init__(self, account: Account, vault: SessionVault | None = None,
                 parent=None):
        super().__init__(parent)
        self._account = account
        self._vault = vault or SessionVault()
        self.setWindowTitle(f"Account — {account.email}")
        self.setMinimumWidth(460)
        self.setMinimumHeight(420)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # identity card
        id_card = QGroupBox("Identity")
        id_card.setProperty("card", "true")
        form = QFormLayout(id_card)
        form.setContentsMargins(16, 16, 16, 16)
        form.addRow("Email:", QLabel(account.email))
        form.addRow("Proxy:", QLabel(account.proxy or "—"))
        form.addRow("Recovery:", QLabel(account.recovery_email or "—"))
        form.addRow("2FA Secret:", QLabel("••••••" if account.totp_secret else "—"))
        form.addRow("App Password:", QLabel("••••••" if account.app_password else "—"))
        layout.addWidget(id_card)

        # status card
        st_card = QGroupBox("Status & Session")
        st_card.setProperty("card", "true")
        st_form = QFormLayout(st_card)
        st_form.setContentsMargins(16, 16, 16, 16)
        st_form.addRow("Status:", QLabel(account.status))
        rec = self._vault.get(account)
        warm = self._vault.is_warm(account)
        st_form.addRow("Session:", QLabel("WARM" if warm else "cold"))
        if rec:
            st_form.addRow("Engine:", QLabel(rec.get("engine", "—")))
            st_form.addRow("Last used:", QLabel(str(rec.get("last_used", "—"))))
        layout.addWidget(st_card)

        # activity log
        log_card = QGroupBox("Activity Notes")
        log_card.setProperty("card", "true")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(16, 16, 16, 16)
        self._log = QTextEdit()
        self._log.setPlaceholderText("Notes about this account (manual, not persisted)")
        self._log.setMaximumHeight(120)
        log_layout.addWidget(self._log)
        layout.addWidget(log_card)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)
