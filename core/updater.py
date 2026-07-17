from __future__ import annotations

import webbrowser
import json
import subprocess
import tempfile
import os
import hashlib
import sys
import threading

import requests
from packaging.version import Version

from constants import APP_VERSION, APP_DOMAIN

UPDATE_MANIFEST_URL = f"https://cdn.{APP_DOMAIN}/updates/manifest.json"


class AutoUpdater:

    def check_for_updates(self, channel: str = "stable") -> dict:
        try:
            resp = requests.get(UPDATE_MANIFEST_URL, timeout=10)
            manifest = resp.json()
        except Exception:
            return {"available": False, "error": "Cannot check for updates."}

        latest = manifest.get("channels", {}).get(channel, {})
        latest_version = latest.get("version", "0.0.0")
        download_url = latest.get("download_url", "")
        sha256 = latest.get("sha256", "")
        release_notes = latest.get("release_notes", "")

        if Version(latest_version) > Version(APP_VERSION):
            return {
                "available": True,
                "version": latest_version,
                "url": download_url,
                "sha256": sha256,
                "notes": release_notes,
                "mandatory": latest.get("mandatory", False),
            }
        return {"available": False}

    def download_and_install(self, update_info: dict, progress_callback=None) -> str:
        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as f:
            resp = requests.get(update_info["url"], stream=True, timeout=60)
            total = int(resp.headers.get("content-length", 0))
            downloaded = 0
            hasher = hashlib.sha256()

            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                hasher.update(chunk)
                downloaded += len(chunk)
                if progress_callback:
                    progress_callback(downloaded, total)

            temp_path = f.name

        actual_hash = hasher.hexdigest()
        if actual_hash != update_info["sha256"]:
            os.unlink(temp_path)
            from core.updater import UpdateError
            raise UpdateError("Hash mismatch — update aborted.")

        updater_bat_path = os.path.join(tempfile.gettempdir(), "forge_update.bat")
        bat_content = (
            "@echo off\n"
            "timeout /t 2 /nobreak >nul\n"
            f'copy /y "{temp_path}" "{sys.executable}"\n'
            f'start "" "{sys.executable}"\n'
            f'del "{updater_bat_path}"\n'
        )
        with open(updater_bat_path, "w") as bf:
            bf.write(bat_content)

        subprocess.Popen(["cmd", "/c", updater_bat_path], shell=False,
                        creationflags=subprocess.CREATE_NO_WINDOW)
        return "installing"

    def _verify_manifest_signature(self, manifest: dict):
        pass


class UpdateError(Exception):
    pass