from __future__ import annotations

from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QMenuBar, QMenu, QStatusBar, QLabel,
    QMessageBox, QFileDialog,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence, QFont

from constants import APP_NAME, APP_VERSION
from core.app_controller import AppController
from gui.logo import logo_pixmap, app_icon, apply_native_icon


MODERN_STYLESHEET = """
/* ═══════════════════════════════════════════════════════════════
   Gmail SMTP Forge Pro — Design System v2
   Palette: OLED black (#0B0C0E), dark surface (#15171B),
   orange accent (#F97316), green (#22C55E), red (#EF4444)
   ═══════════════════════════════════════════════════════════════ */

* {
    outline: none;
    font-family: "Segoe UI Variable", "Segoe UI", system-ui, -apple-system, sans-serif;
    font-size: 13px;
}

QMainWindow {
    background-color: #0B0C0E;
    color: #F6F7F9;
}

QWidget {
    background: transparent;
}

/* ── Tab Widget ── */
QTabWidget::pane {
    border: none;
    background-color: #0B0C0E;
    border-radius: 12px;
    top: -1px;
}

QTabBar {
    background: transparent;
    padding: 0 12px;
}

QTabBar::tab {
    background-color: transparent;
    color: #6B7280;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 10px 20px;
    margin-right: 2px;
    font-weight: 600;
    font-size: 13px;
}

QTabBar::tab:hover:!selected {
    color: #D1D5DB;
    background-color: rgba(255, 255, 255, 0.04);
    border-radius: 8px 8px 0 0;
}

QTabBar::tab:selected {
    color: #F97316;
    border-bottom: 2px solid #F97316;
    background: transparent;
}

/* ── Menu Bar ── */
QMenuBar {
    background-color: #0B0C0E;
    color: #F6F7F9;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    padding: 3px 12px;
    font-weight: 500;
}

QMenuBar::item {
    background: transparent;
    border-radius: 6px;
    padding: 6px 14px;
    margin-right: 4px;
}

QMenuBar::item:selected {
    background-color: rgba(249, 115, 22, 0.12);
    color: #F97316;
}

QMenu {
    background-color: #1A1C22;
    color: #F6F7F9;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 6px;
}

QMenu::item {
    padding: 7px 18px;
    border-radius: 6px;
}

QMenu::item:selected {
    background-color: rgba(249, 115, 22, 0.15);
    color: #F97316;
}

QMenu::separator {
    height: 1px;
    background-color: rgba(255, 255, 255, 0.06);
    margin: 6px 10px;
}

/* ── Status Bar ── */
QStatusBar {
    background-color: #111317;
    color: #9CA3AF;
    border-top: 1px solid rgba(255, 255, 255, 0.06);
    padding: 2px 14px;
    font-size: 12px;
}

QStatusBar QLabel {
    color: #9CA3AF;
    padding: 0 10px;
}

/* ── Typography ── */
QLabel {
    color: #F6F7F9;
}

QLabel[heading="true"] {
    color: #F6F7F9;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: -0.01em;
}

QLabel[subheading="true"] {
    color: #9CA3AF;
    font-size: 13px;
}

QLabel[hint="true"] {
    color: #6B7280;
    font-size: 11px;
}

QLabel[metric="true"] {
    color: #F97316;
    font-size: 24px;
    font-weight: 800;
    letter-spacing: -0.02em;
}

/* ── Page Chrome ── */
QLabel[page-title="true"] {
    color: #F6F7F9;
    font-size: 18px;
    font-weight: 800;
    letter-spacing: -0.02em;
}

QLabel[page-sub="true"] {
    color: #6B7280;
    font-size: 11px;
    font-weight: 400;
}

QLabel[page-glyph="true"] {
    color: #F97316;
    font-size: 20px;
    font-weight: 800;
}

QFrame[divider="true"] {
    background-color: rgba(255, 255, 255, 0.06);
    max-height: 1px;
    margin: 4px 0;
}

/* ── Group Boxes (Cards) ── */
QGroupBox {
    background-color: #15171B;
    color: #F6F7F9;
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 10px;
    margin-top: 10px;
    padding: 12px;
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: -8px;
    padding: 2px 8px;
    background-color: #0B0C0E;
    border-radius: 6px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    color: #F97316;
    font-size: 10px;
    font-weight: 800;
}

QGroupBox[card="true"] {
    background-color: #15171B;
    border: 1px solid rgba(255, 255, 255, 0.06);
    padding: 0px;
}

QGroupBox[glass="true"] {
    background-color: rgba(21, 23, 27, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.08);
}

/* ── Tables ── */
QTableWidget {
    background-color: #15171B;
    color: #F6F7F9;
    gridline-color: rgba(255, 255, 255, 0.04);
    alternate-background-color: #181A20;
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 10px;
    selection-background-color: rgba(249, 115, 22, 0.18);
    selection-color: #FFFFFF;
}

QTableWidget::item {
    padding: 6px 10px;
    border: none;
    border-bottom: 1px solid rgba(255, 255, 255, 0.03);
}

QTableWidget::item:selected {
    background-color: rgba(249, 115, 22, 0.18);
}

QTableWidget::item:hover {
    background-color: rgba(255, 255, 255, 0.04);
}

QHeaderView::section {
    background-color: #0F1115;
    color: #9CA3AF;
    padding: 10px 12px;
    border: none;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    font-weight: 600;
    font-size: 11px;
    letter-spacing: 0.02em;
}

QHeaderView::section:first {
    border-top-left-radius: 10px;
}

QHeaderView::section:last {
    border-top-right-radius: 10px;
}

/* ── Buttons ── */
QPushButton {
    background-color: #1F2128;
    color: #F6F7F9;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 8px 18px;
    font-weight: 600;
    min-height: 36px;
}

QPushButton:hover {
    background-color: #2A2D36;
    border-color: rgba(255, 255, 255, 0.12);
}

QPushButton:pressed {
    background-color: #111216;
}

QPushButton:disabled {
    background-color: #1A1C21;
    color: #4B5563;
    border-color: rgba(255, 255, 255, 0.04);
}

QPushButton[primary="true"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #F97316, stop:1 #EA580C);
    color: #FFFFFF;
    border: none;
    font-weight: 700;
}

QPushButton[primary="true"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #FB923C, stop:1 #F97316);
}

QPushButton[primary="true"]:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #EA580C, stop:1 #C2410C);
}

QPushButton[primary="true"]:disabled {
    background: #7C2D12;
    color: #FED7AA;
}

QPushButton[danger="true"] {
    background-color: rgba(239, 68, 68, 0.12);
    color: #FCA5A5;
    border-color: rgba(239, 68, 68, 0.25);
}

QPushButton[danger="true"]:hover {
    background-color: rgba(239, 68, 68, 0.20);
}

QPushButton[success="true"] {
    background-color: rgba(34, 197, 94, 0.12);
    color: #86EFAC;
    border-color: rgba(34, 197, 94, 0.25);
}

QPushButton[success="true"]:hover {
    background-color: rgba(34, 197, 94, 0.20);
}

QPushButton[ghost="true"] {
    background-color: transparent;
    border: 1px solid rgba(255, 255, 255, 0.10);
    color: #9CA3AF;
}

QPushButton[ghost="true"]:hover {
    background-color: rgba(255, 255, 255, 0.06);
    color: #F6F7F9;
}

QPushButton[compact="true"] {
    padding: 5px 12px;
    min-height: 30px;
    font-size: 12px;
}

/* Legacy aliases */
QPushButton[add="true"] {
    background-color: rgba(34, 197, 94, 0.12);
    color: #86EFAC;
    border-color: rgba(34, 197, 94, 0.25);
}
QPushButton[add="true"]:hover {
    background-color: rgba(34, 197, 94, 0.20);
}

QPushButton[select="true"] {
    background-color: rgba(255, 255, 255, 0.06);
    color: #D1D5DB;
    border-color: rgba(255, 255, 255, 0.10);
}
QPushButton[select="true"]:hover {
    background-color: rgba(255, 255, 255, 0.10);
}

QPushButton[edit="true"] {
    background-color: rgba(245, 158, 11, 0.12);
    color: #FCD34D;
    border-color: rgba(245, 158, 11, 0.25);
}
QPushButton[edit="true"]:hover {
    background-color: rgba(245, 158, 11, 0.20);
}

/* ── Inputs ── */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit {
    background-color: #0F1115;
    color: #F6F7F9;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 8px 12px;
    selection-background-color: rgba(249, 115, 22, 0.35);
    min-height: 20px;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QComboBox:focus, QTextEdit:focus {
    border: 1px solid rgba(249, 115, 22, 0.50);
    background-color: #111318;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #9CA3AF;
}

QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
    width: 20px;
    margin: 2px;
    border-radius: 4px;
}

QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: rgba(249, 115, 22, 0.15);
}

/* ── Checkboxes ── */
QCheckBox {
    color: #F6F7F9;
    spacing: 8px;
    min-height: 20px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background-color: #0F1115;
}

QCheckBox::indicator:checked {
    background-color: #F97316;
    border-color: #F97316;
}

QCheckBox::indicator:hover {
    border-color: rgba(249, 115, 22, 0.4);
}

/* ── Radio Buttons ── */
QRadioButton {
    color: #F6F7F9;
    spacing: 6px;
    min-height: 20px;
}

QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background-color: #0F1115;
}

QRadioButton::indicator:checked {
    background-color: #F97316;
    border-color: #F97316;
}

/* ── Progress Bar ── */
QProgressBar {
    background-color: #0F1115;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 999px;
    text-align: center;
    color: #FFFFFF;
    font-weight: 700;
    font-size: 11px;
    min-height: 22px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FDBA74, stop:0.5 #F97316, stop:1 #EA580C);
    border-radius: 999px;
}

/* ── Scrollbars ── */
QScrollBar:vertical {
    background-color: rgba(255, 255, 255, 0.03);
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background-color: rgba(255, 255, 255, 0.12);
    border-radius: 4px;
    min-height: 40px;
}

QScrollBar::handle:vertical:hover {
    background-color: rgba(249, 115, 22, 0.5);
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: rgba(255, 255, 255, 0.03);
    height: 8px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal {
    background-color: rgba(255, 255, 255, 0.12);
    border-radius: 4px;
    min-width: 40px;
}

QScrollBar::handle:horizontal:hover {
    background-color: rgba(249, 115, 22, 0.5);
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ── Tooltips ── */
QToolTip {
    background-color: #1A1C22;
    color: #F6F7F9;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}

/* ── ToolBar ── */
QToolBar {
    background-color: #111317;
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-radius: 10px;
    padding: 6px;
    spacing: 6px;
}

QToolBar QToolButton {
    background-color: #1F2128;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 600;
    min-height: 34px;
}

QToolBar QToolButton:hover {
    background-color: #2A2D36;
    border-color: rgba(255, 255, 255, 0.12);
}

QToolBar QToolButton:pressed {
    background-color: #111216;
}

/* ── Status Pill ── */
QLabel[pill="true"] {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 999px;
    padding: 3px 10px;
    color: #9CA3AF;
    font-size: 11px;
    font-weight: 600;
}

QLabel[pill="true"][tone="good"] {
    background-color: rgba(34, 197, 94, 0.12);
    border-color: rgba(34, 197, 94, 0.3);
    color: #86EFAC;
}

QLabel[pill="true"][tone="warn"] {
    background-color: rgba(249, 115, 22, 0.12);
    border-color: rgba(249, 115, 22, 0.3);
    color: #FDBA74;
}

QLabel[pill="true"][tone="bad"] {
    background-color: rgba(239, 68, 68, 0.12);
    border-color: rgba(239, 68, 68, 0.3);
    color: #FCA5A5;
}

/* ── Dialogs ── */
QDialog {
    background-color: #0B0C0E;
    color: #F6F7F9;
}

QMessageBox {
    background-color: #15171B;
    color: #F6F7F9;
}

QFileDialog {
    background-color: #15171B;
    color: #F6F7F9;
}
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._processed_count = 0

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.resize(1180, 760)
        self.setMinimumSize(900, 600)
        self.setStyleSheet(MODERN_STYLESHEET)

        self._tabs = QTabWidget()
        self.setCentralWidget(self._tabs)

        self._setup_menu()
        self._setup_status()

        self._tab_accounts = None
        self._tab_app_passwords = None
        self._tab_profile = None
        self._tab_profiles = None
        self._tab_smtp = None
        self._tab_settings = None

    def _setup_menu(self):
        mb = self.menuBar()

        logo = QLabel()
        logo.setPixmap(logo_pixmap(26))
        logo.setContentsMargins(12, 0, 8, 0)
        mb.setCornerWidget(logo, Qt.Corner.TopLeftCorner)

        file_menu = mb.addMenu("&File")
        act = QAction("Import CSV", self)
        act.triggered.connect(self._on_import_csv)
        file_menu.addAction(act)
        act = QAction("Import TXT", self)
        act.triggered.connect(self._on_import_txt)
        file_menu.addAction(act)
        act = QAction("Export Results", self)
        act.triggered.connect(self._on_export)
        file_menu.addAction(act)
        file_menu.addSeparator()
        act = QAction("&Restart", self)
        act.setShortcut(QKeySequence("Ctrl+R"))
        act.triggered.connect(self._on_restart)
        file_menu.addAction(act)
        act = QAction("E&xit", self)
        act.setShortcut(QKeySequence("Ctrl+Q"))
        act.triggered.connect(self.close)
        file_menu.addAction(act)

        help_menu = mb.addMenu("&Help")
        act = QAction("About", self)
        act.triggered.connect(self._on_about)
        help_menu.addAction(act)
        act = QAction("Documentation", self)
        act.triggered.connect(self._on_docs)
        help_menu.addAction(act)

    def _setup_status(self):
        self._status_accounts = QLabel(" Accounts: 0 ")
        self._status_processed = QLabel(" Processed: 0 ")
        self._status_progress = QLabel(" Ready ")
        self._license_badge = QLabel(" TRIAL ")
        self._license_badge.setStyleSheet(
            "color: #FDBA74; background: rgba(249,115,22,0.12); "
            "border: 1px solid rgba(249,115,22,0.25); "
            "border-radius: 4px; padding: 2px 8px; font-size: 11px; font-weight: 700;"
        )
        for w in (self._status_accounts, self._status_processed, self._status_progress):
            w.setStyleSheet("color: #9CA3AF;")
        self.statusBar().addPermanentWidget(self._status_progress)
        self.statusBar().addPermanentWidget(self._status_processed)
        self.statusBar().addPermanentWidget(self._status_accounts)
        self.statusBar().addPermanentWidget(self._license_badge)

    def set_license_badge(self, tier: str = "TRIAL"):
        colors = {
            "TRIAL": ("#FDBA74", "rgba(249,115,22,0.12)", "rgba(249,115,22,0.25)"),
            "STARTER": ("#93C5FD", "rgba(59,130,246,0.12)", "rgba(59,130,246,0.25)"),
            "PRO": ("#86EFAC", "rgba(34,197,94,0.12)", "rgba(34,197,94,0.25)"),
            "ENTERPRISE": ("#C4B5FD", "rgba(139,92,246,0.12)", "rgba(139,92,246,0.25)"),
            "LTD": ("#FCD34D", "rgba(245,158,11,0.12)", "rgba(245,158,11,0.25)"),
        }
        fg, bg, border = colors.get(tier.upper(), ("#9CA3AF", "rgba(255,255,255,0.05)", "rgba(255,255,255,0.10)"))
        self._license_badge.setText(f" {tier} ")
        self._license_badge.setStyleSheet(
            f"color: {fg}; background: {bg}; "
            f"border: 1px solid {border}; "
            f"border-radius: 4px; padding: 2px 8px; font-size: 11px; font-weight: 700;"
        )

    # ── tab registration ───────────────────────────────────────────
    def register_accounts_tab(self, tab):
        self._tab_accounts = tab
        self._tabs.addTab(tab, "Accounts")
        tab.accounts_changed.connect(self._update_accounts_count)

    def register_app_passwords_tab(self, tab, accounts_getter):
        self._tab_app_passwords = tab
        tab.accounts_changed.connect(self._update_accounts_count)
        self._tabs.addTab(tab, "App Passwords")

    def register_profile_tab(self, tab):
        self._tab_profile = tab
        self._tabs.addTab(tab, "Profile Editor")
        tab.progress_updated.connect(self._on_profile_progress)
        tab.operation_complete.connect(self._on_profile_done)

    def _on_profile_progress(self, done: int, total: int):
        self.set_progress(done, total, f"Editing profiles ({done}/{total})")

    def _on_profile_done(self, status: str, msg: str):
        self.set_ready()
        self.statusBar().showMessage(msg, 5000)

    def register_smtp_tab(self, tab):
        self._tab_smtp = tab
        self._tabs.addTab(tab, "SMTP Tester")

    def register_profiles_tab(self, tab):
        self._tab_profiles = tab
        self._tabs.addTab(tab, "Browser Profiles")
        tab.accounts_changed.connect(self._update_accounts_count)

    def register_dashboard_tab(self, tab):
        self._tab_dashboard = tab
        self._tabs.addTab(tab, "Dashboard")
        tab.accounts_changed.connect(self._update_accounts_count)

    def register_cookies_tab(self, tab):
        self._tab_cookies = tab
        self._tabs.addTab(tab, "Cookies")
        tab.accounts_changed.connect(self._update_accounts_count)
        tab.progress_updated.connect(self._on_cookies_progress)

    def _on_cookies_progress(self, done: int, total: int, msg: str):
        self.set_progress(done, total, f"Cookies ({done}/{total})")

    def register_settings_tab(self, tab):
        self._tab_settings = tab
        self._tabs.addTab(tab, "Settings")

    # ── status updates ─────────────────────────────────────────────
    def set_accounts_count(self, n: int):
        self._status_accounts.setText(f" Accounts: {n} ")

    def set_progress(self, done: int, total: int, text: str = ""):
        self._processed_count = done
        self._status_processed.setText(f" Processed: {done}/{total} ")
        self._status_progress.setText(text or f"Processing {done}/{total}...")

    def set_ready(self):
        self._status_progress.setText(" Ready ")
        self._status_processed.setText(
            f" Processed: {self._processed_count} "
        )

    def _update_accounts_count(self, count: int):
        self.set_accounts_count(count)

    # ── menu handlers ──────────────────────────────────────────────
    def _on_import_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import CSV", "", "CSV Files (*.csv);;All Files (*)")
        if path and self._tab_accounts:
            self._tab_accounts.import_csv(path)

    def _on_import_txt(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import TXT", "", "Text Files (*.txt);;All Files (*)")
        if path and self._tab_accounts:
            self._tab_accounts.import_txt(path)

    def _on_export(self):
        path = QFileDialog.getExistingDirectory(self, "Select Export Directory", "exports")
        if path:
            # signal to app passwords tab if exists
            pass

    def closeEvent(self, event):
        # stop any running automation worker cleanly so the thread isn't
        # destroyed mid-run (avoids QThreadStorage warnings / resource leaks)
        tab = getattr(self, "_tab_app_passwords", None)
        if tab is not None and getattr(tab, "_running", False):
            try:
                tab._stop()
            except Exception:
                pass
        super().closeEvent(event)

    def _on_restart(self):
        reply = QMessageBox.question(
            self, "Restart", "Restart the application?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        import sys, os
        from PyQt6.QtWidgets import QApplication
        QApplication.quit()
        # relaunch the same interpreter with the same args
        os.execl(sys.executable, sys.executable, *sys.argv)

    def _on_about(self):
        QMessageBox.about(self, f"About {APP_NAME}",
                          f"{APP_NAME} v{APP_VERSION}\n"
                          "Automate Gmail SMTP app password creation.\n"
                          "Forge Labs LLC")

    def _on_docs(self):
        QMessageBox.information(self, "Documentation",
                                "Visit gmailsmtpforge.com/docs for full documentation.")