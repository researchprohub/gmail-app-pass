from __future__ import annotations

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox, QLineEdit,
    QFileDialog, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal

from models import Account
from constants import DEFAULT_SETTINGS
from core.session_vault import SessionVault
from core.app_controller import AppController
from core.metrics_store import MetricsStore
from core.export_manager import ExportManager
from gui.page_shell import page_shell, card, spacer, pill
from gui.widgets.sparkline import Sparkline
from gui.dialogs.account_drill_down import AccountDrillDown


class DashboardTab(QWidget):
    accounts_changed = pyqtSignal(int)
    progress_updated = pyqtSignal(int, int, str)

    COLUMNS = ["Email", "Status", "App PW", "Recovery", "TOTP Secret", "2FA", "Last Action", "Select"]

    def __init__(self, ctrl: AppController | None = None, profile_tab=None):
        super().__init__()
        self._ctrl = ctrl
        self._accounts_getter = (lambda: ctrl.accounts) if ctrl else (lambda: [])
        self._settings = ctrl.settings if ctrl else dict(DEFAULT_SETTINGS)
        self._vault = SessionVault()
        self._metrics = MetricsStore()
        self._export_mgr = ExportManager()
        self._profile_tab = profile_tab
        self._accounts: list[Account] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self):
        root, content, header = page_shell(
            "\uD83D\uDCC8", "Dashboard",
            "Fleet health, bulk actions, and per-account drill-down")

        # ── Metric cards row ──
        metrics_card = card()
        mc_layout = QHBoxLayout(metrics_card)
        mc_layout.setContentsMargins(8, 8, 8, 8)
        mc_layout.setSpacing(8)
        self._m_total = self._metric_card("TOTAL", "0")
        self._m_done = self._metric_card("DONE", "0", "#22C55E")
        self._m_pending = self._metric_card("PENDING", "0", "#F97316")
        self._m_failed = self._metric_card("FAILED", "0", "#EF4444")
        self._m_warm = self._metric_card("WARM", "0", "#38BDF8")
        for w in (self._m_total, self._m_done, self._m_pending, self._m_failed, self._m_warm):
            mc_layout.addWidget(w)
        content.addWidget(metrics_card)

        # ── Sparkline card ──
        spark_card = card()
        sc_layout = QHBoxLayout(spark_card)
        sc_layout.setContentsMargins(10, 6, 10, 6)
        sc_layout.setSpacing(12)
        left = QVBoxLayout()
        left.addWidget(QLabel("Completion rate trend"))
        left.addWidget(QLabel("Last %d batches" % max(self._metrics.count(), 1)))
        self._spark = Sparkline(self._metrics.completion_rates(), color="#F97316")
        self._spark.setMinimumHeight(36)
        right = QVBoxLayout()
        right.addWidget(self._spark)
        sc_layout.addLayout(left)
        sc_layout.addLayout(right, stretch=1)
        content.addWidget(spark_card)

        # ── Filters + import ──
        filter_card = card()
        fc_layout = QHBoxLayout(filter_card)
        fc_layout.setContentsMargins(10, 8, 10, 8)
        fc_layout.setSpacing(8)

        filter_lbl = QLabel("Filter:")
        filter_lbl.setStyleSheet("font-weight: 600; color: #9CA3AF;")
        fc_layout.addWidget(filter_lbl)
        self._filter = QComboBox()
        self._filter.addItems(["All", "Completed", "Pending", "Failed", "No app-pw"])
        self._filter.currentTextChanged.connect(self._apply_filter)
        fc_layout.addWidget(self._filter)
        search_lbl = QLabel("Search:")
        search_lbl.setStyleSheet("font-weight: 600; color: #9CA3AF;")
        fc_layout.addWidget(search_lbl)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Filter by email...")
        self._search.textChanged.connect(self._apply_filter)
        fc_layout.addWidget(self._search, stretch=1)
        fc_layout.addStretch()
        btn_import = QPushButton("Import CSV")
        btn_import.setProperty("add", "true")
        btn_import.setProperty("compact", "true")
        btn_import.clicked.connect(self._import_csv)
        fc_layout.addWidget(btn_import)
        content.addWidget(filter_card)

        # ── Table ──
        table_card = card()
        tc_layout = QVBoxLayout(table_card)
        tc_layout.setContentsMargins(0, 0, 0, 0)
        self._table = QTableWidget(0, len(self.COLUMNS))
        self._table.setHorizontalHeaderLabels(self.COLUMNS)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.verticalHeader().setDefaultSectionSize(32)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.cellDoubleClicked.connect(self._on_row_double_click)
        tc_layout.addWidget(self._table)
        content.addWidget(table_card, stretch=1)

        # ── Bulk actions ──
        bulk_card = card()
        bc_layout = QHBoxLayout(bulk_card)
        bc_layout.setContentsMargins(8, 6, 8, 6)
        bc_layout.setSpacing(8)
        self._btn_select_all = QPushButton("Select Filtered")
        self._btn_select_all.setProperty("compact", "true")
        self._btn_profile = QPushButton("Run Profile Edit")
        self._btn_profile.setProperty("primary", "true")
        self._btn_profile.setProperty("compact", "true")
        self._btn_export = QPushButton("Export Selected")
        self._btn_export.setProperty("compact", "true")
        self._btn_retry = QPushButton("Retry Failed")
        self._btn_retry.setProperty("compact", "true")
        self._btn_retry.setProperty("edit", "true")
        for b in (self._btn_select_all, self._btn_profile, self._btn_export, self._btn_retry):
            bc_layout.addWidget(b)
        bc_layout.addStretch()
        self._btn_select_all.clicked.connect(self._select_filtered)
        self._btn_profile.clicked.connect(self._run_profile)
        self._btn_export.clicked.connect(self._export_selected)
        self._btn_retry.clicked.connect(self._retry_failed)
        content.addWidget(bulk_card)

        top = QVBoxLayout(self)
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(root)

    def _metric_card(self, label: str, value: str, color: str = "#F97316") -> QGroupBox:
        g = QGroupBox()
        g.setProperty("card", "true")
        v = QVBoxLayout(g)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(4)
        val = QLabel(value)
        val.setProperty("metric", "true")
        val.setStyleSheet(f"color: {color}; font-size: 22px; font-weight: 800;")
        lab = QLabel(label)
        lab.setProperty("hint", "true")
        lab.setStyleSheet("font-size: 10px; font-weight: 600; letter-spacing: 0.04em; color: #9CA3AF;")
        v.addWidget(val, alignment=Qt.AlignmentFlag.AlignLeft)
        v.addWidget(lab, alignment=Qt.AlignmentFlag.AlignLeft)
        g._value_label = val
        return g

    # ── data refresh ──
    def refresh(self):
        self._accounts = self._accounts_getter() if self._accounts_getter else []
        self._refresh_metrics()
        self._refresh_table()
        self._spark.set_series(self._metrics.completion_rates())

    def _refresh_metrics(self):
        total = len(self._accounts)
        done = sum(1 for a in self._accounts if a.status == "COMPLETE")
        pending = sum(1 for a in self._accounts if a.status in ("IMPORTED", "QUEUED", "PENDING"))
        failed = sum(1 for a in self._accounts if "FAIL" in a.status or "ERROR" in a.status)
        try:
            warm = sum(1 for a in self._accounts if self._vault.is_warm(a))
        except Exception:
            warm = 0
        self._m_total._value_label.setText(str(total))
        self._m_done._value_label.setText(str(done))
        self._m_pending._value_label.setText(str(pending))
        self._m_failed._value_label.setText(str(failed))
        self._m_warm._value_label.setText(str(warm))

    def _visible_accounts(self) -> list[Account]:
        filt = self._filter.currentText()
        q = self._search.text().strip().lower()
        out = []
        for a in self._accounts:
            if filt == "Completed" and a.status != "COMPLETE":
                continue
            if filt == "Pending" and a.status not in ("IMPORTED", "QUEUED", "PENDING"):
                continue
            if filt == "Failed" and "FAIL" not in a.status and "ERROR" not in a.status:
                continue
            if filt == "No app-pw" and a.app_password:
                continue
            if q and q not in a.email.lower():
                continue
            out.append(a)
        return out

    def _refresh_table(self):
        rows = self._visible_accounts()
        self._table.setRowCount(len(rows))
        for i, a in enumerate(rows):
            self._table.setItem(i, 0, QTableWidgetItem(a.email))
            st = QTableWidgetItem(a.status)
            st.setForeground(self._status_color(a.status))
            self._table.setItem(i, 1, st)
            self._table.setItem(i, 2, QTableWidgetItem("\u2022\u2022\u2022\u2022\u2022\u2022" if a.app_password else "\u2014"))
            self._table.setItem(i, 3, QTableWidgetItem(a.recovery_email or "\u2014"))
            self._table.setItem(i, 4, QTableWidgetItem(a.totp_secret or "\u2014"))
            self._table.setItem(i, 5, QTableWidgetItem("yes" if a.totp_secret else "\u2014"))
            self._table.setItem(i, 6, QTableWidgetItem(a.error_message or a.status))
            chk = QTableWidgetItem()
            chk.setCheckState(Qt.CheckState.Unchecked)
            chk.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            self._table.setItem(i, 7, chk)
        self._table.resizeColumnsToContents()
        header = self._table.horizontalHeader()
        header.setMinimumSectionSize(80)
        self.accounts_changed.emit(len(self._accounts))

    def _status_color(self, status: str):
        from PyQt6.QtGui import QColor
        if status == "COMPLETE":
            return QColor("#22C55E")
        if "FAIL" in status or "ERROR" in status:
            return QColor("#EF4444")
        return QColor("#9CA3AF")

    def _apply_filter(self, *_):
        self._refresh_table()

    def _selected_accounts(self) -> list[Account]:
        rows = self._visible_accounts()
        out = []
        for i, a in enumerate(rows):
            item = self._table.item(i, 7)
            if item and item.checkState() == Qt.CheckState.Checked:
                out.append(a)
        return out

    def _select_filtered(self):
        for i in range(self._table.rowCount()):
            item = self._table.item(i, 7)
            if item:
                item.setCheckState(Qt.CheckState.Checked)

    def _import_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import CSV", "", "CSV Files (*.csv);;All Files (*)")
        if not path or not self._accounts_getter:
            return
        from gui.tab_accounts import AccountsTab
        # reuse the accounts tab import by calling its method via getter owner
        # ponytail: main.py passes the real accounts tab as getter target
        at = getattr(self._accounts_getter, "__self__", None)
        if isinstance(at, AccountsTab):
            at.import_csv(path)
            self.refresh()
            QMessageBox.information(self, "Imported", "Accounts imported from CSV.")
        else:
            QMessageBox.warning(self, "Import", "Account import is handled in the Accounts tab.")

    def _run_profile(self):
        from gui.tab_profile_editor import ProfileEditorTab
        sel = self._selected_accounts()
        if not sel:
            QMessageBox.information(self, "No Selection", "Select accounts via the checkboxes first.")
            return
        # delegate to the Profile Editor tab's runner
        if isinstance(self._profile_tab, ProfileEditorTab):
            self._profile_tab._run(sel)
        else:
            QMessageBox.information(self, "Profile Edit",
                                    "Open the Profile Editor tab to configure edits, then use Apply to Selected.")

    def _export_selected(self):
        sel = self._selected_accounts()
        if not sel:
            QMessageBox.information(self, "No Selection", "Select accounts via the checkboxes first.")
            return
        path = QFileDialog.getExistingDirectory(self, "Select Export Directory", "exports")
        if not path:
            return
        for a in sel:
            self._export_mgr.export_account(a, path)
        QMessageBox.information(self, "Exported", f"Exported {len(sel)} account(s) to {path}.")

    def _retry_failed(self):
        failed = [a for a in self._accounts if "FAIL" in a.status or "ERROR" in a.status]
        if not failed:
            QMessageBox.information(self, "Retry", "No failed accounts to retry.")
            return
        for a in failed:
            a.status = "IMPORTED"
            a.error_message = None
        self.refresh()
        QMessageBox.information(self, "Reset", f"Reset {len(failed)} failed account(s) to IMPORTED.")

    def _on_row_double_click(self, row: int, col: int):
        rows = self._visible_accounts()
        if 0 <= row < len(rows):
            dlg = AccountDrillDown(rows[row], self._vault, self)
            dlg.exec()

    def record_batch(self, total: int, completed: int, failed: int, label: str = ""):
        self._metrics.record_batch(total, completed, failed, label)
        self._spark.set_series(self._metrics.completion_rates())
        self.refresh()
