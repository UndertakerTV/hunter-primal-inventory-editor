"""
CanvasRenderer: specialized drawing and painting routines for CanvasScene.
Renders tactical panel frames, mannequins, pointer indicator ticks, and scrollbars.
"""
from typing import Dict, List, Optional, Tuple
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPixmap

from ..core.item import InventoryItem


def draw_tab_button(painter: QPainter, rect: QRectF, text: str, is_active: bool):
    """Draw Console-styled tab switcher button on canvas (Field Amber active)."""
    if is_active:
        painter.setBrush(QBrush(QColor("#DFA03A")))
        painter.setPen(QPen(QColor("#DFA03A"), 1.0))
    else:
        painter.setBrush(QBrush(QColor("#212529")))
        painter.setPen(QPen(QColor("#2F353C"), 1.0))

    painter.drawRoundedRect(rect, 4, 4)
    painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
    painter.setPen(QColor("#14120E") if is_active else QColor("#A6B0BA"))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


def draw_ground_panel(
    painter: QPainter,
    panel_ground_rect: QRectF,
    drop_ground_rect: QRectF,
    hovered_ground: bool,
    ground_pix: Optional[QPixmap]
):
    """Draw left-hand ground panel and drop deletion area."""
    # Outer Panel
    painter.setBrush(QBrush(QColor(21, 24, 30, 240)))
    painter.setPen(QPen(QColor(37, 43, 53), 1.5))
    painter.drawRoundedRect(panel_ground_rect, 6, 6)

    # Title
    painter.setPen(QPen(QColor(200, 210, 225)))
    painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
    painter.drawText(QRectF(40, 34, 200, 22), Qt.AlignmentFlag.AlignLeft, "BODEN / ABLEGEN")

    # Drop Area
    if hovered_ground:
        painter.setBrush(QBrush(QColor(231, 76, 60, 45)))
        painter.setPen(QPen(QColor(231, 76, 60, 240), 2.0, Qt.PenStyle.DashLine))
    else:
        painter.setBrush(QBrush(QColor(17, 20, 25, 200)))
        painter.setPen(QPen(QColor(45, 52, 64), 1.5, Qt.PenStyle.DashLine))

    painter.drawRoundedRect(drop_ground_rect, 6, 6)

    cx = drop_ground_rect.center().x()
    cy = drop_ground_rect.center().y()

    # Ground icon
    if ground_pix and not ground_pix.isNull():
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        gw = float(ground_pix.width())
        gh = float(ground_pix.height())
        gx = cx - gw / 2.0
        gy = cy - gh / 2.0 - 25.0
        painter.drawPixmap(int(gx), int(gy), ground_pix)
        painter.restore()

    # Delete Trash Icon outline
    if hovered_ground:
        painter.setPen(QPen(QColor(231, 76, 60, 220), 2))
        painter.setBrush(QBrush(QColor(231, 76, 60, 40)))
        painter.drawRoundedRect(QRectF(cx - 22, cy - 25, 44, 46), 4, 4)
        painter.drawLine(int(cx - 28), int(cy - 25), int(cx + 28), int(cy - 25))
        painter.drawLine(int(cx - 10), int(cy - 30), int(cx + 10), int(cy - 30))
        painter.drawLine(int(cx - 8), int(cy - 16), int(cx - 8), int(cy + 12))
        painter.drawLine(int(cx), int(cy - 16), int(cx), int(cy + 12))
        painter.drawLine(int(cx + 8), int(cy - 16), int(cx + 8), int(cy + 12))

    # Text prompt
    painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
    painter.setPen(QColor(231, 76, 60) if hovered_ground else QColor(100, 112, 128))
    hint_rect = QRectF(drop_ground_rect.x() + 10, cy + 32, drop_ground_rect.width() - 20, 40)
    painter.drawText(
        hint_rect,
        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
        "Item hier ablegen,\num es aus dem Inventar zu entfernen"
    )


def draw_equipment_panel(
    painter: QPainter,
    panel_equip_rect: QRectF,
    active_tab: str,
    tab_btn_equip: QRectF,
    tab_btn_cloth: QRectF,
    btn_outfit_rect: QRectF,
    doll_pix: Optional[QPixmap],
    active_clothing_set: Optional[str],
    gender: str = "female"
):
    """Draw upper equipment panel with tabs, mannequins, and indicator lines."""
    painter.setBrush(QBrush(QColor(21, 24, 30, 240)))
    painter.setPen(QPen(QColor(37, 43, 53), 1.5))
    painter.drawRoundedRect(panel_equip_rect, 6, 6)

    painter.setPen(QPen(QColor(200, 210, 225)))
    painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
    painter.drawText(QRectF(320, 34, 200, 22), Qt.AlignmentFlag.AlignLeft, "AUSSTATTUNG")

    draw_tab_button(painter, tab_btn_equip, "AUSRÜSTUNG", active_tab == "equipment")
    draw_tab_button(painter, tab_btn_cloth, "KLEIDUNG", active_tab == "clothing")

    if active_tab == "equipment":
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor(110, 122, 138))
        painter.drawText(QRectF(320, 72, 208, 16), Qt.AlignmentFlag.AlignLeft, "WAFFEN")
        painter.drawText(QRectF(540, 72, 78, 16), Qt.AlignmentFlag.AlignCenter, "MUNITION")
        painter.drawText(QRectF(630, 72, 78, 16), Qt.AlignmentFlag.AlignCenter, "SCOPE")
        painter.drawText(QRectF(732, 72, 166, 16), Qt.AlignmentFlag.AlignLeft, "SCHNELLZUGRIFF / TOOLS")
    else:
        if doll_pix and not doll_pix.isNull():
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.setOpacity(0.55)
            dw = float(doll_pix.width())
            dx = 680.0 - dw / 2.0
            dy = 50.0
            painter.drawPixmap(int(dx), int(dy), doll_pix)
            painter.restore()

        # Indicator lines
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        line_pen = QPen(QColor(230, 235, 245, 115), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap)
        painter.setPen(line_pen)

        if gender == "male":
            painter.drawLine(623, 58, 645, 58)      # Slot 24 (Brille)
            painter.drawLine(555, 155, 606, 141)    # Slot 18 (Oberteil)
            painter.drawLine(585, 257, 630, 257)    # Slot 19 (Hose)
            painter.drawLine(745, 63, 706, 53)      # Slot 21 (Hut)
            painter.drawLine(736, 188, 784, 188)    # Slot 22 (Handschuhe)
            painter.drawLine(750, 302, 769, 302)    # Slot 20 (Schuhe)
        else:
            painter.drawLine(623, 58, 645, 58)      # Slot 24 (Brille)
            painter.drawLine(555, 155, 606, 141)    # Slot 18 (Oberteil)
            painter.drawLine(585, 257, 630, 257)    # Slot 19 (Hose)
            painter.drawLine(745, 63, 709, 53)      # Slot 21 (Hut)
            painter.drawLine(739, 188, 784, 188)    # Slot 22 (Handschuhe)
            painter.drawLine(754, 302, 769, 302)    # Slot 20 (Schuhe)
        painter.restore()

        # Outfit Box (Console Basalt + Field Amber, no emoji, no blue)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        outfit_box = QRectF(320, 60, 126, 60)
        painter.setBrush(QBrush(QColor("#181B1E")))
        painter.setPen(QPen(QColor("#2F353C"), 1))
        painter.drawRoundedRect(outfit_box, 4, 4)

        painter.setBrush(QBrush(QColor("#292216")))
        painter.setPen(QPen(QColor("#DFA03A"), 1))
        painter.drawRoundedRect(btn_outfit_rect, 3, 3)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        painter.setPen(QColor("#DFA03A"))
        painter.drawText(btn_outfit_rect, Qt.AlignmentFlag.AlignCenter, "Outfit wählen ▾")

        if active_clothing_set:
            set_label = f"✓ {active_clothing_set}"
            color = QColor("#DFA03A")
        else:
            set_label = "Individuell"
            color = QColor("#6E7882")

        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(color)
        painter.drawText(QRectF(326, 94, 114, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, set_label)
        painter.restore()


def draw_backpack_panel(
    painter: QPainter,
    panel_backpack_rect: QRectF,
    active_filter: str,
    filter_rects: Dict[str, QRectF],
    viewport_rect: QRectF,
    scrollbar_track_rect: QRectF,
    scrollbar_thumb_rect: QRectF,
    max_scroll_y: float,
    is_dragging_scrollbar: bool,
    scroll_y: float,
    placements: List[Tuple[InventoryItem, int, int, int]],
    total_count: int,
    filtered_count: int
):
    """Draw backpack panel container, category filter bar, grid placeholders, and scrollbar."""
    painter.setBrush(QBrush(QColor(21, 24, 30, 240)))
    painter.setPen(QPen(QColor(37, 43, 53), 1.5))
    painter.drawRoundedRect(panel_backpack_rect, 6, 6)

    painter.setPen(QPen(QColor(200, 210, 225)))
    painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
    painter.drawText(QRectF(320, 377, 100, 20), Qt.AlignmentFlag.AlignLeft, "RUCKSACK")

    filter_labels = {
        "all": "Alle",
        "weapon": "Waffen",
        "ammo": "Munition",
        "scope": "Scopes",
        "clothing": "Kleidung",
        "equipment": "Tools"
    }
    for key, r in filter_rects.items():
        is_active = (active_filter == key)
        if is_active:
            painter.setBrush(QBrush(QColor("#292216")))
            painter.setPen(QPen(QColor("#DFA03A"), 1.2))
            text_color = QColor("#DFA03A")
        else:
            painter.setBrush(QBrush(QColor("#212529")))
            painter.setPen(QPen(QColor("#2F353C"), 1))
            text_color = QColor("#A6B0BA")

        painter.drawRoundedRect(r, 2, 2)
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold if is_active else QFont.Weight.Normal))
        painter.setPen(text_color)
        painter.drawText(r, Qt.AlignmentFlag.AlignCenter, filter_labels[key])

    painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
    painter.setPen(QColor(180, 192, 205))
    if active_filter == "all":
        count_text = f"{filtered_count} Gegenstände"
    else:
        cat_name = filter_labels.get(active_filter, "")
        count_text = f"{filtered_count} {cat_name} ({total_count})"
    painter.drawText(QRectF(750, 375, 286, 20), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, count_text)

    # Grid background box
    grid_bg_rect = QRectF(312, 408, 736, 242)
    painter.setBrush(QBrush(QColor(16, 19, 24, 180)))
    painter.setPen(QPen(QColor(32, 38, 48), 1))
    painter.drawRoundedRect(grid_bg_rect, 4, 4)

    # Placeholders
    painter.save()
    painter.setClipRect(viewport_rect)
    tile_w, tile_h = 66, 64
    gap_x, gap_y = 5, 6
    start_x, start_y = 320, 414
    cols = 10
    max_row = max((row for _, row, _, _ in placements), default=-1) + 1
    display_rows = max(3, max_row)

    painter.setPen(QPen(QColor(28, 34, 44, 160), 1, Qt.PenStyle.DotLine))
    painter.setBrush(QBrush(QColor(18, 22, 28, 90)))
    vp_top = viewport_rect.top()
    vp_bottom = viewport_rect.bottom()

    for r in range(display_rows):
        y = start_y + r * (tile_h + gap_y) - scroll_y
        if y + tile_h < vp_top or y > vp_bottom:
            continue
        for c in range(cols):
            x = start_x + c * (tile_w + gap_x)
            painter.drawRoundedRect(QRectF(x, y, tile_w, tile_h), 3, 3)
    painter.restore()

    # Scrollbar
    painter.setBrush(QBrush(QColor(14, 17, 22, 220)))
    painter.setPen(QPen(QColor(32, 38, 48), 1))
    painter.drawRoundedRect(scrollbar_track_rect, 4, 4)

    if max_scroll_y > 0 and scrollbar_thumb_rect.isValid():
        thumb_color = QColor("#DFA03A") if is_dragging_scrollbar else QColor("#2F353C")
        thumb_pen = QColor("#EBB14E") if is_dragging_scrollbar else QColor("#454D57")
        painter.setBrush(QBrush(thumb_color))
        painter.setPen(QPen(thumb_pen, 1))
        painter.drawRoundedRect(scrollbar_thumb_rect, 4, 4)
