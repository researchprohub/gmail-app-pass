from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QSizePolicy,
    QScrollArea, QGroupBox,
)
from PyQt6.QtCore import Qt


def page_shell(glyph: str, title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout, QHBoxLayout]:
    """Build a padded, scrollable page with header (glyph + titles).

    Returns (scroll_area, content_layout, header_layout).
    The scroll_area is what you add to the tab (it never squeezes content;
    it scrolls when the window is too short). The content_layout holds the
    cards. The header_layout is for action widgets on the right.
    """
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

    root = QWidget()
    root.setProperty("page", "true")
    root.setContentsMargins(0, 0, 0, 0)
    scroll.setWidget(root)

    outer = QVBoxLayout(root)
    outer.setContentsMargins(20, 16, 20, 16)
    outer.setSpacing(0)

    header = QHBoxLayout()
    header.setSpacing(10)
    header.setAlignment(Qt.AlignmentFlag.AlignVCenter)

    g = QLabel(glyph)
    g.setProperty("page-glyph", "true")
    g.setAlignment(Qt.AlignmentFlag.AlignCenter)
    header.addWidget(g)

    titles = QVBoxLayout()
    titles.setSpacing(2)
    t = QLabel(title)
    t.setProperty("page-title", "true")
    s = QLabel(subtitle)
    s.setProperty("page-sub", "true")
    titles.addWidget(t)
    titles.addWidget(s)
    header.addLayout(titles)
    header.addStretch(1)

    outer.addLayout(header)

    div = QFrame()
    div.setProperty("divider", "true")
    div.setFrameShape(QFrame.Shape.HLine)
    div.setFixedHeight(1)
    outer.addWidget(div)

    content = QVBoxLayout()
    content.setContentsMargins(0, 12, 0, 0)
    content.setSpacing(10)
    outer.addLayout(content)

    return scroll, content, header


def card(min_height: int = 0) -> QGroupBox:
    """A GroupBox styled as a card that keeps its natural height."""
    grp = QGroupBox()
    grp.setProperty("card", "true")
    grp.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
    if min_height:
        grp.setMinimumHeight(min_height)
    return grp


def pill(text: str, tone: str = "") -> QLabel:
    """A small status pill. tone: '', 'good', 'warn', 'bad'."""
    p = QLabel(text)
    p.setProperty("pill", "true")
    if tone:
        p.setProperty("tone", tone)
    p.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return p


def spacer() -> QWidget:
    s = QWidget()
    s.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return s
