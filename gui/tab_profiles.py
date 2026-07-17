from __future__ import annotations

import os
import shutil
from pathlib import Path
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QMessageBox,
    QToolBar, QMenu,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDesktopServices

from models import Account
from core.app_controller import AppController
from gui.page_shell import page_shell, spacer
from core.browser_manager import USER_DATA_ROOT


class ProfilesTab(QWidget):
    accounts_changed = pyqtSignal(int)

    COLUMNS = ["\u2713", "#", "Email", "Profile Dir", "Size", "Modified", "Browser"]

    def __init__(self, ctrl: AppController | None = None):
        super().__init__()
        self._ctrl = ctrl
        self._accounts_getter = (lambda: ctrl.accounts) if ctrl else (lambda: [])
        self._accounts: list[Account] = []
        self._profiles: list[dict] = []

        root, content, header = page_shell(
            "\uD83C\uDF10", "Browser Profiles",
            "Manage CloakBrowser and Chromium profile data per account")

        # action toolbar
        action_card = QGroupBox()
        action_card.setProperty("card", "true")
        al = QVBoxLayout(action_card)
        al.setContentsMargins(16, 10, 16, 10)
        al.setSpacing(6)

        action_bar = QToolBar()
        action_bar.setMovable(False)
        self._btn_refresh = QPushButton("Refresh")
        self._btn_refresh.setProperty("select", "true")
        self._btn_refresh.setProperty("compact", "true")
        self._btn_sel_all = QPushButton("Select All")
        self._btn_sel_all.setProperty("select", "true")
        self._btn_sel_all.setProperty("compact", "true")
        self._btn_uncheck = QPushButton("Uncheck All")
        self._btn_uncheck.setProperty("select", "true")
        self._btn_uncheck.setProperty("compact", "true")
        self._btn_invert = QPushButton("Invert")
        self._btn_invert.setProperty("compact", "true")
        self._btn_delete = QPushButton("Delete Selected")
        self._btn_delete.setProperty("danger", "true")
        self._btn_delete.setProperty("compact", "true")
        self._btn_delete_all = QPushButton("Delete All")
        self._btn_delete_all.setProperty("danger", "true")
        self._btn_delete_all.setProperty("compact", "true")
        self._btn_open = QPushButton("Open Folder")
        self._btn_open.setProperty("compact", "true")
        self._btn_open.setProperty("edit", "true")
        for b in [self._btn_refresh, self._btn_sel_all, self._btn_uncheck,
                   self._btn_invert, spacer(), self._btn_open,
                   self._btn_delete, self._btn_delete_all]:
            action_bar.addWidget(b)
        al.addWidget(action_bar)
        content.addWidget(action_card)

        # summary
        self._summary = QLabel()
        self._summary.setProperty("hint", "true")
        content.addWidget(self._summary)

        # table
        table_card = QGroupBox()
        table_card.setProperty("card", "true")
        tl = QVBoxLayout(table_card)
        tl.setContentsMargins(0, 0, 0, 0)
        self._table = QTableWidget(0, len(self.COLUMNS))
        self._table.setHorizontalHeaderLabels(self.COLUMNS)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(32)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.cellDoubleClicked.connect(self._open_folder)
        tl.addWidget(self._table)
        content.addWidget(table_card, stretch=1)

        top = QVBoxLayout(self)
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(root)

        # connections
        self._btn_refresh.clicked.connect(self.refresh)
        self._btn_sel_all.clicked.connect(self._select_all)
        self._btn_uncheck.clicked.connect(self._uncheck_all)
        self._btn_invert.clicked.connect(self._invert_selection)
        self._btn_delete.clicked.connect(self._delete_selected)
        self._btn_delete_all.clicked.connect(self._delete_all)
        self._btn_open.clicked.connect(self._open_selected_folder)

    def _scan_profiles(self):
        self._accounts = self._accounts_getter()
        email_map = {a.email_hash: a.email for a in self._accounts}
        profiles = []
        if not USER_DATA_ROOT.is_dir():
            self._profiles = []
            return
        for entry in sorted(USER_DATA_ROOT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_dir():
                continue
            h = entry.name
            email = email_map.get(h, "—")
            size = self._dir_size(entry)
            mtime = datetime.fromtimestamp(entry.stat().st_mtime)
            modified = mtime.strftime("%Y-%m-%d %H:%M")
            # detect browser type from profile content
            browser = "Chromium"
            if (entry / "cloak.json").exists():
                browser = "Cloak"
            elif (entry / "Runtime").is_dir():
                browser = "Cloak"
            profiles.append({
                "hash": h, "email": email, "path": str(entry),
                "size": size, "modified": modified, "browser": browser,
            })
        self._profiles = profiles

    def _dir_size(self, path: Path) -> str:
        total = 0
        try:
            for f in path.rglob("*"):
                if f.is_file():
                    total += f.stat().st_size
        except Exception:
            pass
        if total < 1024:
            return f"{total} B"
        if total < 1024 ** 2:
            return f"{total / 1024:.0f} KB"
        return f"{total / 1024 ** 2:.1f} MB"

    def refresh(self):
        self._scan_profiles()
        self._refresh_table()

    def _refresh_table(self):
        self._table.setRowCount(len(self._profiles))
        for i, p in enumerate(self._profiles):
            chk = QTableWidgetItem()
            chk.setCheckState(Qt.CheckState.Unchecked)
            chk.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            chk.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(i, 0, chk)
            self._table.setItem(i, 1, QTableWidgetItem(str(i + 1)))
            self._table.setItem(i, 2, QTableWidgetItem(p["email"]))
            path_item = QTableWidgetItem(p["hash"])
            path_item.setToolTip(p["path"])
            self._table.setItem(i, 3, path_item)
            self._table.setItem(i, 4, QTableWidgetItem(p["size"]))
            self._table.setItem(i, 5, QTableWidgetItem(p["modified"]))
            self._table.setItem(i, 6, QTableWidgetItem(p["browser"]))
        self._resize_columns()
        total = len(self._profiles)
        total_size = sum(self._dir_size_val(p["path"]) for p in self._profiles)
        size_str = f"{total_size / 1024 ** 2:.0f} MB" if total_size > 1024 ** 2 else f"{total_size / 1024:.0f} KB"
        self._summary.setText(f"{total} profile(s)  |  {size_str} total")
        self.accounts_changed.emit(total)

    def _dir_size_val(self, path: str) -> int:
        total = 0
        try:
            for f in Path(path).rglob("*"):
                if f.is_file():
                    total += f.stat().st_size
        except Exception:
            pass
        return total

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

    def _delete_profiles(self, rows: list[int]):
        removed = 0
        for r in sorted(rows, reverse=True):
            if r >= len(self._profiles):
                continue
            p = self._profiles[r]
            try:
                shutil.rmtree(p["path"], ignore_errors=True)
                del self._profiles[r]
                removed += 1
            except Exception as e:
                QMessageBox.warning(self, "Delete Error", f"Failed to delete {p['hash']}: {e}")
        if removed:
            self._refresh_table()

    def _delete_selected(self):
        rows = self._selected_rows()
        if not rows:
            return
        reply = QMessageBox.question(
            self, "Confirm",
            f"Delete {len(rows)} profile(s)?\nThis removes browser data permanently.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._delete_profiles(rows)

    def _delete_all(self):
        if not self._profiles:
            return
        reply = QMessageBox.question(
            self, "Delete All",
            f"Delete ALL {len(self._profiles)} profiles?\nThis removes all browser data.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._delete_profiles(list(range(len(self._profiles))))

    def _open_folder(self, row=None, col=None):
        if row is None:
            rows = self._selected_rows()
            if not rows or rows[0] >= len(self._profiles):
                return
            row = rows[0]
        if row >= len(self._profiles):
            return
        QDesktopServices.openUrl(Path(self._profiles[row]["path"]).as_uri())

    def _open_selected_folder(self):
        self._open_folder()
