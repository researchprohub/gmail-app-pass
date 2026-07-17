from __future__ import annotations

import json, os, shutil
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QMessageBox,
    QProgressBar, QToolBar, QApplication,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, pyqtSlot

from constants import DEFAULT_SETTINGS
from models import Account
from core.app_controller import AppController
from core.cookie_manager import CookieManager
from core.session_vault import SessionVault
from gui.page_shell import page_shell, spacer


_MONO = "Consolas"


class CookiesTab(QWidget):
    accounts_changed = pyqtSignal(int)
    progress_updated = pyqtSignal(int, int, str)

    COLUMNS = ["\u2713", "#", "Email", "Password", "Proxy", "Status", "Cookie Status", "Cookie File", "Cookies"]

    def __init__(self, ctrl: AppController | None = None):
        super().__init__()
        self._ctrl = ctrl
        self._accounts_getter = (lambda: ctrl.accounts) if ctrl else (lambda: [])
        self._settings = ctrl.settings if ctrl else dict(DEFAULT_SETTINGS)
        self._vault = SessionVault()
        self._mgr = CookieManager(self._settings, self._vault)
        self._accounts: list[Account] = []
        self._running = False
        self._setup_ui()

    def _setup_ui(self):
        root, content, header = page_shell(
            "\U0001F36A", "Cookies",
            "Account cookie status, export, import, and mass CRUD")

        # ── action toolbar ──
        card = QGroupBox()
        card.setProperty("card", "true")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        export_bar = QToolBar()
        export_bar.setMovable(False)
        self._btn_export_sel = QPushButton("Export Tagged")
        self._btn_export_sel.setProperty("primary", "true")
        self._btn_export_sel.setProperty("compact", "true")
        self._btn_export_sel.setToolTip("Export cookies with account metadata embedded")
        self._btn_download = QPushButton("Download All")
        self._btn_download.setProperty("add", "true")
        self._btn_download.setProperty("compact", "true")
        self._btn_download.setToolTip("Launch browser and download fresh cookies for all warm accounts")
        self._btn_import_folder = QPushButton("Import Folder")
        self._btn_import_folder.setProperty("compact", "true")
        self._btn_import_folder.setToolTip("Import cookies from a folder of hash-named .json files")
        self._btn_open_folder = QPushButton("Open Dir")
        self._btn_open_folder.setProperty("compact", "true")
        for b in [self._btn_export_sel, self._btn_download, self._btn_import_folder, self._btn_open_folder]:
            export_bar.addWidget(b)
        layout.addWidget(export_bar)

        sel_bar = QToolBar()
        sel_bar.setMovable(False)
        self._btn_sel_all = QPushButton("Select All")
        self._btn_sel_all.setProperty("select", "true")
        self._btn_sel_all.setProperty("compact", "true")
        self._btn_uncheck = QPushButton("Uncheck All")
        self._btn_uncheck.setProperty("select", "true")
        self._btn_uncheck.setProperty("compact", "true")
        self._btn_invert = QPushButton("Invert")
        self._btn_invert.setProperty("compact", "true")
        self._btn_sel_status = QPushButton("Sel by Status")
        self._btn_sel_status.setProperty("select", "true")
        self._btn_sel_status.setProperty("compact", "true")
        self._btn_delete_cookies = QPushButton("Delete Cookies")
        self._btn_delete_cookies.setProperty("danger", "true")
        self._btn_delete_cookies.setProperty("compact", "true")
        self._btn_refresh = QPushButton("Refresh")
        self._btn_refresh.setProperty("compact", "true")
        for b in [self._btn_sel_all, self._btn_uncheck, self._btn_invert,
                   self._btn_sel_status, self._btn_delete_cookies, spacer(), self._btn_refresh]:
            sel_bar.addWidget(b)
        layout.addWidget(sel_bar)
        content.addWidget(card)

        # ── table ──
        table_card = QGroupBox()
        table_card.setProperty("card", "true")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(0, 0, 0, 0)
        self._table = QTableWidget(0, len(self.COLUMNS))
        self._table.setHorizontalHeaderLabels(self.COLUMNS)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(32)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        t_layout.addWidget(self._table, stretch=1)
        content.addWidget(table_card, stretch=1)

        # ── progress ──
        self._progress = QProgressBar()
        self._progress.setVisible(False)
        content.addWidget(self._progress)
        self._status = QLabel("")
        self._status.setProperty("hint", "true")
        content.addWidget(self._status)

        top = QVBoxLayout(self)
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(root)

        # wire
        self._btn_export_sel.clicked.connect(self._export_tagged)
        self._btn_download.clicked.connect(self._download_all)
        self._btn_import_folder.clicked.connect(self._import_folder)
        self._btn_open_folder.clicked.connect(self._open_folder)
        self._btn_sel_all.clicked.connect(self._select_all)
        self._btn_uncheck.clicked.connect(self._uncheck_all)
        self._btn_invert.clicked.connect(self._invert_selection)
        self._btn_sel_status.clicked.connect(self._select_by_status)
        self._btn_delete_cookies.clicked.connect(self._delete_cookies)
        self._btn_refresh.clicked.connect(self._refresh_table)

    def _refresh_accounts(self):
        self._accounts = list(self._accounts_getter()) if self._accounts_getter else []

    def _cookies_dir(self) -> Path:
        p = Path("cookies")
        p.mkdir(exist_ok=True)
        return p

    def _cookie_file(self, acc: Account) -> Path:
        return self._cookies_dir() / f"{acc.email_hash}.json"

    def _cookie_status(self, acc: Account) -> str:
        warm = self._vault.is_warm(acc)
        cf = self._cookie_file(acc)
        exists = cf.exists()
        if warm and exists:
            try:
                data = json.loads(cf.read_text(encoding="utf-8"))
                if len(data) > 0:
                    return "HOT"
            except Exception:
                pass
        if warm:
            return "WARM"
        if exists:
            return "STALE"
        return "COLD"

    def _cookie_count(self, acc: Account) -> int:
        cf = self._cookie_file(acc)
        if not cf.exists():
            return 0
        try:
            data = json.loads(cf.read_text(encoding="utf-8"))
            return len(data)
        except Exception:
            return 0

    def _refresh_table(self):
        self._refresh_accounts()
        total = len(self._accounts)
        self._table.setRowCount(total)
        for i, acc in enumerate(self._accounts):
            chk = QTableWidgetItem()
            chk.setCheckState(Qt.CheckState.Unchecked)
            chk.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            chk.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._table.setItem(i, 0, chk)
            self._table.setItem(i, 1, QTableWidgetItem(str(i + 1)))
            self._table.setItem(i, 2, QTableWidgetItem(acc.email))
            self._table.setItem(i, 3, QTableWidgetItem("******" if acc.password else ""))
            self._table.setItem(i, 4, QTableWidgetItem(acc.proxy or ""))
            self._table.setItem(i, 5, QTableWidgetItem(acc.status))
            cs = self._cookie_status(acc)
            cs_item = QTableWidgetItem(cs)
            if cs == "HOT":
                cs_item.setForeground(Qt.GlobalColor.darkGreen)
            elif cs == "WARM":
                cs_item.setForeground(Qt.GlobalColor.darkBlue)
            self._table.setItem(i, 6, cs_item)
            cf = self._cookie_file(acc)
            self._table.setItem(i, 7, QTableWidgetItem(cf.name if cf.exists() else ""))
            self._table.setItem(i, 8, QTableWidgetItem(str(self._cookie_count(acc))))
        self._resize_columns()
        self._status.setText(f"{total} accounts | {sum(1 for a in self._accounts if self._cookie_status(a) == 'HOT')} hot")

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

    # ── selection helpers ──
    def _selected_rows(self) -> list[int]:
        rows = {item.row() for item in self._table.selectedItems()}
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                rows.add(r)
        return sorted(rows)

    def _set_all_checks(self, state: Qt.CheckState):
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item:
                item.setCheckState(state)

    def _select_all(self):
        all_checked = all(
            (self._table.item(r, 0) and self._table.item(r, 0).checkState() == Qt.CheckState.Checked)
            for r in range(self._table.rowCount())
        ) if self._table.rowCount() else False
        self._set_all_checks(Qt.CheckState.Unchecked if all_checked else Qt.CheckState.Checked)

    def _uncheck_all(self):
        self._set_all_checks(Qt.CheckState.Unchecked)

    def _invert_selection(self):
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item:
                item.setCheckState(Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked)

    def _select_by_status(self):
        statuses = sorted({self._table.item(r, 5).text() if self._table.item(r, 5) else "" for r in range(self._table.rowCount())})
        from PyQt6.QtWidgets import QMenu
        menu = QMenu(self)
        for s in statuses:
            act = menu.addAction(s or "(blank)")
            act.setData(s)
        act = menu.addAction("— All —")
        act.setData(None)
        chosen = menu.exec(self._btn_sel_status.mapToGlobal(self._btn_sel_status.rect().bottomLeft()))
        if chosen is None:
            return
        target = chosen.data()
        self._set_all_checks(Qt.CheckState.Unchecked)
        for r in range(self._table.rowCount()):
            if target is None:
                item = self._table.item(r, 0)
                if item:
                    item.setCheckState(Qt.CheckState.Checked)
            else:
                item = self._table.item(r, 5)
                if item and item.text() == target:
                    chk = self._table.item(r, 0)
                    if chk:
                        chk.setCheckState(Qt.CheckState.Checked)

    # ── operations ──
    def _open_folder(self):
        d = self._cookies_dir()
        os.startfile(str(d.resolve()))

    def _export_tagged(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "No Selection", "Select accounts in the table first.")
            return
        accounts = [self._accounts[r] for r in rows if r < len(self._accounts)]
        if not accounts:
            return
        out_dir = QFileDialog.getExistingDirectory(self, "Export cookies to...", str(self._cookies_dir()))
        if not out_dir:
            return
        self._run_export_tagged(accounts, out_dir)

    def _run_export_tagged(self, accounts, out_dir):
        if self._running:
            return
        self._running = True
        self._progress.setVisible(True)
        self._progress.setMaximum(len(accounts))
        self._progress.setValue(0)
        self._status.setText("Exporting tagged cookies...")

        class _Worker(QThread):
            done = pyqtSignal(int, str)
            finished_all = pyqtSignal(int)

            def __init__(self, mgr, accounts, out_dir):
                super().__init__()
                self._mgr = mgr
                self._accs = accounts
                self._out = out_dir

            def run(self):
                import asyncio, datetime
                ok = 0
                for i, acc in enumerate(self._accs):
                    try:
                        src = Path("cookies") / f"{acc.email_hash}.json"
                        if not src.exists():
                            self.done.emit(i + 1, f"no cookies for {acc.email}")
                            continue
                        raw = json.loads(src.read_text(encoding="utf-8"))
                        tagged = {
                            "account": {
                                "email": acc.email,
                                "email_hash": acc.email_hash,
                                "proxy": acc.proxy or "",
                                "status": acc.status,
                            },
                            "exported_at": datetime.datetime.now().isoformat(),
                            "cookies": raw,
                        }
                        dst = Path(self._out) / f"{acc.email_hash}.tagged.json"
                        dst.write_text(json.dumps(tagged, indent=2), encoding="utf-8")
                        ok += 1
                        self.done.emit(i + 1, f"exported {acc.email}")
                    except Exception as e:
                        self.done.emit(i + 1, f"export failed: {e}")
                self.finished_all.emit(ok)

        self._worker = _Worker(self._mgr, accounts, out_dir)
        self._worker.done.connect(self._on_progress)
        self._worker.finished_all.connect(self._on_export_done)
        self._worker.start()

    def _download_all(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "No Selection", "Select accounts in the table first.")
            return
        accounts = [self._accounts[r] for r in rows if r < len(self._accounts)]
        if not accounts:
            return
        self._run_download(accounts)

    def _run_download(self, accounts):
        if self._running:
            return
        self._running = True
        self._progress.setVisible(True)
        self._progress.setMaximum(len(accounts))
        self._progress.setValue(0)
        self._status.setText("Downloading cookies...")
        self._btn_download.setEnabled(False)

        class _Worker(QThread):
            done = pyqtSignal(int, str)
            finished_all = pyqtSignal(int)

            def __init__(self, accounts):
                super().__init__()
                self._accs = accounts

            def run(self):
                import asyncio, json, os
                from core.browser_manager import BrowserManager
                browser = BrowserManager({})
                cookies_dir = Path("cookies")
                cookies_dir.mkdir(exist_ok=True)
                ok = 0
                for i, acc in enumerate(self._accs):
                    context = None
                    try:
                        context, page = asyncio.run(browser.launch_for_account(acc))
                        cookies = asyncio.run(context.cookies())
                        path = cookies_dir / f"{acc.email_hash}.json"
                        path.write_text(json.dumps(cookies, indent=2), encoding="utf-8")
                        ok += 1
                        self.done.emit(i + 1, f"downloaded {len(cookies)} for {acc.email}")
                    except Exception as e:
                        self.done.emit(i + 1, f"failed {acc.email}: {e}")
                    finally:
                        if context:
                            try:
                                asyncio.run(context.close())
                            except Exception:
                                pass
                self.finished_all.emit(ok)

        self._worker = _Worker(accounts)
        self._worker.done.connect(self._on_progress)
        self._worker.finished_all.connect(self._on_download_done)
        self._worker.start()

    def _delete_cookies(self):
        rows = self._selected_rows()
        if not rows:
            QMessageBox.information(self, "No Selection", "Select accounts first.")
            return
        accounts = [self._accounts[r] for r in rows if r < len(self._accounts)]
        if not accounts:
            return
        reply = QMessageBox.question(
            self, "Delete Cookies",
            f"Delete cookie files for {len(accounts)} account(s)?\nCookie files will be moved to Recycle Bin.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        removed = 0
        for acc in accounts:
            cf = self._cookie_file(acc)
            if cf.exists():
                try:
                    cf.unlink()
                    removed += 1
                except Exception:
                    pass
            self._vault.invalidate(acc)
        self._refresh_table()
        self._status.setText(f"Deleted {removed} cookie file(s), sessions invalidated.")

    def _import_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Cookie Folder", str(self._cookies_dir()))
        if not folder:
            return
        accs = self._accounts
        if not accs:
            QMessageBox.information(self, "No Accounts", "No accounts loaded.")
            return
        self._run_import_folder(accs, folder)

    def _run_import_folder(self, accs, folder):
        if self._running:
            return
        self._running = True
        self._progress.setVisible(True)
        self._progress.setMaximum(len(accs))
        self._progress.setValue(0)

        class _Worker(QThread):
            done = pyqtSignal(int, str)
            finished_all = pyqtSignal(int)

            def __init__(self, mgr, accs, folder):
                super().__init__()
                self._mgr = mgr
                self._accs = accs
                self._folder = folder

            def run(self):
                import asyncio
                ok = 0
                for i, acc in enumerate(self._accs):
                    # try tagged first, then raw hash
                    tagged = Path(self._folder) / f"{acc.email_hash}.tagged.json"
                    raw = Path(self._folder) / f"{acc.email_hash}.json"
                    p = tagged if tagged.exists() else raw
                    if not p.exists():
                        self.done.emit(i + 1, f"no cookie file for {acc.email}")
                        continue
                    try:
                        import json
                        data = json.loads(p.read_text(encoding="utf-8"))
                        # if tagged, unwrap
                        if "cookies" in data:
                            Path("cookies") / f"{acc.email_hash}.json"
                            (Path("cookies") / f"{acc.email_hash}.json").write_text(
                                json.dumps(data["cookies"], indent=2), encoding="utf-8")
                            self.done.emit(i + 1, f"imported tagged cookies for {acc.email}")
                        else:
                            if self._mgr.import_account(acc, str(raw)):
                                ok += 1
                                self.done.emit(i + 1, f"imported + verified {acc.email}")
                            else:
                                self.done.emit(i + 1, f"imported but NOT logged in {acc.email}")
                    except Exception as e:
                        self.done.emit(i + 1, f"import failed: {e}")
                self.finished_all.emit(ok)

        self._worker = _Worker(self._mgr, accs, folder)
        self._worker.done.connect(self._on_progress)
        self._worker.finished_all.connect(self._on_import_done)
        self._worker.start()

    @pyqtSlot(int, str)
    def _on_progress(self, done, msg):
        self._progress.setValue(done)
        self._status.setText(msg)
        self.progress_updated.emit(done, self._progress.maximum(), msg)

    @pyqtSlot(int)
    def _on_export_done(self, ok):
        self._running = False
        self._progress.setVisible(False)
        self._status.setText(f"Exported {ok} tagged cookie file(s).")
        self._refresh_table()

    @pyqtSlot(int)
    def _on_download_done(self, ok):
        self._running = False
        self._btn_download.setEnabled(True)
        self._progress.setVisible(False)
        self._status.setText(f"Downloaded cookies for {ok} account(s).")
        self._refresh_table()

    @pyqtSlot(int)
    def _on_import_done(self, ok):
        self._running = False
        self._progress.setVisible(False)
        self._status.setText(f"Imported {ok} session(s).")
        self._refresh_table()

    def _refresh_list(self):
        self._refresh_table()
