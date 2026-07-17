from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QProgressBar,
    QSpinBox, QCheckBox, QLineEdit, QFileDialog, QMessageBox, QSizePolicy,
    QMenu, QToolBar, QApplication,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
from PyQt6.QtGui import QFont, QClipboard

from constants import DEFAULT_SETTINGS
from models import Account
from core.app_controller import AppController
from core.export_manager import ExportManager
from core.smtp_tester import SMTPTester
from core.automation import AutomationEngine
from core.session_vault import SessionVault
from gui.page_shell import page_shell, spacer


class AppPasswordsTab(QWidget):
    accounts_changed = pyqtSignal(int)
    progress_updated = pyqtSignal(int, int, str)
    process_done = pyqtSignal()

    COLUMNS = ["\u2713", "#", "Email", "Account Password", "Recovery Email", "TOTP Secret", "App Password", "Status"]

    def __init__(self, ctrl: AppController | None = None, accounts_tab=None):
        super().__init__()
        self._ctrl = ctrl
        self._accounts_getter = (lambda: ctrl.accounts) if ctrl else (lambda: [])
        self._accounts: list[Account] = []
        self._selected_accounts: list[Account] = []
        self._settings = ctrl.settings if ctrl else dict(DEFAULT_SETTINGS)
        self._accounts_tab = accounts_tab
        self._running = False
        self._paused = False
        self._show_passwords = False
        self._export_mgr = ExportManager()

        root, content, header = page_shell(
            "⚒", "App Passwords",
            "Generate 16-char app passwords via automated Google flow")

        self._setup_header(content)
        self._setup_settings(content)

        # ── progress bar ──
        self._progress = QProgressBar()
        self._progress.setMaximum(100)
        self._progress.setValue(0)
        self._eta_label = QLabel("ETA: --")
        self._eta_label.setProperty("hint", "true")
        content.addWidget(self._progress)
        content.addWidget(self._eta_label)

        # ── export buttons ──
        export_card = QGroupBox()
        export_card.setProperty("card", "true")
        export_layout = QHBoxLayout(export_card)
        export_layout.setContentsMargins(16, 16, 16, 16)
        self._btn_export_csv = QPushButton("Export CSV")
        self._btn_export_txt = QPushButton("Export TXT")
        self._btn_export_both = QPushButton("Export Both")
        for btn in [self._btn_export_csv, self._btn_export_txt, self._btn_export_both]:
            export_layout.addWidget(btn)
        content.addWidget(export_card)

        self._btn_export_csv.clicked.connect(lambda: self._do_export("csv"))
        self._btn_export_txt.clicked.connect(lambda: self._do_export("txt"))
        self._btn_export_both.clicked.connect(lambda: self._do_export("both"))

        # ── mass select / delete toolbar ──
        select_card = QGroupBox()
        select_card.setProperty("card", "true")
        slayout = QVBoxLayout(select_card)
        slayout.setContentsMargins(16, 10, 16, 10)
        slayout.setSpacing(6)
        action_bar = QToolBar()
        action_bar.setMovable(False)
        self._btn_sel_all = QPushButton("Select All")
        self._btn_sel_all.setProperty("select", "true")
        self._btn_sel_all.setProperty("compact", "true")
        self._btn_uncheck = QPushButton("Uncheck All")
        self._btn_uncheck.setProperty("select", "true")
        self._btn_uncheck.setProperty("compact", "true")
        self._btn_invert = QPushButton("Invert")
        self._btn_invert.setProperty("compact", "true")
        self._btn_sel_by = QPushButton("Sel by Status")
        self._btn_sel_by.setProperty("select", "true")
        self._btn_sel_by.setProperty("compact", "true")
        self._btn_remove = QPushButton("Remove")
        self._btn_remove.setProperty("danger", "true")
        self._btn_remove.setProperty("compact", "true")
        self._btn_delete_all = QPushButton("Delete All")
        self._btn_delete_all.setProperty("danger", "true")
        self._btn_delete_all.setProperty("compact", "true")
        for b in [self._btn_sel_all, self._btn_uncheck, self._btn_invert,
                   self._btn_sel_by, self._btn_remove, self._btn_delete_all]:
            action_bar.addWidget(b)
        slayout.addWidget(action_bar)
        content.addWidget(select_card)

        self._btn_sel_all.clicked.connect(self._select_all)
        self._btn_sel_by.clicked.connect(self._select_by_status_menu)
        self._btn_uncheck.clicked.connect(self._uncheck_all)
        self._btn_invert.clicked.connect(self._invert_selection)
        self._btn_remove.clicked.connect(self._remove_selected)
        self._btn_delete_all.clicked.connect(self._delete_all)

        # ── results table ──
        table_card = QGroupBox()
        table_card.setProperty("card", "true")
        table_card.setMinimumHeight(260)
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(0, 0, 0, 0)
        self._table = QTableWidget(0, len(self.COLUMNS))
        self._table.setHorizontalHeaderLabels(self.COLUMNS)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self._table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._table.verticalHeader().setMinimumSectionSize(30)
        self._table.verticalHeader().setDefaultSectionSize(32)
        t_layout.addWidget(self._table, stretch=1)
        content.addWidget(table_card, stretch=1)

        self._refresh_table()

        top = QVBoxLayout(self)
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(root)

    def _setup_header(self, content):
        card = QGroupBox()
        card.setProperty("card", "true")
        inner = QVBoxLayout(card)
        inner.setContentsMargins(16, 16, 16, 16)
        inner.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("App Name:"))
        self._app_name = QLineEdit(DEFAULT_SETTINGS["app_name_label"])
        self._app_name.setFixedWidth(200)
        header_layout.addWidget(self._app_name)
        header_layout.addStretch()
        inner.addLayout(header_layout)

        btn_layout = QHBoxLayout()
        self._btn_start_all = QPushButton("Start All")
        self._btn_start_all.setProperty("primary", "true")
        self._btn_pause = QPushButton("Pause")
        self._btn_stop = QPushButton("Stop")
        self._btn_stop.setProperty("danger", "true")
        self._btn_start_selected = QPushButton("Start Selected")
        self._btn_show_pw = QPushButton("Show")
        self._btn_show_pw.setCheckable(True)
        self._btn_show_pw.setProperty("compact", "true")
        self._btn_delete_gmail = QPushButton("Delete from Gmail")
        self._btn_delete_gmail.setProperty("danger", "true")
        self._btn_delete_gmail.setProperty("compact", "true")
        self._btn_delete_gmail.setToolTip("Delete existing app passwords from Gmail for selected accounts")
        self._btn_clear_local = QPushButton("Clear App PWs")
        self._btn_clear_local.setProperty("danger", "true")
        self._btn_clear_local.setProperty("compact", "true")
        self._btn_clear_local.setToolTip("Clear saved app passwords locally and reset status")
        for btn in [self._btn_start_all, self._btn_pause, self._btn_stop, spacer(),
                     self._btn_start_selected, spacer(), self._btn_show_pw, spacer(),
                     self._btn_delete_gmail, self._btn_clear_local]:
            btn_layout.addWidget(btn)
        inner.addLayout(btn_layout)

        # ── delete progress row ──
        self._delete_progress = QProgressBar()
        self._delete_progress.setVisible(False)
        self._delete_status = QLabel("")
        self._delete_status.setProperty("hint", "true")
        self._delete_status.setVisible(False)
        delete_row = QHBoxLayout()
        delete_row.addWidget(self._delete_progress, stretch=1)
        delete_row.addWidget(self._delete_status)
        inner.addLayout(delete_row)

        # ── manual app password entry ──
        manual_row = QHBoxLayout()
        manual_row.addWidget(QLabel("Manual App Password:"))
        self._manual_pw = QLineEdit()
        self._manual_pw.setPlaceholderText("Paste an app password or type one")
        self._manual_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self._btn_set_sel = QPushButton("Set for Selected")
        self._btn_set_sel.setProperty("add", "true")
        self._btn_set_sel.setProperty("compact", "true")
        self._btn_set_all = QPushButton("Set for All")
        self._btn_set_all.setProperty("add", "true")
        self._btn_set_all.setProperty("compact", "true")
        self._btn_set_show = QPushButton("Show PW")
        self._btn_set_show.setCheckable(True)
        self._btn_set_show.setProperty("compact", "true")
        self._btn_copy = QPushButton("Copy")
        self._btn_copy.setProperty("compact", "true")
        for btn in [self._manual_pw, spacer(), self._btn_set_sel, self._btn_set_all, self._btn_set_show, self._btn_copy]:
            manual_row.addWidget(btn)
        inner.addLayout(manual_row)

        self._btn_delete_gmail.clicked.connect(self._delete_from_gmail)
        self._btn_clear_local.clicked.connect(self._clear_local_passwords)

        self._btn_start_all.clicked.connect(self._start_all)
        self._btn_pause.clicked.connect(self._pause)
        self._btn_stop.clicked.connect(self._stop)
        self._btn_start_selected.clicked.connect(self._start_selected)
        self._btn_show_pw.toggled.connect(self._toggle_show_passwords)
        self._btn_set_sel.clicked.connect(self._set_manual_selected)
        self._btn_set_all.clicked.connect(self._set_manual_all)
        self._btn_set_show.toggled.connect(self._toggle_manual_pw_visible)
        self._btn_copy.clicked.connect(self._copy_last_pw)

        content.addWidget(card)

    def _setup_settings(self, content):
        grp = QGroupBox("Automation Settings")
        grp.setProperty("card", "true")
        layout = QHBoxLayout(grp)

        self._chk_2fa = QCheckBox("Enable 2FA")
        self._chk_2fa.setChecked(True)
        self._chk_skip = QCheckBox("Skip Errors")
        self._chk_screenshots = QCheckBox("Screenshots on Error")
        self._chk_screenshots.setChecked(True)

        layout.addWidget(self._chk_2fa)
        layout.addWidget(self._chk_skip)
        layout.addWidget(self._chk_screenshots)

        layout.addWidget(QLabel("Delay Min (s):"))
        self._spin_min = QSpinBox()
        self._spin_min.setRange(1, 600)
        self._spin_min.setValue(DEFAULT_SETTINGS["min_delay"])
        layout.addWidget(self._spin_min)

        layout.addWidget(QLabel("Max (s):"))
        self._spin_max = QSpinBox()
        self._spin_max.setRange(1, 600)
        self._spin_max.setValue(DEFAULT_SETTINGS["max_delay"])
        layout.addWidget(self._spin_max)

        content.addWidget(grp)

    def set_accounts(self, accounts: list[Account]):
        self._accounts = accounts
        self._refresh_table()

    def _toggle_show_passwords(self, checked: bool):
        self._show_passwords = checked
        self._btn_show_pw.setText("Hide" if checked else "Show")
        self._refresh_table()

    def _toggle_manual_pw_visible(self, checked: bool):
        self._manual_pw.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)

    def _set_manual_selected(self):
        pw = self._manual_pw.text().strip()
        if not pw:
            QMessageBox.warning(self, "No Password", "Enter an app password first.")
            return
        rows = self._selected_rows()
        if not rows:
            QMessageBox.warning(self, "No Selection", "Check accounts in the table first.")
            return
        for r in rows:
            if r < len(self._accounts):
                self._accounts[r].app_password = pw
                self._accounts[r].status = "APP_PASSWORD_CREATED"
        self._refresh_table()
        self._accounts_getter()
        if self._accounts_tab is not None:
            self._accounts_tab._save_accounts()
            self._accounts_tab.accounts_changed.emit(len(self._accounts_tab._accounts))
        QMessageBox.information(self, "Done", f"Set password for {len(rows)} account(s).")

    def _set_manual_all(self):
        pw = self._manual_pw.text().strip()
        if not pw:
            QMessageBox.warning(self, "No Password", "Enter an app password first.")
            return
        for acc in self._accounts:
            acc.app_password = pw
            acc.status = "APP_PASSWORD_CREATED"
        self._refresh_table()
        self._accounts_getter()
        if self._accounts_tab is not None:
            self._accounts_tab._save_accounts()
            self._accounts_tab.accounts_changed.emit(len(self._accounts_tab._accounts))
        QMessageBox.information(self, "Done", f"Set password for all {len(self._accounts)} account(s).")

    def _copy_last_pw(self):
        # try selected row first
        rows = self._selected_rows()
        if rows:
            r = rows[0]
            if r < len(self._accounts) and self._accounts[r].app_password:
                pw = self._accounts[r].app_password
                QApplication.clipboard().setText(pw)
                return
        pw = self._manual_pw.text().strip()
        if not pw:
            for acc in self._accounts:
                if acc.app_password:
                    pw = acc.app_password
                    break
        if pw:
            QApplication.clipboard().setText(pw)
        else:
            QMessageBox.warning(self, "Nothing to Copy", "No password available to copy.")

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
            if self._show_passwords and acc.password:
                self._table.setItem(i, 3, QTableWidgetItem(acc.password))
            else:
                pw_masked = "********" if acc.password else ""
                self._table.setItem(i, 3, QTableWidgetItem(pw_masked))
            self._table.setItem(i, 4, QTableWidgetItem(acc.recovery_email or ""))
            self._table.setItem(i, 5, QTableWidgetItem(acc.totp_secret or ""))
            self._table.setItem(i, 6, QTableWidgetItem(acc.app_password or ""))
            self._table.setItem(i, 7, QTableWidgetItem(acc.status))
        self._resize_columns()

    def _resize_columns(self):
        header = self._table.horizontalHeader()
        header.setMinimumSectionSize(80)
        self._table.resizeColumnsToContents()
        fm = header.fontMetrics()
        for c in range(self._table.columnCount()):
            label = self.COLUMNS[c] if c < len(self.COLUMNS) else ""
            need = fm.horizontalAdvance(label) + 32
            if self._table.columnWidth(c) < need:
                self._table.setColumnWidth(c, need)

    def _start_all(self):
        accounts = self._accounts_getter()
        if not accounts:
            return
        self._running = True
        self._paused = False
        self._btn_start_all.setEnabled(False)
        self._btn_start_selected.setEnabled(False)
        self._do_automation(accounts)

    def _start_selected(self):
        selected = self._selected_rows()
        if not selected:
            QMessageBox.information(self, "Start Selected",
                                    "Check accounts in this table first.")
            return
        accounts = [self._accounts[r] for r in selected]
        self._running = True
        self._paused = False
        self._btn_start_all.setEnabled(False)
        self._btn_start_selected.setEnabled(False)
        self._do_automation(accounts)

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
        self._btn_start_all.setEnabled(True)
        self._btn_start_selected.setEnabled(True)
        self._btn_pause.setText("Pause")
        self._progress.setValue(0)
        self._eta_label.setText("ETA: --")
        self.process_done.emit()

    # ── real automation pipeline ───────────────────────────────────
    def _do_automation(self, accounts: list[Account]):
        vault = SessionVault()

        class _Worker(QThread):
            progress = pyqtSignal(int, int, str)
            row_updated = pyqtSignal(object, object, object)  # row, app_pw, status

            def __init__(self, accounts, settings, vault, running_flag, paused_flag):
                super().__init__()
                self._accs = accounts
                self._settings = settings
                self._vault = vault
                self._live = lambda: running_flag() and not self.isInterruptionRequested()
                self._pflag = paused_flag

            def run(self):
                import asyncio
                import json
                import os
                import logging
                from constants import DEFAULT_SETTINGS
                from core.automation import AppPasswordEngine
                logger = logging.getLogger("app_passwords_worker")
                fresh = dict(DEFAULT_SETTINGS)
                sp = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "settings.json")
                if os.path.exists(sp):
                    try:
                        with open(sp) as f:
                            loaded = json.load(f)
                            fresh = {**fresh, **loaded}
                            logger.info("reloaded settings from disk: key_configured=%s, provider=%s",
                                         bool(loaded.get("captcha_api_key")),
                                         loaded.get("captcha_provider", "2captcha"))
                    except Exception:
                        pass
                engine = AppPasswordEngine(fresh, self._vault, self._live, self._pflag)

                async def _drive():
                    total = len(self._accs)
                    results = await engine.run(self._accs, progress=self._emit_progress)
                    for i, (acc, res) in enumerate(zip(self._accs, results)):
                        self.row_updated.emit(i, acc.app_password, acc.status)
                    self.progress.emit(total, total, "Complete")

                asyncio.run(_drive())

            async def _emit_progress(self, done, total, status, res):
                self.progress.emit(done, total, f"{status} ({done}/{total})")
                i = done - 1
                if 0 <= i < len(self._accs):
                    acc = self._accs[i]
                    self.row_updated.emit(i, acc.app_password, acc.status)

        self._worker = _Worker(accounts, self._settings, vault,
                               lambda: self._running, lambda: self._paused)
        self._worker.progress.connect(self._on_progress)
        self._worker.row_updated.connect(self._on_row_updated)
        self._worker.finished.connect(self._on_done)
        self._worker.start()

    @pyqtSlot(object, object, object)
    def _on_row_updated(self, row: int, app_pw: str, status: str):
        if 0 <= row < self._table.rowCount():
            self._table.setItem(row, 6, QTableWidgetItem(app_pw or ""))
            self._table.setItem(row, 7, QTableWidgetItem(status))

    @pyqtSlot(int, int, str)
    def _on_progress(self, done: int, total: int, msg: str):
        pct = int(done / total * 100) if total else 0
        self._progress.setValue(pct)
        self._eta_label.setText(f"ETA: ~{max(total - done, 0)}s" if total else "ETA: --")
        self.progress_updated.emit(done, total, msg)

    def _on_done(self):
        self._btn_start_all.setEnabled(True)
        self._btn_start_selected.setEnabled(True)
        self._btn_pause.setText("Pause")
        self._running = False
        self._paused = False
        # persist updated statuses (COMPLETE / WRONG_PASSWORD / etc.) for auto-skip
        if self._accounts_tab is not None:
            try:
                self._accounts_tab._dedupe()
                self._accounts_tab._refresh_table()
            except Exception:
                pass
        self._refresh_table()
        self.process_done.emit()

    def _selected_rows(self) -> list[int]:
        rows = {item.row() for item in self._table.selectedItems()}
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                rows.add(r)
        return sorted(rows)

    def _set_all_checks(self, state: Qt.CheckState):
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is not None:
                item.setCheckState(state)

    def _select_all(self):
        all_checked = all(
            (self._table.item(r, 0) and
             self._table.item(r, 0).checkState() == Qt.CheckState.Checked)
            for r in range(self._table.rowCount())
        ) if self._table.rowCount() else False
        self._set_all_checks(
            Qt.CheckState.Unchecked if all_checked else Qt.CheckState.Checked)

    def _uncheck_all(self):
        self._set_all_checks(Qt.CheckState.Unchecked)

    def _invert_selection(self):
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is None:
                continue
            new = (Qt.CheckState.Unchecked
                   if item.checkState() == Qt.CheckState.Checked
                   else Qt.CheckState.Checked)
            item.setCheckState(new)

    def _select_by_status_menu(self):
        statuses = sorted({a.status for a in self._accounts})
        menu = QMenu(self)
        for s in statuses:
            act = menu.addAction(s)
            act.setData(s)
        act = menu.addAction("— All —")
        act.setData(None)
        chosen = menu.exec(self._btn_sel_by.mapToGlobal(
            self._btn_sel_by.rect().bottomLeft()))
        if chosen is None:
            return
        target = chosen.data()
        self._set_all_checks(Qt.CheckState.Unchecked)
        for r, acc in enumerate(self._accounts):
            if target is None or acc.status == target:
                item = self._table.item(r, 0)
                if item is not None:
                    item.setCheckState(Qt.CheckState.Checked)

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

    def _clear_local_passwords(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "No Selection", "Check accounts in the table first.")
            return
        reply = QMessageBox.question(
            self, "Clear App Passwords",
            f"Clear saved app passwords for {len(rows)} account(s)?\nTheir status will reset to IMPORTED.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        for r in rows:
            if r < len(self._accounts):
                self._accounts[r].app_password = ""
                self._accounts[r].status = "IMPORTED"
        self._refresh_table()
        if self._accounts_tab is not None:
            self._accounts_tab._save_accounts()
            self._accounts_tab.accounts_changed.emit(len(self._accounts_tab._accounts))

    def _do_export(self, fmt: str):
        path = QFileDialog.getExistingDirectory(self, "Select Export Directory", "exports")
        rows = self._selected_rows()
        accounts = [self._accounts[r] for r in rows if r < len(self._accounts)] if rows else self._accounts_getter()
        if not path or not accounts:
            return
        result = self._export_mgr.export_batch(accounts, path)
        which = f"{len(accounts)} selected" if rows else f"all {len(accounts)}"
        msg = f"Exported {which}: {result['csv']} CSV, {result['txt']} TXT, {result['db']} DB."
        QMessageBox.information(self, "Export Complete", msg)

    # ── delete existing app passwords from Gmail ──────────────────
    def _delete_from_gmail(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "No Selection",
                                    "Select accounts in the table first (checkbox or highlighted rows).")
            return
        accounts = [self._accounts[r] for r in rows if r < len(self._accounts)]
        reply = QMessageBox.question(
            self, "Delete from Gmail",
            f"This will DELETE {len(accounts)} account(s)' app passwords from Google.\n\n"
            "Proceed?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._do_gmail_delete(accounts)

    def _do_gmail_delete(self, accounts):
        if self._running:
            QMessageBox.information(self, "Busy", "Stop the current operation first.")
            return
        self._running = True
        self._btn_start_all.setEnabled(False)
        self._btn_start_selected.setEnabled(False)
        self._btn_delete_gmail.setEnabled(False)
        self._delete_progress.setVisible(True)
        self._delete_progress.setMaximum(len(accounts))
        self._delete_status.setVisible(True)
        self._delete_status.setText("Starting...")

        class _DeleteWorker(QThread):
            progress = pyqtSignal(int, int, str)
            finished = pyqtSignal()

            def __init__(self, accounts, settings, running_flag):
                super().__init__()
                self._accs = accounts
                self._settings = settings
                self._live = running_flag

            def run(self):
                import asyncio, json, os, logging
                from constants import DEFAULT_SETTINGS
                from core.app_password_deleter import AppPasswordDeleter
                from core.browser_manager import BrowserManager
                from core.gmail_login import GmailLogin
                from core.two_factor_handler import TwoFactorHandler
                from core.app_password_creator import AppPasswordCreator
                logger = logging.getLogger("gmail_delete_worker")
                fresh = dict(DEFAULT_SETTINGS)
                sp = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "settings.json")
                if os.path.exists(sp):
                    try:
                        with open(sp) as f:
                            loaded = json.load(f)
                            fresh = {**fresh, **loaded}
                    except Exception:
                        pass
                browser = BrowserManager(fresh)
                login = GmailLogin(fresh, running_flag=self._live)
                twofa = TwoFactorHandler(fresh)
                deleter = AppPasswordDeleter(fresh)

                async def _drive():
                    total = len(self._accs)
                    deleted_total = 0
                    for i, acc in enumerate(self._accs):
                        if not self._live():
                            self.progress.emit(i, total, f"Stopped ({deleted_total} deleted)")
                            return
                        context = None
                        try:
                            context, page = await browser.launch_for_account(acc)
                            # ponytail: if cold session, login + 2FA first
                            cur = page.url.lower()
                            if any(u in cur for u in ("accounts.google.com/signin", "accounts.google.com/v3/signin")):
                                res = await login.login(page, acc.email, acc.password, acc)
                                ls = res.get("status")
                                if ls == "2FA_REQUIRED":
                                    await twofa.handle(page, acc)
                            # navigate to app passwords, handle reauth
                            from core.app_password_creator import AppPasswordCreator as _APC
                            from constants import GOOGLE_URLS
                            apc = _APC(fresh)
                            apc._account_password = acc.password or ""
                            await page.goto(GOOGLE_URLS["APP_PASSWORDS"], wait_until="domcontentloaded")
                            await asyncio.sleep(2)
                            if "/challenge/" in page.url.lower():
                                reauth_res = await apc._handle_reauth(page)
                                if reauth_res:
                                    self.progress.emit(i + 1, total, f"reauth failed for {acc.email}")
                                    continue
                            # now delete
                            result = await deleter.delete_all(page, acc.password or "")
                            deleted_total += result.get("deleted_count", 0)
                            self.progress.emit(i + 1, total,
                                               f"Deleted {result.get('deleted_count', 0)} ({deleted_total} total)")
                        except Exception as e:
                            logger.error("account %s: %s", acc.email, e, exc_info=True)
                            self.progress.emit(i + 1, total, f"error: {acc.email}")
                        finally:
                            if context:
                                try:
                                    await context.close()
                                except Exception:
                                    pass
                    self.progress.emit(total, total, f"Done ({deleted_total} total)")
                    self.finished.emit()

                asyncio.run(_drive())

        self._delete_worker = _DeleteWorker(accounts, self._settings, lambda: self._running)
        self._delete_worker.progress.connect(self._on_delete_progress)
        self._delete_worker.finished.connect(self._on_delete_done)
        self._delete_worker.start()

    @pyqtSlot(int, int, str)
    def _on_delete_progress(self, done, total, msg):
        self._delete_progress.setValue(min(done, total))
        self._delete_status.setText(msg)

    @pyqtSlot()
    def _on_delete_done(self):
        self._running = False
        self._btn_start_all.setEnabled(True)
        self._btn_start_selected.setEnabled(True)
        self._btn_delete_gmail.setEnabled(True)
        self._delete_progress.setVisible(False)
        self._delete_status.setVisible(False)
        QMessageBox.information(self, "Delete Complete", f"Finished deleting app passwords from Gmail.")