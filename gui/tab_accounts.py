from __future__ import annotations

import csv
import json
import os
import re

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView,
    QToolBar, QPushButton, QMessageBox, QFileDialog, QApplication, QGroupBox,
    QMenu, QProgressBar, QLabel, QHBoxLayout,
)
from PyQt6.QtCore import Qt, pyqtSignal, pyqtSlot, QThread
from PyQt6.QtGui import QFont

from models import Account
from core.app_controller import AppController
from gui.page_shell import page_shell, spacer
from gui.account_parser import parse_account_line, make_account, EMAIL_RE
from core.totp import current_code, is_available


_MONO_FONT = QFont("Consolas", 12)
_MONO_FONT.setStyleHint(QFont.StyleHint.Monospace)


class AccountsTab(QWidget):
    accounts_changed = pyqtSignal(int)

    COLUMNS = ["\u2713", "#", "Email", "Password", "Proxy", "Recovery", "TOTP Key", "2FA Code", "Status"]

    def __init__(self, ctrl: AppController | None = None):
        super().__init__()
        self._ctrl = ctrl

        root, content, header = page_shell(
            "▤", "Accounts",
            "Import, paste, or add Gmail credentials to process")

        self._accounts: list[Account] = []

        # toolbar card — import row
        toolbar_card = QGroupBox()
        toolbar_card.setProperty("card", "true")
        tb_layout = QVBoxLayout(toolbar_card)
        tb_layout.setContentsMargins(16, 18, 16, 18)
        tb_layout.setSpacing(8)

        import_bar = QToolBar()
        import_bar.setMovable(False)
        self._btn_import_csv = QPushButton("Import CSV")
        self._btn_import_csv.setProperty("add", "true")
        self._btn_import_csv.setProperty("compact", "true")
        self._btn_import_txt = QPushButton("Import TXT")
        self._btn_import_txt.setProperty("add", "true")
        self._btn_import_txt.setProperty("compact", "true")
        self._btn_add_single = QPushButton("Add Single")
        self._btn_add_single.setProperty("add", "true")
        self._btn_add_single.setProperty("compact", "true")
        self._btn_paste = QPushButton("Paste")
        self._btn_paste.setProperty("add", "true")
        self._btn_paste.setProperty("compact", "true")
        self._btn_copy_code = QPushButton("Copy 2FA")
        self._btn_copy_code.setProperty("compact", "true")
        for btn in [self._btn_import_csv, self._btn_import_txt, self._btn_add_single,
                     self._btn_paste, spacer(), self._btn_copy_code]:
            import_bar.addWidget(btn)
        tb_layout.addWidget(import_bar)

        # action row — select / delete / edit
        action_bar = QToolBar()
        action_bar.setMovable(False)
        self._btn_select_all = QPushButton("Select All")
        self._btn_select_all.setProperty("select", "true")
        self._btn_select_all.setProperty("compact", "true")
        self._btn_uncheck = QPushButton("Uncheck All")
        self._btn_uncheck.setProperty("select", "true")
        self._btn_uncheck.setProperty("compact", "true")
        self._btn_invert = QPushButton("Invert")
        self._btn_invert.setProperty("compact", "true")
        self._btn_select = QPushButton("Sel by Status")
        self._btn_select.setProperty("select", "true")
        self._btn_select.setProperty("compact", "true")
        self._btn_bulk_edit = QPushButton("Bulk Edit")
        self._btn_bulk_edit.setProperty("edit", "true")
        self._btn_bulk_edit.setProperty("compact", "true")
        self._btn_reset_status = QPushButton("Reset Status")
        self._btn_reset_status.setProperty("edit", "true")
        self._btn_reset_status.setProperty("compact", "true")
        self._btn_remove = QPushButton("Remove")
        self._btn_remove.setProperty("danger", "true")
        self._btn_remove.setProperty("compact", "true")
        self._btn_delete_all = QPushButton("Delete All")
        self._btn_delete_all.setProperty("danger", "true")
        self._btn_delete_all.setProperty("compact", "true")
        for btn in [self._btn_select_all, self._btn_uncheck, self._btn_invert,
                     self._btn_select, spacer(), self._btn_bulk_edit,
                     self._btn_reset_status, self._btn_remove, self._btn_delete_all]:
            action_bar.addWidget(btn)
        tb_layout.addWidget(action_bar)

        # automation row — login + 2FA only
        auto_bar = QToolBar()
        auto_bar.setMovable(False)
        self._btn_login_all = QPushButton("Login All")
        self._btn_login_all.setProperty("primary", "true")
        self._btn_login_all.setProperty("compact", "true")
        self._btn_login_sel = QPushButton("Login Selected")
        self._btn_login_sel.setProperty("primary", "true")
        self._btn_login_sel.setProperty("compact", "true")
        self._btn_pause = QPushButton("Pause")
        self._btn_pause.setProperty("compact", "true")
        self._btn_stop = QPushButton("Stop")
        self._btn_stop.setProperty("danger", "true")
        self._btn_stop.setProperty("compact", "true")
        for btn in [self._btn_login_all, self._btn_login_sel,
                     spacer(), self._btn_pause, self._btn_stop]:
            auto_bar.addWidget(btn)

        self._progress = QProgressBar()
        self._progress.setVisible(False)
        self._eta_label = QLabel("ETA: --")

        auto_row = QHBoxLayout()
        auto_row.addWidget(self._progress, stretch=1)
        auto_row.addWidget(self._eta_label)
        auto_container = QVBoxLayout()
        auto_container.setContentsMargins(0, 0, 0, 0)
        auto_container.setSpacing(4)
        auto_container.addWidget(auto_bar)
        auto_container.addLayout(auto_row)

        tb_layout.addLayout(auto_container)

        self._btn_login_all.clicked.connect(self._login_all)
        self._btn_login_sel.clicked.connect(self._login_selected)
        self._btn_pause.clicked.connect(self._pause)
        self._btn_stop.clicked.connect(self._stop)

        self._running = False
        self._paused = False
        self._worker = None

        self._btn_import_csv.clicked.connect(self._import_csv_dialog)
        self._btn_import_txt.clicked.connect(self._import_txt_dialog)
        self._btn_add_single.clicked.connect(self._add_single_dialog)
        self._btn_remove.clicked.connect(self._remove_selected)
        self._btn_delete_all.clicked.connect(self._delete_all)
        self._btn_paste.clicked.connect(self._paste_clipboard)
        self._btn_copy_code.clicked.connect(self._copy_2fa_code)
        self._btn_select_all.clicked.connect(self._select_all)
        self._btn_uncheck.clicked.connect(self._uncheck_all)
        self._btn_invert.clicked.connect(self._invert_selection)
        self._btn_select.clicked.connect(self._select_by_status_menu)
        self._btn_bulk_edit.clicked.connect(self._bulk_edit)
        self._btn_reset_status.clicked.connect(self._reset_status)

        from PyQt6.QtCore import QTimer
        self._totp_timer = QTimer(self)
        self._totp_timer.setInterval(1000)
        self._totp_timer.timeout.connect(self._refresh_2fa_codes)
        self._totp_timer.start()

        content.addWidget(toolbar_card)

        # table card
        table_card = QGroupBox()
        table_card.setProperty("card", "true")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(0, 0, 0, 0)

        self._table = QTableWidget(0, len(self.COLUMNS))
        self._table.setHorizontalHeaderLabels(self.COLUMNS)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(32)
        t_layout.addWidget(self._table)

        self._load_accounts()

        content.addWidget(table_card, stretch=1)

        top = QVBoxLayout(self)
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(root)

    _ACCOUNTS_FILE = "data/accounts.json"

    def _save_accounts(self):
        os.makedirs("data", exist_ok=True)
        with open(self._ACCOUNTS_FILE, "w") as f:
            json.dump([a.to_dict() for a in self._accounts], f, indent=2)

    def _load_accounts(self):
        if not os.path.exists(self._ACCOUNTS_FILE):
            return
        try:
            with open(self._ACCOUNTS_FILE) as f:
                raw = json.load(f)
            self._accounts = [Account.from_dict(d) for d in raw]
            self._dedupe()
            self._refresh_table()
        except Exception as e:
            import logging
            logging.getLogger("accounts").warning("failed to load accounts: %s", e)

    def _dedupe(self):
        """Remove duplicate accounts by email (case-insensitive), keep first seen."""
        seen = set()
        unique = []
        for acc in self._accounts:
            key = acc.email.strip().lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(acc)
        self._accounts = unique

    def accounts(self) -> list[Account]:
        return self._accounts

    def _refresh_table(self):
        self._table.setRowCount(len(self._accounts))
        for i, acc in enumerate(self._accounts):
            chk = QTableWidgetItem()
            chk.setCheckState(Qt.CheckState.Unchecked)
            chk.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            chk.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(i, 0, chk)
            self._table.setItem(i, 1, QTableWidgetItem(str(i + 1)))
            self._table.setItem(i, 2, QTableWidgetItem(acc.email))
            masked = "******" if acc.password else ""
            self._table.setItem(i, 3, QTableWidgetItem(masked))
            self._table.setItem(i, 4, QTableWidgetItem(acc.proxy or ""))
            self._table.setItem(i, 5, QTableWidgetItem("******" if acc.recovery_email else ""))
            self._table.setItem(i, 6, QTableWidgetItem("******" if acc.totp_secret else ""))
            code = current_code(acc.totp_secret) if acc.totp_secret else ""
            code_item = QTableWidgetItem(code or "")
            if code:
                code_item.setFont(_MONO_FONT)
            self._table.setItem(i, 7, code_item)
            self._table.setItem(i, 8, QTableWidgetItem(acc.status))
        self._resize_columns()
        self.accounts_changed.emit(len(self._accounts))
        self._save_accounts()
        if self._ctrl:
            self._ctrl.set_accounts(list(self._accounts))

    def _resize_columns(self):
        """Size columns to content but never narrower than the header label."""
        header = self._table.horizontalHeader()
        header.setMinimumSectionSize(80)
        self._table.resizeColumnsToContents()
        fm = header.fontMetrics()
        for c in range(self._table.columnCount()):
            label = self.COLUMNS[c] if c < len(self.COLUMNS) else ""
            need = fm.horizontalAdvance(label) + 32
            if self._table.columnWidth(c) < need:
                self._table.setColumnWidth(c, need)

    def _refresh_2fa_codes(self):
        """Update only the live 2FA code column every second."""
        for i, acc in enumerate(self._accounts):
            if not acc.totp_secret:
                continue
            item = self._table.item(i, 7)
            if item is None:
                continue
            code = current_code(acc.totp_secret) or ""
            if item.text() != code:
                item.setText(code)

    def _copy_2fa_code(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "Copy 2FA Code", "Select a row with a 2FA secret first.")
            return
        codes = []
        for r in rows:
            acc = self._accounts[r]
            if acc.totp_secret:
                codes.append(f"{acc.email}:{current_code(acc.totp_secret)}")
        if codes:
            QApplication.clipboard().setText("\n".join(codes))
            QMessageBox.information(self, "Copied", f"Copied {len(codes)} 2FA code(s) to clipboard.")

    def _add_accounts(self, accounts: list[Account]):
        existing = {a.email.strip().lower() for a in self._accounts}
        added = 0
        for acc in accounts:
            key = acc.email.strip().lower()
            if EMAIL_RE.match(acc.email) and acc.password and key not in existing:
                self._accounts.append(acc)
                existing.add(key)
                added += 1
        self._refresh_table()
        return added

    def _set_all_checks(self, state: Qt.CheckState):
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is not None:
                item.setCheckState(state)

    def _uncheck_all(self):
        self._set_all_checks(Qt.CheckState.Unchecked)

    def _select_by_status_menu(self):
        statuses = sorted({a.status for a in self._accounts})
        menu = QMenu(self)
        for s in statuses:
            act = menu.addAction(s)
            act.setData(s)
        act = menu.addAction("— All —")
        act.setData(None)
        chosen = menu.exec(self._btn_select.mapToGlobal(
            self._btn_select.rect().bottomLeft()))
        if chosen is None:
            return
        target = chosen.data()
        self._set_all_checks(Qt.CheckState.Unchecked)
        for r, acc in enumerate(self._accounts):
            if target is None or acc.status == target:
                item = self._table.item(r, 0)
                if item is not None:
                    item.setCheckState(Qt.CheckState.Checked)

    def _delete_all(self):
        if not self._accounts:
            return
        reply = QMessageBox.question(
            self, "Delete All",
            f"Remove ALL {len(self._accounts)} accounts?\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._accounts.clear()
            self._refresh_table()

    def _select_all(self):
        # toggle: if everything already checked, uncheck all
        all_checked = all(
            (self._table.item(r, 0) and
             self._table.item(r, 0).checkState() == Qt.CheckState.Checked)
            for r in range(self._table.rowCount())
        ) if self._table.rowCount() else False
        self._set_all_checks(
            Qt.CheckState.Unchecked if all_checked else Qt.CheckState.Checked)

    def _selected_rows(self) -> list[int]:
        """Rows that are either checkbox-checked OR highlighted (union)."""
        rows = {item.row() for item in self._table.selectedItems()}
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                rows.add(r)
        return sorted(rows)

    def _invert_selection(self):
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is None:
                continue
            new = (Qt.CheckState.Unchecked
                   if item.checkState() == Qt.CheckState.Checked
                   else Qt.CheckState.Checked)
            item.setCheckState(new)

    def _reset_status(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "Reset Status",
                                    "Select one or more accounts first.")
            return
        reply = QMessageBox.question(
            self, "Reset Status",
            f"Reset {len(rows)} account(s) to IMPORTED so they are reprocessed?\n"
            "This also clears their app password.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        for r in rows:
            if r < len(self._accounts):
                self._accounts[r].status = "IMPORTED"
                self._accounts[r].app_password = None
                self._accounts[r].error_message = None
        self._refresh_table()

    def _bulk_edit(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "Bulk Edit",
                                    "Select one or more accounts first.")
            return
        from PyQt6.QtWidgets import (
            QDialog, QFormLayout, QLineEdit, QComboBox, QCheckBox, QDialogButtonBox,
        )
        from constants import ACCOUNT_STATUSES

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Bulk Edit ({len(rows)} accounts)")
        dlg.setFixedWidth(460)
        form = QFormLayout(dlg)
        form.setContentsMargins(20, 20, 20, 20)
        form.setSpacing(10)

        # each field has an enable checkbox — only checked fields are applied
        chk_proxy = QCheckBox("Set proxy")
        ed_proxy = QLineEdit()
        ed_proxy.setPlaceholderText("scheme://host:port  (blank = clear proxy)")
        form.addRow(chk_proxy, ed_proxy)

        chk_recovery = QCheckBox("Set recovery email")
        ed_recovery = QLineEdit()
        ed_recovery.setPlaceholderText("recovery@example.com  (blank = clear)")
        form.addRow(chk_recovery, ed_recovery)

        chk_status = QCheckBox("Set status")
        cb_status = QComboBox()
        cb_status.addItems(ACCOUNT_STATUSES)
        form.addRow(chk_status, cb_status)

        chk_clear_app = QCheckBox("Clear app password")
        form.addRow(chk_clear_app)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        for r in rows:
            if r >= len(self._accounts):
                continue
            acc = self._accounts[r]
            if chk_proxy.isChecked():
                acc.proxy = ed_proxy.text().strip() or None
            if chk_recovery.isChecked():
                acc.recovery_email = ed_recovery.text().strip() or None
            if chk_status.isChecked():
                acc.status = cb_status.currentText()
            if chk_clear_app.isChecked():
                acc.app_password = None
        self._refresh_table()

    def import_csv(self, path: str):
        parsed = []
        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            for row in reader:
                if not row or not row[0].strip():
                    continue
                # CSV columns are position-based, but still smart-detect proxy vs totp
                fields = parse_account_line(":".join(row))
                if fields:
                    parsed.append(make_account(fields))
        self._add_accounts(parsed)

    def import_txt(self, path: str):
        parsed = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                fields = parse_account_line(line)
                if fields:
                    parsed.append(make_account(fields))
        self._add_accounts(parsed)

    def _import_csv_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import CSV", "", "CSV Files (*.csv);;All Files (*)")
        if path:
            self.import_csv(path)

    def _import_txt_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import TXT", "", "Text Files (*.txt);;All Files (*)")
        if path:
            self.import_txt(path)

    def _add_single_dialog(self):
        from PyQt6.QtWidgets import QDialog, QFormLayout, QLineEdit, QDialogButtonBox

        dlg = QDialog(self)
        dlg.setWindowTitle("Add Account")
        dlg.setFixedWidth(420)
        form = QFormLayout(dlg)
        form.setContentsMargins(20, 20, 20, 20)
        form.setSpacing(12)

        ed_email = QLineEdit()
        ed_pass = QLineEdit()
        ed_pass.setEchoMode(QLineEdit.EchoMode.Password)
        ed_proxy = QLineEdit()
        ed_totp = QLineEdit()

        form.addRow("Email:", ed_email)
        form.addRow("Password:", ed_pass)
        form.addRow("Proxy:", ed_proxy)
        form.addRow("TOTP Secret:", ed_totp)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)

        if dlg.exec() == QDialog.DialogCode.Accepted:
            email = ed_email.text().strip()
            password = ed_pass.text().strip()
            if email and password:
                self._add_accounts([Account(
                    email=email, password=password,
                    proxy=ed_proxy.text().strip() or None,
                    totp_secret=ed_totp.text().strip() or None,
                )])

    def _remove_selected(self):
        rows = self._selected_rows()
        if not rows:
            return
        reply = QMessageBox.question(
            self, "Confirm", f"Remove {len(rows)} account(s)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            for row in sorted(rows, reverse=True):
                if row < len(self._accounts):
                    del self._accounts[row]
            self._refresh_table()

    def _paste_clipboard(self):
        cb = QApplication.clipboard()
        text = cb.text().strip()
        if not text:
            return

        lines = [l.strip() for l in text.splitlines() if l.strip()]
        parsed = []

        for line in lines:
            fields = parse_account_line(line)
            if fields:
                parsed.append(make_account(fields))

        if parsed:
            self._add_accounts(parsed)

    # ── login automation (LoginEngine: login + 2FA only) ────────────
    progress_updated = pyqtSignal(int, int, str)
    process_done = pyqtSignal()

    def _login_all(self):
        accounts = list(self._accounts)
        if not accounts:
            QMessageBox.information(self, "No Accounts", "Import accounts first.")
            return
        self._start_login(accounts)

    def _login_selected(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "No Selection", "Select accounts first.")
            return
        accounts = [self._accounts[r] for r in rows if r < len(self._accounts)]
        if not accounts:
            return
        self._start_login(accounts)

    def _start_login(self, accounts):
        if self._running:
            return
        self._running = True
        self._paused = False
        self._btn_login_all.setEnabled(False)
        self._btn_login_sel.setEnabled(False)
        self._progress.setVisible(True)
        self._progress.setMaximum(len(accounts))
        self._progress.setValue(0)
        self._eta_label.setText("ETA: --")
        self._do_login(accounts)

    def _pause(self):
        self._paused = not self._paused
        self._btn_pause.setText("Resume" if self._paused else "Pause")

    def _stop(self):
        self._running = False
        self._paused = False
        if hasattr(self, '_worker') and self._worker is not None and self._worker.isRunning():
            self._worker.requestInterruption()
            if not self._worker.wait(5000):
                self._worker.terminate()
                self._worker.wait(3000)
        self._btn_login_all.setEnabled(True)
        self._btn_login_sel.setEnabled(True)
        self._btn_pause.setText("Pause")
        self._progress.setVisible(False)
        self._eta_label.setText("ETA: --")
        self._refresh_table()
        self.process_done.emit()

    def _do_login(self, accounts):
        from core.session_vault import SessionVault
        vault = SessionVault()

        class _Worker(QThread):
            progress = pyqtSignal(int, int, str)
            row_updated = pyqtSignal(int, str)  # row, status

            def __init__(self, accounts, settings, vault, running_flag, paused_flag):
                super().__init__()
                self._accs = accounts
                self._settings = settings
                self._vault = vault
                self._live = lambda: running_flag() and not self.isInterruptionRequested()
                self._pflag = paused_flag

            def run(self):
                import asyncio, json, os
                from constants import DEFAULT_SETTINGS
                from core.automation import LoginEngine
                fresh = dict(DEFAULT_SETTINGS)
                sp = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "settings.json")
                if os.path.exists(sp):
                    try:
                        with open(sp) as f:
                            loaded = json.load(f)
                            fresh = {**fresh, **loaded}
                    except Exception:
                        pass
                engine = LoginEngine(fresh, self._vault, self._live, self._pflag)

                async def _drive():
                    await engine.run(self._accs, progress=self._emit_progress)
                    self.progress.emit(len(self._accs), len(self._accs), "Complete")

                asyncio.run(_drive())

            async def _emit_progress(self, done, total, status, res):
                self.progress.emit(done, total, f"{status} ({done}/{total})")
                i = done - 1
                if 0 <= i < len(self._accs):
                    self.row_updated.emit(i, self._accs[i].status)

        self._worker = _Worker(accounts, {}, vault,
                               lambda: self._running, lambda: self._paused)
        self._worker.progress.connect(self._on_login_progress)
        self._worker.row_updated.connect(self._on_login_row)
        self._worker.finished.connect(self._on_login_done)
        self._worker.start()

    @pyqtSlot(int, int, str)
    def _on_login_progress(self, done, total, msg):
        self._progress.setValue(min(done, total))
        if done > 0 and total > 0:
            self._eta_label.setText(f"{done}/{total}")
        self.progress_updated.emit(done, total, msg)

    @pyqtSlot(int, str)
    def _on_login_row(self, row, status):
        if 0 <= row < self._table.rowCount():
            self._table.setItem(row, 8, QTableWidgetItem(status))

    @pyqtSlot()
    def _on_login_done(self):
        self._running = False
        self._btn_login_all.setEnabled(True)
        self._btn_login_sel.setEnabled(True)
        self._progress.setVisible(False)
        self._refresh_table()
        self.process_done.emit()
