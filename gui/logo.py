from __future__ import annotations

import os

from PyQt6.QtGui import (
    QPixmap, QPainter, QBrush, QPen, QColor, QIcon, QFont, QPolygonF,
)
from PyQt6.QtCore import Qt, QPointF, QRectF, QSize


def _draw_logo(p: QPainter, size: int):
    """Draw the Forge mark: orange anvil on a dark rounded tile."""
    dark = QColor("#0B0C0E")
    orange = QColor("#F97316")
    orange_d = QColor("#EA580C")
    light = QColor("#FDBA74")

    pad = int(size * 0.10)
    tile = QRectF(pad, pad, size - 2 * pad, size - 2 * pad)

    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    # tile background
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(dark))
    p.drawRoundedRect(tile, size * 0.18, size * 0.18)

    # subtle inner border
    p.setPen(QPen(QColor("#1F2128"), max(1, size * 0.012)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(tile.adjusted(2, 2, -2, -2), size * 0.17, size * 0.17)

    cx = size / 2.0
    # anvil geometry (normalized to size)
    def P(x, y):
        return QPointF(x * size, y * size)

    # anvil top (the striking face + horns)
    top = QPolygonF([
        P(0.30, 0.34), P(0.40, 0.30), P(0.60, 0.30), P(0.70, 0.34),
        P(0.66, 0.42), P(0.34, 0.42),
    ])
    # anvil waist + base
    body = QPolygonF([
        P(0.40, 0.44), P(0.60, 0.44), P(0.56, 0.58),
        P(0.72, 0.62), P(0.72, 0.70), P(0.28, 0.70),
        P(0.28, 0.62), P(0.44, 0.58),
    ])

    grad = orange
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(grad))
    p.drawPolygon(top)
    p.setBrush(QBrush(orange_d))
    p.drawPolygon(body)

    # highlight glint on the top face
    p.setBrush(QBrush(light))
    p.setOpacity(0.5)
    p.drawPolygon(QPolygonF([P(0.40, 0.31), P(0.60, 0.31), P(0.55, 0.36), P(0.45, 0.36)]))
    p.setOpacity(1.0)


def render_logo(size: int) -> QPixmap:
    px = QPixmap(size, size)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    _draw_logo(p, size)
    p.end()
    return px


def build_icon(assets_dir: str = "assets") -> str:
    """Render a proper multi-resolution .ico and return its path.

    Qt's QPixmap.save(..., "ICO") writes a single-size ICO which Windows
    renders as a broken/blank icon at taskbar sizes. We pack a real
    multi-resolution ICO (PNG-compressed entries, supported Vista+) so the
    taskbar, Alt-Tab, and title bar all show the forge mark.
    """
    import struct
    from PyQt6.QtCore import QBuffer, QByteArray

    os.makedirs(assets_dir, exist_ok=True)
    path = os.path.join(assets_dir, "app_icon.ico")

    sizes = [16, 24, 32, 48, 64, 128, 256]
    images: list[tuple[int, bytes]] = []
    for s in sizes:
        px = render_logo(s)
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QBuffer.OpenModeFlag.WriteOnly)
        px.save(buf, "PNG")
        buf.close()
        images.append((s, bytes(ba)))

    # ICONDIR header: reserved(2)=0, type(2)=1 (icon), count(2)=N
    header = struct.pack("<HHH", 0, 1, len(images))
    entries = b""
    offset = 6 + 16 * len(images)
    data = b""
    for s, png in images:
        w = 0 if s >= 256 else s
        h = 0 if s >= 256 else s
        # width, height, colors, reserved, planes, bitcount, size, offset
        entries += struct.pack(
            "<BBBBHHII", w, h, 0, 0, 1, 32, len(png), offset
        )
        data += png
        offset += len(png)

    with open(path, "wb") as f:
        f.write(header + entries + data)
    return path


def app_icon(assets_dir: str = "assets") -> QIcon:
    path = os.path.join(assets_dir, "app_icon.ico")
    if not os.path.exists(path):
        path = build_icon(assets_dir)
    return QIcon(path)


def _load_hicon(path: str, size: int = 0):
    """Load a HICON from an .ico via Win32, with correct 64-bit handle types.

    Without explicit restype/argtypes ctypes assumes c_int (32-bit) for the
    return value, which truncates the HICON handle on 64-bit Windows and
    yields the generic 'broken' icon. We set the types explicitly.
    """
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.LoadImageW.argtypes = [
            wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
            ctypes.c_int, ctypes.c_int, wintypes.UINT,
        ]
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        flags = LR_LOADFROMFILE
        if size == 0:
            flags |= 0x0040  # LR_DEFAULTSIZE
        return user32.LoadImageW(None, path, IMAGE_ICON, size, size, flags)
    except Exception:
        return 0


def apply_native_icon(hwnd: int, assets_dir: str = "assets") -> bool:
    """Force the Windows taskbar/title bar to show our icon.

    Uses WM_SETICON (per-window small+big icon) which is the reliable path,
    plus SetClassLongPtrW as a belt-and-suspenders fallback. All ctypes
    handles use pointer-sized types so nothing is truncated on 64-bit.
    Returns True if applied.
    """
    try:
        import ctypes
        from ctypes import wintypes
        path = os.path.join(assets_dir, "app_icon.ico")
        if not os.path.exists(path):
            path = build_icon(assets_dir)

        hicon_small = _load_hicon(path, 16)
        hicon_big = _load_hicon(path, 32)
        if not hicon_small and not hicon_big:
            return False

        user32 = ctypes.windll.user32
        # SendMessageW(hwnd, WM_SETICON, wparam, lparam) — lparam is the HICON
        user32.SendMessageW.restype = ctypes.c_longlong
        user32.SendMessageW.argtypes = [
            wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t,
        ]
        WM_SETICON = 0x0080
        ICON_SMALL, ICON_BIG = 0, 1
        if hicon_small:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
        if hicon_big:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)

        # also override the window-class icons (affects taskbar grouping)
        try:
            GCLP_HICON, GCLP_HICONSM = -14, -34
            user32.SetClassLongPtrW.restype = ctypes.c_size_t
            user32.SetClassLongPtrW.argtypes = [
                wintypes.HWND, ctypes.c_int, ctypes.c_size_t,
            ]
            if hicon_big:
                user32.SetClassLongPtrW(hwnd, GCLP_HICON, hicon_big)
            if hicon_small:
                user32.SetClassLongPtrW(hwnd, GCLP_HICONSM, hicon_small)
        except Exception:
            pass
        return True
    except Exception:
        return False


def logo_pixmap(size: int = 96) -> QPixmap:
    return render_logo(size)


if __name__ == "__main__":
    out = build_icon()
    print("wrote", out)
