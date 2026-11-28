"""Visual Dino Info Popup showing the 3D-rendered variant preview image on Map left-click."""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...core.dino_esp import DinoEntry
from ...theme import (
    ACCENT,
    ACCENT_BORDER,
    ACCENT_SOFT,
    BG_INPUT,
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_STRONG,
    FONT_MONO,
    FONT_UI,
    INK_MUTED,
    INK_PRIMARY,
    INK_SECONDARY,
    RADIUS_CONTROL,
    RADIUS_PANEL,
    button_primary_qss,
    button_secondary_qss,
)
from ..dino_skin_picker import PREVIEW_DIR, find_skin_spec, get_skins_for_species


class DinoInfoPopup(QFrame):
    """Floating Console popup showing a clicked live dino's 3D variant preview, stats, and teleport button."""

    def __init__(
        self,
        dino: DinoEntry,
        on_teleport: Callable[[float, float, str], None],
        on_change_skin: Optional[Callable[[DinoEntry], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setFixedWidth(296)

        skin = find_skin_spec(dino.species_key, dino.variation, dino.gender)
        if skin is None:
            fallback_list = get_skins_for_species(dino.species_key)
            skin = fallback_list[0] if fallback_list else None

        border_col = ACCENT if dino.is_special else BORDER_STRONG
        self.setObjectName("DinoInfoPopup")
        self.setStyleSheet(
            f"QFrame#DinoInfoPopup {{"
            f"  background-color: {BG_SURFACE};"
            f"  border: 1px solid {border_col};"
            f"  border-radius: {RADIUS_PANEL}px;"
            f"}}"
            f"QLabel {{ color: {INK_PRIMARY}; font-family: {FONT_UI}; border: none; background: transparent; }}"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 12)
        root.setSpacing(8)

        # 1. Header: Species name + Distance + Close
        hdr = QHBoxLayout()
        hdr.setSpacing(6)

        title = QLabel(dino.display_name)
        title.setStyleSheet(f"color: {ACCENT if dino.is_special else INK_PRIMARY}; font-size: 13px; font-weight: 600;")
        hdr.addWidget(title)

        if skin is not None:
            badge_bg = ACCENT_SOFT if dino.is_special else BG_INPUT
            badge_fg = ACCENT if dino.is_special else INK_SECONDARY
            badge_bd = ACCENT_BORDER if dino.is_special else BORDER_DEFAULT
            variant_pill = QLabel(skin.title)
            variant_pill.setStyleSheet(
                f"background-color: {badge_bg}; color: {badge_fg}; border: 1px solid {badge_bd};"
                f"border-radius: 3px; padding: 1px 6px; font-size: 10px; font-weight: 600;"
            )
            hdr.addWidget(variant_pill)

        hdr.addStretch(1)

        dist_lbl = QLabel(f"{int(round(dino.distance))} m")
        dist_lbl.setStyleSheet(f"color: {INK_MUTED}; font-family: {FONT_MONO}; font-size: 11px;")
        hdr.addWidget(dist_lbl)

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(20, 20)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {INK_MUTED}; border: none; font-weight: 600; }}"
            f"QPushButton:hover {{ color: {INK_PRIMARY}; }}"
        )
        btn_close.clicked.connect(self.close)
        hdr.addWidget(btn_close)
        root.addLayout(hdr)

        # 2. Prominent 3D Variant Preview Image
        img_frame = QFrame()
        img_frame.setFixedHeight(156)
        img_frame.setStyleSheet(
            f"QFrame {{ background-color: {BG_INPUT}; border: 1px solid {BORDER_DEFAULT}; border-radius: {RADIUS_CONTROL}px; }}"
        )
        img_lay = QVBoxLayout(img_frame)
        img_lay.setContentsMargins(4, 4, 4, 4)
        img_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if skin is not None:
            preview_path = PREVIEW_DIR / f"{skin.model_id}.png"
            if preview_path.exists():
                pm = QPixmap(str(preview_path))
                if not pm.isNull():
                    img_lbl.setPixmap(
                        pm.scaled(262, 146, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    )
        img_lay.addWidget(img_lbl)
        root.addWidget(img_frame)

        # 3. Compact Tabular Meta Line
        gender_txt = "♂ Männlich" if dino.gender == 0 else "♀ Weiblich"
        hp_txt = (
            "Tot"
            if dino.is_dead
            else (f"{dino.health / 1000.0:.0f}k HP" if dino.health >= 10000.0 else f"{int(round(dino.health))} HP")
        )
        meta_lbl = QLabel(f"{gender_txt}  ·  {hp_txt}  ·  Var {dino.variation}")
        meta_lbl.setStyleSheet(f"color: {INK_SECONDARY}; font-family: {FONT_MONO}; font-size: 11px;")
        meta_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(meta_lbl)

        # 4. Actions: Primary Teleport + Secondary Skin Picker
        act_row = QHBoxLayout()
        act_row.setSpacing(6)

        btn_tp = QPushButton("Zum Dino teleportieren")
        btn_tp.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_tp.setStyleSheet(button_primary_qss(padding="6px 12px", font_size=11))
        btn_tp.clicked.connect(
            lambda: (
                self.close(),
                on_teleport(dino.x, dino.z, f"{dino.display_name} ({int(round(dino.distance))}m)"),
            )
        )
        act_row.addWidget(btn_tp, stretch=1)

        if on_change_skin is not None:
            btn_skin = QPushButton("Skin…")
            btn_skin.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_skin.setToolTip("Aussehen / Variante dieses Dinos ändern")
            btn_skin.setStyleSheet(button_secondary_qss(padding="6px 10px", font_size=11))
            btn_skin.clicked.connect(lambda: (self.close(), on_change_skin(dino)))
            act_row.addWidget(btn_skin)

        root.addLayout(act_row)
