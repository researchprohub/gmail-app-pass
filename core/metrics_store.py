from __future__ import annotations

import json
import os
import time
from typing import Optional


METRICS_PATH = os.path.join("data", "metrics.json")
_MAX_HISTORY = 60  # keep last 60 batch snapshots for sparklines


class MetricsStore:
    """Tracks per-batch completion stats and exposes sparkline series.

    Persisted to data/metrics.json so trends survive restarts. No external
    deps — just stdlib json.
    """

    def __init__(self, path: str = METRICS_PATH):
        self._path = path
        self._history: list[dict] = []
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        self._load()

    def _load(self):
        if os.path.exists(self._path):
            try:
                with open(self._path, "r") as f:
                    self._history = json.load(f)
            except Exception:
                self._history = []

    def _save(self):
        try:
            with open(self._path, "w") as f:
                json.dump(self._history[-_MAX_HISTORY:], f)
        except Exception:
            pass

    def record_batch(self, total: int, completed: int, failed: int,
                     label: str = "") -> None:
        snapshot = {
            "t": int(time.time()),
            "total": total,
            "completed": completed,
            "failed": failed,
            "rate": round(completed / total, 3) if total else 0.0,
            "label": label,
        }
        self._history.append(snapshot)
        self._history = self._history[-_MAX_HISTORY:]
        self._save()

    def completion_rates(self) -> list[float]:
        """Series of completion-rate (0..1) for sparkline."""
        return [h["rate"] for h in self._history]

    def completed_series(self) -> list[int]:
        return [h["completed"] for h in self._history]

    def failed_series(self) -> list[int]:
        return [h["failed"] for h in self._history]

    def last(self) -> Optional[dict]:
        return self._history[-1] if self._history else None

    def count(self) -> int:
        return len(self._history)
