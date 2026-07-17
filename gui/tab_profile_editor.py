from __future__ import annotations

import json
import os
import logging

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QCheckBox,
    QPushButton, QLabel, QLineEdit, QTextEdit, QRadioButton,
    QButtonGroup, QProgressBar, QFileDialog, QMessageBox,
    QSpinBox, QComboBox,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, pyqtSlot

from constants import DEFAULT_SETTINGS
from models import Account, ProfileSettings
from core.app_controller import AppController
from core.session_vault import SessionVault
from core.automation import AutomationEngine
from gui.page_shell import page_shell


class ProfileEditorTab(QWidget):
    progress_updated = pyqtSignal(int, int)
    operation_complete = pyqtSignal(str, str)

    def __init__(self, ctrl: AppController | None = None):
        super().__init__()
        self._ctrl = ctrl
        self._accounts_getter = (lambda: ctrl.accounts) if ctrl else (lambda: [])
        self._selected_getter = (lambda: ctrl.accounts) if ctrl else (lambda: [])
        self._settings = ctrl.settings if ctrl else dict(DEFAULT_SETTINGS)
        self._profile_settings = ProfileSettings()
        self._running = False
        self._setup_ui()
        self._load_defaults()

    def _setup_ui(self):
        root, content, header = page_shell(
            "\u270e", "Profile Editor",
            "Customize Gmail profile attributes applied per account")

        options = QGroupBox("Edit Options")
        options.setProperty("card", "true")
        opts_layout = QVBoxLayout(options)

        # Photo
        photo_group = QGroupBox("Profile Photo")
        pg_lay = QVBoxLayout(photo_group)
        self._chk_photo = QCheckBox("Change Profile Photo")
        pg_lay.addWidget(self._chk_photo)

        photo_row = QHBoxLayout()
        self._photo_path = QLineEdit()
        self._photo_path.setPlaceholderText("Select image...")
        photo_browse = QPushButton("Browse Image...")
        photo_browse.clicked.connect(self._browse_photo)
        photo_row.addWidget(self._photo_path)
        photo_row.addWidget(photo_browse)
        pg_lay.addLayout(photo_row)

        photo_mode_group = QHBoxLayout()
        self._photo_same = QRadioButton("Same for all")
        self._photo_indv = QRadioButton("Individual (CSV)")
        self._photo_same.setChecked(True)
        photo_mode_group.addWidget(self._photo_same)
        photo_mode_group.addWidget(self._photo_indv)
        pg_lay.addLayout(photo_mode_group)
        opts_layout.addWidget(photo_group)

        # Name
        name_group = QGroupBox("Display Name")
        ng_lay = QVBoxLayout(name_group)
        self._chk_name = QCheckBox("Change Display Name")
        ng_lay.addWidget(self._chk_name)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("First:"))
        self._name_first = QLineEdit()
        self._name_first.setPlaceholderText("First name")
        name_row.addWidget(self._name_first)
        name_row.addWidget(QLabel("Last:"))
        self._name_last = QLineEdit()
        self._name_last.setPlaceholderText("Last name")
        name_row.addWidget(self._name_last)
        ng_lay.addLayout(name_row)

        name_mode_group = QHBoxLayout()
        self._name_same = QRadioButton("Same for all")
        self._name_tpl = QRadioButton("Template mode")
        self._name_same.setChecked(True)
        name_mode_group.addWidget(self._name_same)
        name_mode_group.addWidget(self._name_tpl)
        ng_lay.addLayout(name_mode_group)

        ng_lay.addWidget(QLabel("Template:"))
        self._name_template = QLineEdit()
        self._name_template.setPlaceholderText("{random_first} {random_last}")
        ng_lay.addWidget(self._name_template)

        hint = QLabel("Variables: {first} {last} {random_first} {random_last} {counter}")
        hint.setProperty("hint", "true")
        ng_lay.addWidget(hint)
        opts_layout.addWidget(name_group)

        # Signature
        sig_group = QGroupBox("Email Signature")
        sg_lay = QVBoxLayout(sig_group)
        self._chk_sig = QCheckBox("Change Signature")
        sg_lay.addWidget(self._chk_sig)

        self._signature_editor = QTextEdit()
        self._signature_editor.setPlaceholderText("Enter signature HTML...\nSupports: {name} {email} {company} {phone} {title} {website}")
        self._signature_editor.setMaximumHeight(120)
        sg_lay.addWidget(self._signature_editor)

        sig_btn_row = QHBoxLayout()
        load_html = QPushButton("Load HTML File")
        load_html.clicked.connect(self._load_html_file)
        sig_btn_row.addWidget(load_html)
        sig_btn_row.addStretch()
        sg_lay.addLayout(sig_btn_row)

        sig_hint = QLabel("Variables: {name} {email} {company} {phone} {title} {website}")
        sig_hint.setProperty("hint", "true")
        sg_lay.addWidget(sig_hint)
        opts_layout.addWidget(sig_group)

        # Reply-To
        reply_group = QGroupBox("Reply-To Address")
        rg_lay = QVBoxLayout(reply_group)
        self._chk_reply = QCheckBox("Set Reply-To Address")
        rg_lay.addWidget(self._chk_reply)

        self._reply_to = QLineEdit()
        self._reply_to.setPlaceholderText("reply@yourdomain.com")
        rg_lay.addWidget(self._reply_to)

        reply_mode_group = QHBoxLayout()
        self._reply_same = QRadioButton("Same for all")
        self._reply_indv = QRadioButton("Individual (CSV)")
        self._reply_same.setChecked(True)
        reply_mode_group.addWidget(self._reply_same)
        reply_mode_group.addWidget(self._reply_indv)
        rg_lay.addLayout(reply_mode_group)
        opts_layout.addWidget(reply_group)

        content.addWidget(options)

        # Action buttons
        action_row = QHBoxLayout()
        self._btn_apply_all = QPushButton("Apply to All Accounts")
        self._btn_apply_all.setProperty("primary", "true")
        self._btn_apply_all.clicked.connect(self._on_apply_all)
        self._btn_apply_sel = QPushButton("Apply to Selected")
        self._btn_apply_sel.clicked.connect(self._on_apply_selected)
        self._btn_stop = QPushButton("Stop")
        self._btn_stop.setProperty("danger", "true")
        self._btn_stop.setEnabled(False)
        action_row.addWidget(self._btn_apply_all)
        action_row.addWidget(self._btn_apply_sel)
        action_row.addStretch()
        action_row.addWidget(self._btn_stop)
        content.addLayout(action_row)

        # Progress
        self._progress = QProgressBar()
        self._progress.setVisible(False)
        content.addWidget(self._progress)

        self._status_label = QLabel("")
        self._status_label.setProperty("hint", "true")
        content.addWidget(self._status_label)

        content.addStretch()

        top = QVBoxLayout(self)
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(root)

        self._btn_stop.clicked.connect(self._stop)

    def _browse_photo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Profile Photo", "",
            "Images (*.jpg *.jpeg *.png *.bmp);;All Files (*)"
        )
        if path:
            self._photo_path.setText(path)

    def _load_html_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Load Signature HTML", "", "HTML Files (*.html *.htm);;All Files (*)"
        )
        if path:
            with open(path, "r", encoding="utf-8") as f:
                self._signature_editor.setPlainText(f.read())

    def _on_apply_all(self):
        if not self._accounts_getter:
            return
        accounts = self._accounts_getter()
        if not accounts:
            QMessageBox.information(self, "No Accounts", "Import accounts first in the Accounts tab.")
            return
        self._run(accounts)

    def _on_apply_selected(self):
        if not self._selected_getter:
            self._on_apply_all()
            return
        accounts = self._selected_getter()
        if not accounts:
            QMessageBox.information(self, "No Selection", "Select accounts in the Accounts tab first.")
            return
        self._run(accounts)

    def _run(self, accounts: list[Account]):
        if self._running:
            return
        profile_settings = self.get_profile_settings()
        enabled = any([
            profile_settings.change_photo,
            profile_settings.change_name,
            profile_settings.change_signature,
            profile_settings.change_reply_to,
        ])
        if not enabled:
            QMessageBox.information(self, "Nothing to Apply", "Enable at least one change option above.")
            return

        self._running = True
        self._btn_apply_all.setEnabled(False)
        self._btn_apply_sel.setEnabled(False)
        self._btn_stop.setEnabled(True)
        self._progress.setVisible(True)
        self._progress.setMaximum(len(accounts))
        self._progress.setValue(0)
        self._status_label.setText("Starting profile edit pipeline...")

        vault = SessionVault()

        class _Worker(QThread):
            progress = pyqtSignal(int, int, str)
            finished_with = pyqtSignal(int)

            def __init__(self, accounts, settings, profile_settings, vault, running_flag):
                super().__init__()
                self._accs = accounts
                self._settings = settings
                self._profile = profile_settings
                self._vault = vault
                self._live = running_flag

            def run(self):
                import asyncio
                from core.automation import ProfileEngine
                engine = ProfileEngine(self._settings, self._vault, self._live)
                engine._profile_settings = self._profile

                async def _drive():
                    total = len(self._accs)
                    results = await engine.run(self._accs, progress=self._emit_progress)
                    done = sum(1 for r in results if r.get("status") == "COMPLETE")
                    self.finished_with.emit(done)

                asyncio.run(_drive())

            async def _emit_progress(self, done, total, status, res):
                self.progress.emit(done, total, status)

        self._worker = _Worker(accounts, self._settings, profile_settings, vault,
                               lambda: self._running)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_with.connect(self._on_complete)
        self._worker.start()

    def _stop(self):
        self._running = False
        self._btn_stop.setEnabled(False)
        self._status_label.setText("Stopping...")

    @pyqtSlot(int, int, str)
    def _on_progress(self, done: int, total: int, status: str):
        self._progress.setValue(min(done, total))
        self._status_label.setText(f"{status} ({done}/{total})")
        self.progress_updated.emit(done, total)

    @pyqtSlot(int)
    def _on_complete(self, completed: int):
        self._running = False
        self._btn_apply_all.setEnabled(True)
        self._btn_apply_sel.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._status_label.setText(f"Done. {completed} account(s) completed.")
        self.operation_complete.emit("ok", f"{completed} account(s) processed.")

    def get_profile_settings(self) -> ProfileSettings:
        return ProfileSettings(
            change_photo=self._chk_photo.isChecked(),
            photo_path=self._photo_path.text(),
            photo_mode="same" if self._photo_same.isChecked() else "individual",
            change_name=self._chk_name.isChecked(),
            name_first=self._name_first.text(),
            name_last=self._name_last.text(),
            name_mode="same" if self._name_same.isChecked() else "template",
            name_template=self._name_template.text(),
            change_signature=self._chk_sig.isChecked(),
            signature_html=self._signature_editor.toPlainText(),
            signature_mode="same",
            change_reply_to=self._chk_reply.isChecked(),
            reply_to_address=self._reply_to.text(),
            reply_to_mode="same" if self._reply_same.isChecked() else "individual",
        )

    def set_progress(self, done: int, total: int):
        self._progress.setVisible(True)
        self._progress.setMaximum(total)
        self._progress.setValue(done)

    def _load_defaults(self):
        pass
