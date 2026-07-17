from __future__ import annotations

from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPainter, QPen, QColor, QBrush, QPainterPath


class Sparkline(QWidget):
    """Lightweight QPainter line chart. No external chart libs.

    series: list[float] normalized internally. color: stroke color.
    fill: optional area fill under the line.
    """

    def __init__(self, series: list[float] | None = None, color: str = "#F97316",
                 fill: bool = True, height: int = 48):
        super().__init__()
        self._series = series or []
        self._color = QColor(color)
        self._fill = fill
        self.setMinimumHeight(height)
        self.setMinimumWidth(120)

    def set_series(self, series: list[float]):
        self._series = series or []
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(160, self.minimumHeight())

    def paintEvent(self, event):
        if not self._series:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        pad = 4
        n = len(self._series)
        if n == 1:
            pts = [(w / 2, h / 2)]
        else:
            lo = min(self._series)
            hi = max(self._series)
            rng = (hi - lo) or 1.0
            pts = []
            for i, v in enumerate(self._series):
                x = pad + (w - 2 * pad) * (i / (n - 1))
                y = (h - pad) - (h - 2 * pad) * ((v - lo) / rng)
                pts.append((x, y))

        # area fill
        if self._fill and len(pts) > 1:
            path = QPainterPath()
            path.moveTo(pts[0][0], h - pad)
            for x, y in pts:
                path.lineTo(x, y)
            path.lineTo(pts[-1][0], h - pad)
            path.closeSubpath()
            fill_color = QColor(self._color)
            fill_color.setAlpha(40)
            painter.fillPath(path, QBrush(fill_color))

        # line
        pen = QPen(self._color, 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        for i in range(1, len(pts)):
            painter.drawLine(*pts[i - 1], *pts[i])

        # last-point dot
        if pts:
            painter.setBrush(QBrush(self._color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(pts[-1][0] - 2.5, pts[-1][1] - 2.5, 5, 5)
