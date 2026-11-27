"""Visual Chest Loot Popup showing real item PNG icons when clicking a chest on the 4K map."""

from __future__ import annotations

import json
from typing import Any, Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...config import ITEMS_DB_PATH, resource_path
from ...core.dino_esp import ChestEntry

_ITEMS_DB_BY_ID: dict[int, dict[str, Any]] = {}
_ITEMS_DB_BY_NAME: dict[str, dict[str, Any]] = {}
_ITEMS_DB_LOADED = False


def _ensure_items_db() -> None:
    global _ITEMS_DB_LOADED
    if _ITEMS_DB_LOADED:
        return
    _ITEMS_DB_LOADED = True
    if not ITEMS_DB_PATH.exists():
        return
    try:
        raw = json.loads(ITEMS_DB_PATH.read_text(encoding="utf-8"))
        for k, entry in raw.items():
            try:
                iid = int(entry.get("id", k))
                _ITEMS_DB_BY_ID[iid] = entry
            except (TypeError, ValueError):
                pass
            for field in ("name", "name_de"):
                val = str(entry.get(field, "")).strip().lower()
                if val:
                    _ITEMS_DB_BY_NAME[val] = entry
    except Exception:
        pass


def resolve_item_visual(item_id: int, raw_name: str) -> tuple[str, Optional[QPixmap]]:
    """Return (display_name, QPixmap or None) for a chest item."""
    _ensure_items_db()
    entry = _ITEMS_DB_BY_ID.get(item_id)
    if entry is None:
        key = raw_name.strip().lower()
        entry = _ITEMS_DB_BY_NAME.get(key)
        if entry is None:
            for k_name, e in _ITEMS_DB_BY_NAME.items():
                if key in k_name or k_name in key:
                    entry = e
                    break
    if entry is None:
        return raw_name, None

    disp = str(entry.get("name_de") or entry.get("name") or raw_name)
    icon_rel = str(entry.get("icon") or "")
    if icon_rel:
        p = resource_path(icon_rel)
        if p.exists():
            pm = QPixmap(str(p))
            if not pm.isNull():
                return disp, pm
    return disp, None


class ChestLootPopup(QFrame):
    """Floating dark popup card listing a clicked chest's items with official PNG icons."""

    def __init__(
        self,
        chest: ChestEntry,
        on_teleport: Callable[[float, float, str], None],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setFixedWidth(310)
        self.setStyleSheet(
            "ChestLootPopup { background-color: #141922; border: 1px solid #22D3EE; border-radius: 10px; }"
            "QLabel { color: #E5E7EB; font-family: 'Segoe UI', sans-serif; border: none; }"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        title = QLabel(f"📦 Ausrüstungs-Kiste  ({len(chest.items)})")
        title.setStyleSheet("color: #22D3EE; font-size: 13px; font-weight: 700;")
        hdr.addWidget(title, stretch=1)

        dist_lbl = QLabel(f"{int(round(chest.distance))} m")
        dist_lbl.setStyleSheet("color: #9CA3AF; font-size: 11px; font-weight: 600;")
        hdr.addWidget(dist_lbl)

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(22, 22)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background: transparent; color: #9CA3AF; border: none; font-weight: 700; }"
            "QPushButton:hover { color: #FFFFFF; }"
        )
        btn_close.clicked.connect(self.close)
        hdr.addWidget(btn_close)
        root.addLayout(hdr)

        # Scrollable item list with icons
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(260)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 2, 0)
        body_lay.setSpacing(6)

        entries = chest.item_entries if chest.item_entries else tuple((0, s, 1) for s in chest.items)
        for item_id, raw_name, qty in entries:
            disp_name, pixmap = resolve_item_visual(item_id, raw_name)
            row_frame = QFrame()
            row_frame.setStyleSheet(
                "QFrame { background-color: #1B2230; border: 1px solid #283244; border-radius: 6px; }"
            )
            r_lay = QHBoxLayout(row_frame)
            r_lay.setContentsMargins(6, 5, 8, 5)
            r_lay.setSpacing(8)

            icon_lbl = QLabel()
            icon_lbl.setFixedSize(40, 40)
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_lbl.setStyleSheet("background-color: #11161F; border-radius: 5px; border: none;")
            if pixmap is not None:
                icon_lbl.setPixmap(
                    pixmap.scaled(36, 36, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                )
            else:
                icon_lbl.setText("📦")
                icon_lbl.setStyleSheet("background-color: #11161F; border-radius: 5px; font-size: 16px; border: none;")
            r_lay.addWidget(icon_lbl)

            name_lbl = QLabel(disp_name)
            name_lbl.setWordWrap(True)
            name_lbl.setStyleSheet("color: #F3F4F6; font-size: 12px; font-weight: 600; border: none;")
            r_lay.addWidget(name_lbl, stretch=1)

            if qty > 1:
                qty_lbl = QLabel(f"×{qty}")
                qty_lbl.setStyleSheet(
                    "background-color: #16302A; color: #34D399; border: 1px solid #10B981; "
                    "border-radius: 8px; padding: 2px 7px; font-size: 11px; font-weight: 700;"
                )
                r_lay.addWidget(qty_lbl)

            body_lay.addWidget(row_frame)

        body_lay.addStretch(1)
        scroll.setWidget(body)
        root.addWidget(scroll)

        # Teleport button
        btn_tp = QPushButton("📍 Zur Kiste teleportieren")
        btn_tp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_tp.setStyleSheet(
            "QPushButton { background-color: #16302A; color: #34D399; border: 1px solid #10B981; "
            "border-radius: 6px; padding: 6px 10px; font-size: 12px; font-weight: 700; }"
            "QPushButton:hover { background-color: #1E4239; color: #FFFFFF; }"
        )
        btn_tp.clicked.connect(lambda: (on_teleport(chest.x, chest.z, f"Kiste ({len(chest.items)} Items)"), self.close()))
        root.addWidget(btn_tp)
