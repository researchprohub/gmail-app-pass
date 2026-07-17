from __future__ import annotations

import time
from typing import Optional

import requests


class CloakRemoteClient:
    """Client for a self-hosted CloakBrowser Manager (cloakhq/cloakbrowser-manager).

    Flow per account:
      1. POST /api/profiles            -> {id}
      2. POST /api/profiles/{id}/launch -> running + cdp_url
      3. connect_over_cdp(manager_url + cdp_url)
    """

    def __init__(self, manager_url: str, timeout: int = 30):
        self._base = manager_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()

    def _url(self, path: str) -> str:
        return f"{self._base}{path}"

    def health(self) -> bool:
        try:
            r = self._session.get(self._url("/api/status"), timeout=5)
            return r.status_code == 200
        except requests.RequestException:
            return False

    def create_profile(self, name: str, proxy: str = "", platform: str = "windows") -> str:
        r = self._session.post(
            self._url("/api/profiles"),
            json={"name": name, "platform": platform, "proxy": proxy or None},
            timeout=self._timeout,
        )
        r.raise_for_status()
        return r.json()["id"]

    def launch_profile(self, profile_id: str) -> str:
        """Launch a profile and return its CDP url (relative to manager base)."""
        r = self._session.post(
            self._url(f"/api/profiles/{profile_id}/launch"),
            timeout=self._timeout,
        )
        r.raise_for_status()
        cdp = r.json().get("cdp_url")
        if not cdp:
            raise RuntimeError("Manager did not return a cdp_url")
        return cdp

    def wait_for_cdp(self, profile_id: str, retries: int = 10, delay: float = 1.0) -> str:
        for _ in range(retries):
            r = self._session.get(
                self._url(f"/api/profiles/{profile_id}/cdp"),
                timeout=self._timeout,
            )
            if r.status_code == 200:
                data = r.json()
                cdp = data.get("cdp_url")
                if cdp:
                    return cdp
            time.sleep(delay)
        raise RuntimeError("CDP endpoint not ready")

    def stop_profile(self, profile_id: str):
        try:
            self._session.post(
                self._url(f"/api/profiles/{profile_id}/stop"),
                timeout=self._timeout,
            )
        except requests.RequestException:
            pass

    def cdp_connect_url(self, cdp_relative: str) -> str:
        return f"{self._base}{cdp_relative}"
