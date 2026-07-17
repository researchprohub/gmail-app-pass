from __future__ import annotations

import logging
import logging.handlers
import os
import sys
import datetime

LOG_DIR = "logs"
_FMT = "%(asctime)s [%(levelname)-7s] %(name)s: %(message)s"
_DATEFMT = "%Y-%m-%d %H:%M:%S"

_configured = False


def setup_logging(level: int = logging.DEBUG, console: bool = True) -> logging.Logger:
    """Configure the application-wide logging system.

    Handlers:
      - logs/app.log      : rotating, everything at `level` (DEBUG default)
      - logs/errors.log   : rotating, WARNING and above only
      - logs/session_*.log: one file per run, full detail for debugging
      - console (stderr)  : INFO and above (optional)

    Also installs a global excepthook so uncaught exceptions are logged with
    a full traceback instead of vanishing.
    """
    global _configured
    os.makedirs(LOG_DIR, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(level)

    # avoid duplicate handlers if called twice
    if _configured:
        return root
    for h in list(root.handlers):
        root.removeHandler(h)

    fmt = logging.Formatter(_FMT, datefmt=_DATEFMT)

    # 1) rolling app log (5 MB x 5 backups)
    app_h = logging.handlers.RotatingFileHandler(
        os.path.join(LOG_DIR, "app.log"),
        maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8",
    )
    app_h.setLevel(level)
    app_h.setFormatter(fmt)
    root.addHandler(app_h)

    # 2) errors-only log (WARNING+)
    err_h = logging.handlers.RotatingFileHandler(
        os.path.join(LOG_DIR, "errors.log"),
        maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8",
    )
    err_h.setLevel(logging.WARNING)
    err_h.setFormatter(fmt)
    root.addHandler(err_h)

    # 3) per-session log — clean file each run, easy to attach when debugging
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    sess_h = logging.FileHandler(
        os.path.join(LOG_DIR, f"session_{stamp}.log"), encoding="utf-8",
    )
    sess_h.setLevel(logging.DEBUG)
    sess_h.setFormatter(fmt)
    root.addHandler(sess_h)

    # 4) console
    if console:
        con_h = logging.StreamHandler(sys.stderr)
        con_h.setLevel(logging.INFO)
        con_h.setFormatter(fmt)
        root.addHandler(con_h)

    # quiet noisy third-party libraries in the file logs
    for noisy in ("urllib3", "httpcore", "httpx", "asyncio", "PIL"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    # global uncaught-exception logging
    def _excepthook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        logging.getLogger("uncaught").critical(
            "Unhandled exception", exc_info=(exc_type, exc_value, exc_tb)
        )

    sys.excepthook = _excepthook

    _prune_old_sessions()
    _configured = True
    logging.getLogger("logging_setup").info(
        "logging initialized -> %s (session_%s.log)", os.path.abspath(LOG_DIR), stamp
    )
    return root


def _prune_old_sessions(keep: int = 15):
    """Keep only the newest `keep` session_*.log files."""
    try:
        files = [
            os.path.join(LOG_DIR, f) for f in os.listdir(LOG_DIR)
            if f.startswith("session_") and f.endswith(".log")
        ]
        files.sort(key=os.path.getmtime, reverse=True)
        for old in files[keep:]:
            try:
                os.remove(old)
            except OSError:
                pass
    except OSError:
        pass


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
