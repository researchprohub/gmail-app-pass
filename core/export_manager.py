from __future__ import annotations

import csv
import logging
import sqlite3
from pathlib import Path
from typing import Optional

from models import Account


class ExportManager:
    def __init__(self, db_path: str = "data/accounts.db"):
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(str(self._db_path))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                email TEXT PRIMARY KEY,
                account_password TEXT,
                app_password TEXT,
                status TEXT,
                created_at TEXT,
                proxy_used TEXT,
                two_fa_method TEXT
            )
        """)
        conn.commit()
        conn.close()

    def export_account(self, account: Account, export_dir: str) -> dict:
        """Write one account to CSV, TXT, and SQLite immediately. Returns paths written."""
        out = Path(export_dir)
        out.mkdir(parents=True, exist_ok=True)
        paths = {}

        # CSV (append)
        csv_path = out / "accounts.csv"
        write_header = not csv_path.exists()
        with open(csv_path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if write_header:
                w.writerow(["email", "account_password", "app_password", "status",
                            "created_at", "proxy_used", "two_fa_method"])
            w.writerow([
                account.email,
                account.password,
                account.app_password or "",
                account.status,
                account.created_at,
                account.proxy or "",
                "TOTP" if account.totp_secret else "SMS" if account.status in ("WAITING_2FA", "2FA_REQUIRED") else "NONE",
            ])
        paths["csv"] = str(csv_path)

        # TXT (append, successful only)
        if account.app_password:
            txt_path = out / "accounts.txt"
            with open(txt_path, "a", encoding="utf-8") as f:
                f.write(f"{account.email} | Account PW: {account.password or ''} | App PW: {account.app_password}\n")
            paths["txt"] = str(txt_path)

        # SQLite
        try:
            conn = sqlite3.connect(str(self._db_path), timeout=5)
            conn.execute("""
                INSERT OR REPLACE INTO accounts
                (email, account_password, app_password, status, created_at, proxy_used, two_fa_method)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                account.email,
                account.password,
                account.app_password or "",
                account.status,
                account.created_at,
                account.proxy or "",
                "TOTP" if account.totp_secret else "SMS" if account.status in ("WAITING_2FA", "2FA_REQUIRED") else "NONE",
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            logging.getLogger("export").warning("SQLite write failed for %s: %s", account.email, e)

        return paths

    def export_batch(self, accounts: list[Account], export_dir: str) -> dict:
        """Export all, returns dict of written files mapped to counts."""
        written = {"csv": 0, "txt": 0, "db": len(accounts)}
        for acc in accounts:
            self.export_account(acc, export_dir)
            written["csv"] += 1
            if acc.app_password:
                written["txt"] += 1
        return written