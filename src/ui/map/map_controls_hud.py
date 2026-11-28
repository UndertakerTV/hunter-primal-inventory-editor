"""
MapControlsHud: manages floating HUD panels for the MapView:
  1. ControlsPanel (Zoom, Fit, Fog toggles & reveal modes)
  2. SelectedCampCardPanel (Camp thumbnail, coordinates, and spawn point commit button)
"""
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..theme import (
    ACCENT,
    ACCENT_HOVER,
    ACCENT_INK,
    BG_ELEVATED,
    BORDER_SUBTLE,
    INK_MUTED,
    OK,
    OK_BORDER,
    OK_SOFT,
    RADIUS_CONTROL,
)

SPAWN_BTN_DEFAULT_STYLE = f"""
    QPushButton {{
        background-color: {ACCENT};
        color: {ACCENT_INK};
        border: 1px solid {ACCENT};
        border-radius: {RADIUS_CONTROL}px;
        padding: 7px 16px;
        font-size: 12px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: {ACCENT_HOVER};
        border-color: {ACCENT_HOVER};
    }}
    QPushButton:disabled {{
        background-color: {BG_ELEVATED};
        color: {INK_MUTED};
        border-color: {BORDER_SUBTLE};
    }}
"""

SPAWN_BTN_SUCCESS_STYLE = f"""
    QPushButton {{
        background-color: {OK_SOFT};
        color: {OK};
        border: 1px solid {OK_BORDER};
        border-radius: {RADIUS_CONTROL}px;
        padding: 7px 16px;
        font-size: 12px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: #203324;
        border-color: {OK};
    }}
"""


class MapControlsPanel(QFrame):
    """Floating HUD in the top right for zooming and Fog-of-War controls."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background-color: rgba(21, 25, 34, 0.90);
                border: 1px solid #2B3545;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #1D232F;
                color: #C8D4E2;
                border: 1px solid #313D50;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #262F3E;
                color: #FFFFFF;
                border-color: #4C5F7A;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)

        self.btn_zoom_in = QPushButton("➕")
        self.btn_zoom_in.setToolTip("Vergrößern")
        layout.addWidget(self.btn_zoom_in)

        self.btn_zoom_out = QPushButton("➖")
        self.btn_zoom_out.setToolTip("Verkleinern")
        layout.addWidget(self.btn_zoom_out)

        self.btn_fit_island = QPushButton("🏝 Insel")
        self.btn_fit_island.setToolTip("Auf Insel zentrieren und einpassen")
        layout.addWidget(self.btn_fit_island)

        self.btn_fit_map = QPushButton("⛶ Weltkarte")
        self.btn_fit_map.setToolTip("Gesamte 4096px Weltkarte anzeigen")
        layout.addWidget(self.btn_fit_map)

        self.btn_100 = QPushButton("1:1")
        self.btn_100.setToolTip("Originalgröße (100%)")
        layout.addWidget(self.btn_100)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.VLine)
        sep1.setStyleSheet("color: #313D50; margin-left: 3px; margin-right: 3px;")
        layout.addWidget(sep1)

        lbl_view_hud = QLabel("Ansicht:")
        lbl_view_hud.setStyleSheet("color: #8F9CAE; font-size: 11px; font-weight: bold; margin-right: 2px;")
        layout.addWidget(lbl_view_hud)

        self.btn_fog_toggle = QPushButton("[ 👁️ Nebel anzeigen ]")
        self.btn_fog_toggle.setToolTip("Schaltet die visuelle Nebel-Ebene ein oder aus (verändert nicht das Savegame).")
        layout.addWidget(self.btn_fog_toggle)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.VLine)
        sep2.setStyleSheet("color: #313D50; margin-left: 3px; margin-right: 3px;")
        layout.addWidget(sep2)

        lbl_save_hud = QLabel("Savegame:")
        lbl_save_hud.setStyleSheet("color: #8F9CAE; font-size: 11px; font-weight: bold; margin-right: 2px;")
        layout.addWidget(lbl_save_hud)

        self.btn_fog_island = QPushButton("🏝️ Insel (Organisch)")
        self.btn_fog_island.setToolTip("Deckt die Insel organisch entlang der Küstenlinie auf (Original-Ingame-Look).")
        layout.addWidget(self.btn_fog_island)

        self.btn_fog_box = QPushButton("⏹️ Block (64x64)")
        self.btn_fog_box.setToolTip("Deckt das maximale 64x64-Zentrumsraster auf.")
        layout.addWidget(self.btn_fog_box)

        self.btn_fog_reset = QPushButton("🌫️ Reset")
        self.btn_fog_reset.setToolTip("Setzt alle Bytes auf 0x00 (vollständiger Nebel).")
        layout.addWidget(self.btn_fog_reset)

        self.btn_fog_reveal = self.btn_fog_island

    def update_fog_toggle_style(self, fog_visible: bool):
        self.btn_fog_toggle.setText("[ 👁️ Nebel anzeigen ]")
        if fog_visible:
            self.btn_fog_toggle.setStyleSheet("""
                QPushButton {
                    background-color: #1E3A5F;
                    color: #FFFFFF;
                    border: 1px solid #3498DB;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 5px 10px;
                }
                QPushButton:hover {
                    background-color: #2980B9;
                    color: #FFFFFF;
                    border-color: #5DADE2;
                }
            """)
        else:
            self.btn_fog_toggle.setStyleSheet("""
                QPushButton {
                    background-color: #1D232F;
                    color: #8F9CAE;
                    border: 1px solid #313D50;
                    border-radius: 4px;
                    font-size: 11px;
                    padding: 5px 10px;
                }
                QPushButton:hover {
                    background-color: #263242;
                    color: #C8D4E2;
                    border-color: #4C5F7A;
                }
            """)

    def update_fog_buttons_style(self, active_mode: str, fog_visible: bool):
        self.update_fog_toggle_style(fog_visible)

        if active_mode == "island":
            self.btn_fog_island.setStyleSheet("""
                QPushButton {
                    background-color: #1A3828;
                    color: #2ECC71;
                    border: 2px solid #2ECC71;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 5px 10px;
                }
                QPushButton:hover { background-color: #244C36; color: #40E386; }
            """)
        else:
            self.btn_fog_island.setStyleSheet("""
                QPushButton {
                    background-color: #1D232F;
                    color: #8F9CAE;
                    border: 1px solid #313D50;
                    border-radius: 4px;
                    font-size: 11px;
                    padding: 5px 10px;
                }
                QPushButton:hover { background-color: #263242; color: #2ECC71; border-color: #2ECC71; }
            """)

        if active_mode in ("box", "block"):
            self.btn_fog_box.setStyleSheet("""
                QPushButton {
                    background-color: #383015;
                    color: #F1C40F;
                    border: 2px solid #F1C40F;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 5px 10px;
                }
                QPushButton:hover { background-color: #4B411C; color: #F7DC6F; }
            """)
        else:
            self.btn_fog_box.setStyleSheet("""
                QPushButton {
                    background-color: #1D232F;
                    color: #8F9CAE;
                    border: 1px solid #313D50;
                    border-radius: 4px;
                    font-size: 11px;
                    padding: 5px 10px;
                }
                QPushButton:hover { background-color: #263242; color: #F1C40F; border-color: #F1C40F; }
            """)

        if active_mode == "reset":
            self.btn_fog_reset.setStyleSheet("""
                QPushButton {
                    background-color: #381A1D;
                    color: #E74C3C;
                    border: 2px solid #E74C3C;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 5px 10px;
                }
                QPushButton:hover { background-color: #4D2327; color: #FF6B6B; }
            """)
        else:
            self.btn_fog_reset.setStyleSheet("""
                QPushButton {
                    background-color: #1D232F;
                    color: #8F9CAE;
                    border: 1px solid #313D50;
                    border-radius: 4px;
                    font-size: 11px;
                    padding: 5px 10px;
                }
                QPushButton:hover { background-color: #263242; color: #E74C3C; border-color: #E74C3C; }
            """)


class SelectedCampCardPanel(QFrame):
    """Bottom card panel displaying selected camp info and spawn button."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedHeight(64)
        self.setStyleSheet("""
            QFrame {
                background-color: #12161F;
                border-top: 1px solid #222B38;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(16)

        self.card_icon_lbl = QLabel()
        self.card_icon_lbl.setFixedSize(36, 36)
        self.card_icon_lbl.setStyleSheet("background-color: #1A212D; border: 1px solid #2B374A; border-radius: 4px;")
        layout.addWidget(self.card_icon_lbl)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        info_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.card_title_lbl = QLabel("Kein Lager ausgewählt")
        self.card_title_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #FFFFFF;")
        info_layout.addWidget(self.card_title_lbl)

        self.card_subtitle_lbl = QLabel("Klicke auf ein Lager-Icon auf der Karte, um es als Spawnpunkt festzulegen.")
        self.card_subtitle_lbl.setStyleSheet("font-size: 11px; color: #8F9CAE;")
        info_layout.addWidget(self.card_subtitle_lbl)
        layout.addLayout(info_layout, stretch=1)

        self.btn_set_spawn = QPushButton("📍  Als Spawnpunkt festlegen")
        self.btn_set_spawn.setEnabled(False)
        self.btn_set_spawn.setStyleSheet(SPAWN_BTN_DEFAULT_STYLE)
        layout.addWidget(self.btn_set_spawn)
