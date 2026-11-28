"""Transparent click-through 3D ESP overlay window for theHunter: Primal."""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QWidget

from ..core.dino_esp import (
    CHEST_COLOR_HEX,
    DEFAULT_OUTLINE_THICKNESS,
    ChestEntry,
    DinoEntry,
    DinoEspReader,
    DinoOutlineManager,
    EspFrame,
    find_game_client_rect,
    project_aabb_screen_rect,
    project_world_to_screen,
)
from ..core.trainer_memory import ProcessHandle
from .map.chest_loot_popup import resolve_item_visual


_UNSET = object()


class DinoEspOverlay(QWidget):
    """Frameless, topmost, click-through transparent window rendering 3D Dino ESP."""

    def __init__(self, get_proc: Callable[[], Optional[ProcessHandle]]) -> None:
        super().__init__(None)
        self._get_proc = get_proc
        self._reader = DinoEspReader()
        self._outlines = DinoOutlineManager()
        self._frame: Optional[EspFrame] = None
        self._max_distance: float = 500.0
        self._show_boxes: bool = True
        self._show_labels: bool = True
        self._show_outlines: bool = True
        self._outline_thickness: int = DEFAULT_OUTLINE_THICKNESS
        self._only_when_focused: bool = True
        self._hide_dead: bool = False
        self._only_special: bool = False
        self._show_chests: bool = False
        self._show_chest_contents: bool = True
        self._species_filters: Optional[set[str]] = None
        self._active: bool = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        self._item_font = QFont("Segoe UI", 7, QFont.Weight.Bold)
        self._hud_font = QFont("Segoe UI", 9, QFont.Weight.DemiBold)
        self._icon_cache: dict[tuple[int, str], Optional[QPixmap]] = {}

        self._timer = QTimer(self)
        self._timer.setInterval(16)  # ~60 FPS
        self._timer.timeout.connect(self._tick)

    def _get_cached_item_icon(self, item_id: int, raw_name: str) -> Optional[QPixmap]:
        key = (item_id, raw_name)
        if key not in self._icon_cache:
            _, pm = resolve_item_visual(item_id, raw_name)
            if pm is not None and not pm.isNull():
                self._icon_cache[key] = pm.scaled(
                    30, 30,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            else:
                self._icon_cache[key] = None
        return self._icon_cache[key]

    def set_options(
        self,
        *,
        max_distance: Optional[float] = None,
        show_boxes: Optional[bool] = None,
        show_labels: Optional[bool] = None,
        show_outlines: Optional[bool] = None,
        outline_thickness: Optional[int] = None,
        only_when_focused: Optional[bool] = None,
        hide_dead: Optional[bool] = None,
        only_special: Optional[bool] = None,
        show_chests: Optional[bool] = None,
        show_chest_contents: Optional[bool] = None,
        species_filters: object = _UNSET,
    ) -> None:
        if max_distance is not None:
            self._max_distance = float(max_distance)
        if show_boxes is not None:
            self._show_boxes = bool(show_boxes)
        if show_labels is not None:
            self._show_labels = bool(show_labels)
        if show_outlines is not None:
            new_val = bool(show_outlines)
            if self._show_outlines and not new_val:
                self._outlines.clear_all(self._get_proc())
            self._show_outlines = new_val
        if outline_thickness is not None:
            self._outline_thickness = max(1, min(50, int(outline_thickness)))
        if only_when_focused is not None:
            self._only_when_focused = bool(only_when_focused)
        if hide_dead is not None:
            self._hide_dead = bool(hide_dead)
        if only_special is not None:
            self._only_special = bool(only_special)
        if show_chests is not None:
            self._show_chests = bool(show_chests)
        if show_chest_contents is not None:
            self._show_chest_contents = bool(show_chest_contents)
        if species_filters is not _UNSET:
            self._species_filters = set(species_filters) if species_filters is not None else None  # type: ignore[arg-type]

    def start(self) -> None:
        self._active = True
        self._reader.clear_cache()
        if not self._timer.isActive():
            self._timer.start()
        self._tick()

    def stop(self) -> None:
        self._active = False
        self._timer.stop()
        self._outlines.clear_all(self._get_proc())
        self._frame = None
        self.hide()

    def _tick(self) -> None:
        if not self._active:
            return
        proc = self._get_proc()
        if proc is None or not proc.is_alive():
            self._outlines.clear_all(None)
            self._frame = None
            if self.isVisible():
                self.hide()
            return

        rect_info = find_game_client_rect(proc.pid)
        if rect_info is None:
            self._frame = None
            if self.isVisible():
                self.hide()
            return

        px, py, pw, ph, is_fg = rect_info
        if self._only_when_focused and not is_fg:
            if self.isVisible():
                self.hide()
            return

        dpr = max(1.0, self.devicePixelRatioF())
        lx = int(round(px / dpr))
        ly = int(round(py / dpr))
        lw = max(1, int(round(pw / dpr)))
        lh = max(1, int(round(ph / dpr)))

        if self.geometry().getRect() != (lx, ly, lw, lh):
            self.setGeometry(lx, ly, lw, lh)

        self._frame = self._reader.read_frame(
            proc,
            max_distance=self._max_distance,
            hide_dead=self._hide_dead,
            species_filters=self._species_filters,
            only_special=self._only_special,
            show_chests=self._show_chests,
        )
        if self._show_outlines and self._frame is not None:
            self._outlines.sync(proc, self._frame.dinos, thickness=self._outline_thickness)
        else:
            self._outlines.clear_all(proc)
        if not self.isVisible():
            self.show()
        self.update()

    def paintEvent(self, _event) -> None:
        if not self._active or self._frame is None:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        h = self.height()
        vp = self._frame.view_proj

        visible_count = 0
        p.setFont(self._font)
        fm = p.fontMetrics()

        # Draw farthest first, and always draw special/rare dinos on top of normal dinos
        sorted_dinos: list[DinoEntry] = sorted(
            self._frame.dinos, key=lambda d: (d.is_special, -d.distance)
        )

        for dino in sorted_dinos:
            col = QColor(dino.color_hex)

            if self._show_boxes:
                rect_coords = project_aabb_screen_rect(
                    dino.x,
                    dino.y,
                    dino.z,
                    dino.radius_xz,
                    dino.y_min,
                    dino.y_max,
                    vp,
                    w,
                    h,
                )
                if rect_coords is None:
                    continue
                left, top, right, bottom = rect_coords
                box_w = max(14.0, right - left)
                box_h = max(14.0, bottom - top)
                cx = (left + right) / 2.0
                box_rect = QRectF(cx - box_w / 2.0, top, box_w, box_h)

                # Subtle dark outer outline for readability on bright grass/sky
                p.setPen(QPen(QColor(0, 0, 0, 170), 3.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(box_rect)

                p.setPen(QPen(col, 2.5 if (dino.is_special and not dino.is_dead) else 1.5))
                p.drawRect(box_rect)

                sx = cx
                label_y = top - 5.0
            else:
                anchor_y = (dino.y + dino.y_max) if self._show_outlines else dino.y
                base_pt = project_world_to_screen(dino.x, anchor_y, dino.z, vp, w, h)
                if base_pt is None:
                    continue
                sx, sy = base_pt
                if not self._show_outlines:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(col)
                    p.drawEllipse(QRectF(sx - 3.5, sy - 3.5, 7.0, 7.0))
                label_y = sy - 8.0

            visible_count += 1

            if self._show_labels:
                prefix = "★ " if dino.is_special else ""
                gender_sym = " ♂" if dino.gender == 0 else " ♀"
                if dino.is_dead:
                    info_part = " [Tot]"
                else:
                    hp_txt = (
                        f"{dino.health / 1000.0:.0f}k HP"
                        if dino.health >= 10000.0
                        else f"{int(round(dino.health))} HP"
                    )
                    sp_tag = " [Spezial]" if dino.is_special else ""
                    info_part = f"{sp_tag} | {hp_txt}"
                label = f"{prefix}{dino.display_name}{gender_sym}{info_part} [{int(round(dino.distance))}m]"
                tw = fm.horizontalAdvance(label) + 10
                th = fm.height() + 4
                pill = QRectF(sx - tw / 2.0, label_y - th, tw, th)

                p.setPen(QPen(col, 1.5 if dino.is_special else 1.0))
                p.setBrush(QColor(15, 19, 26, 200 if dino.is_special else 185))
                p.drawRoundedRect(pill, 4.0, 4.0)

                p.setPen(QColor("#FDE68A") if (dino.is_special and not dino.is_dead) else QColor("#F9FAFB"))
                p.drawText(pill, Qt.AlignmentFlag.AlignCenter, label)

        # Draw loot crates (chests) and optionally their live item contents
        visible_chests = 0
        if self._show_chests and self._frame.chests:
            chest_col = QColor(CHEST_COLOR_HEX)
            p.setFont(self._item_font)
            item_fm = p.fontMetrics()
            sorted_chests: list[ChestEntry] = sorted(
                self._frame.chests, key=lambda c: -c.distance
            )
            for chest in sorted_chests:
                if self._show_boxes:
                    rect_coords = project_aabb_screen_rect(
                        chest.x, chest.y, chest.z, 0.7, 0.0, 0.9, vp, w, h
                    )
                    if rect_coords is None:
                        continue
                    left, top, right, bottom = rect_coords
                    box_w = max(12.0, right - left)
                    box_h = max(12.0, bottom - top)
                    cx = (left + right) / 2.0
                    box_rect = QRectF(cx - box_w / 2.0, top, box_w, box_h)

                    p.setPen(QPen(QColor(0, 0, 0, 170), 3.0))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.drawRect(box_rect)

                    p.setPen(QPen(chest_col, 1.8))
                    p.drawRect(box_rect)

                    sx = cx
                    label_y = top - 5.0
                else:
                    base_pt = project_world_to_screen(chest.x, chest.y, chest.z, vp, w, h)
                    if base_pt is None:
                        continue
                    sx, sy = base_pt
                    p.setPen(QPen(QColor(0, 0, 0, 180), 1.5))
                    p.setBrush(chest_col)
                    p.drawRect(QRectF(sx - 4.0, sy - 4.0, 8.0, 8.0))
                    label_y = sy - 10.0

                visible_chests += 1

                p.setFont(self._font)
                entries = (
                    chest.item_entries
                    if getattr(chest, "item_entries", None)
                    else tuple((0, s, 1) for s in chest.items)
                )
                header = f"Kiste ({len(entries)}) [{int(round(chest.distance))}m]"
                if self._show_chest_contents and entries:
                    shown = entries[:8]
                    tile_sz = 34
                    gap = 4
                    pad = 6
                    cols = min(4, len(shown))
                    rows = (len(shown) + cols - 1) // cols
                    grid_w = cols * tile_sz + (cols - 1) * gap
                    grid_h = rows * tile_sz + (rows - 1) * gap
                    header_w = fm.horizontalAdvance(header)
                    header_h = fm.height() + 4
                    card_w = max(header_w, grid_w) + pad * 2
                    card_h = header_h + 4 + grid_h + pad
                    card_rect = QRectF(sx - card_w / 2.0, label_y - card_h, card_w, card_h)

                    p.setPen(QPen(chest_col, 1.2))
                    p.setBrush(QColor(17, 19, 21, 220))
                    p.drawRoundedRect(card_rect, 5.0, 5.0)

                    p.setPen(QColor("#A5F3FC"))
                    header_rect = QRectF(card_rect.left() + pad, card_rect.top() + 2, card_w - pad * 2, header_h)
                    p.drawText(header_rect, Qt.AlignmentFlag.AlignCenter, header)

                    p.setPen(QPen(QColor(91, 164, 164, 100), 1.0))
                    sep_y = card_rect.top() + header_h + 1
                    p.drawLine(int(card_rect.left() + 5), int(sep_y), int(card_rect.right() - 5), int(sep_y))

                    start_x = card_rect.left() + (card_w - grid_w) / 2.0
                    start_y = sep_y + 4
                    p.setFont(self._item_font)
                    for idx, (iid, raw_name, qty) in enumerate(shown):
                        r = idx // cols
                        c = idx % cols
                        tx = start_x + c * (tile_sz + gap)
                        ty = start_y + r * (tile_sz + gap)
                        tile_rect = QRectF(tx, ty, tile_sz, tile_sz)

                        p.setPen(QPen(QColor(47, 53, 60, 220), 1.0))
                        p.setBrush(QColor(24, 27, 30, 235))
                        p.drawRoundedRect(tile_rect, 4.0, 4.0)

                        pm = self._get_cached_item_icon(iid, raw_name)
                        if pm is not None:
                            px_x = tx + (tile_sz - pm.width()) / 2.0
                            px_y = ty + (tile_sz - pm.height()) / 2.0
                            p.drawPixmap(int(round(px_x)), int(round(px_y)), pm)
                        else:
                            short_txt = raw_name[:5]
                            p.setPen(QColor("#A6B0BA"))
                            p.drawText(tile_rect, Qt.AlignmentFlag.AlignCenter, short_txt)

                        if qty > 1:
                            q_txt = f"×{qty}"
                            qw = item_fm.horizontalAdvance(q_txt) + 5
                            qh = item_fm.height() + 1
                            q_rect = QRectF(tile_rect.right() - qw - 1, tile_rect.bottom() - qh - 1, qw, qh)
                            p.setPen(Qt.PenStyle.NoPen)
                            p.setBrush(QColor(17, 19, 21, 225))
                            p.drawRoundedRect(q_rect, 2.0, 2.0)
                            p.setPen(QColor("#DFA03A"))
                            p.drawText(q_rect, Qt.AlignmentFlag.AlignCenter, q_txt)
                else:
                    tw = fm.horizontalAdvance(header) + 10
                    th = fm.height() + 4
                    pill = QRectF(sx - tw / 2.0, label_y - th, tw, th)
                    p.setPen(QPen(chest_col, 1.2))
                    p.setBrush(QColor(17, 19, 21, 210))
                    p.drawRoundedRect(pill, 4.0, 4.0)
                    p.setPen(QColor("#A5F3FC"))
                    p.drawText(pill, Qt.AlignmentFlag.AlignCenter, header)

        # Compact HUD badge in top-left corner
        p.setFont(self._hud_font)
        hud_fm = p.fontMetrics()
        range_txt = "Alle" if self._max_distance <= 0 else f"{int(self._max_distance)}m"
        chest_hud = f" | Kisten: {visible_chests}/{len(self._frame.chests)}" if self._show_chests else ""
        hud_text = (
            f"Dino-ESP | Aktiv: {len(self._frame.dinos)} | "
            f"Sichtbar: {visible_count}{chest_hud} | Max: {range_txt}"
        )
        hw = hud_fm.horizontalAdvance(hud_text) + 16
        hh = hud_fm.height() + 8
        hud_rect = QRectF(14, 14, hw, hh)
        p.setPen(QPen(QColor("#5BA4A4"), 1.0))
        p.setBrush(QColor(17, 19, 21, 210))
        p.drawRoundedRect(hud_rect, 5.0, 5.0)
        p.setPen(QColor("#EAECEF"))
        p.drawText(hud_rect, Qt.AlignmentFlag.AlignCenter, hud_text)
        p.end()
