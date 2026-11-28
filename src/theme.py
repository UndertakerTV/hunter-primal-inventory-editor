"""
Central Design System & Token Registry for theHunter: Primal Savegame & Live Editor.

Hallmark · shape: app screen · genre: modern-minimal · theme: console (basalt-amber) · v2.0.0
Every color, border, radius, and font across the application is defined here.
No literal hex colors should be scattered across individual views.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Color Tokens — Stepped Basalt-Anthrazit + Field Amber + Tactical Teal
# ---------------------------------------------------------------------------
BG_GROUND = "#111315"       # Deepest basalt window & canvas ground
BG_SURFACE = "#181B1E"      # Hairline-divided panels, toolbars, cards
BG_ELEVATED = "#212529"     # Hover surfaces, raised controls, active rows
BG_INPUT = "#14171A"        # Recessed inputs, spinboxes, search bars

BORDER_SUBTLE = "#24292F"   # Internal 1px dividers between rows
BORDER_DEFAULT = "#2F353C"  # Standard 1px panel and control borders
BORDER_STRONG = "#454D57"   # Hover borders and emphasized hairlines

INK_PRIMARY = "#EAECEF"     # Main readable copy & headings
INK_SECONDARY = "#A6B0BA"   # Descriptions, secondary labels
INK_MUTED = "#6E7882"       # Captions, units, disabled text

# Primary Accent: Field Amber (person, selection, primary action)
ACCENT = "#DFA03A"
ACCENT_HOVER = "#EBB14E"
ACCENT_INK = "#14120E"
ACCENT_SOFT = "#292216"
ACCENT_BORDER = "#7A5820"

# Instrument Accent: Tactical Teal (live game telemetry, active cheats, radar)
LIVE = "#5BA4A4"
LIVE_HOVER = "#72BABA"
LIVE_SOFT = "#172627"
LIVE_BORDER = "#2F5E5E"

# Semantic Status (strictly for status / confirmation / destructive actions)
OK = "#6CA672"
OK_SOFT = "#19261C"
OK_BORDER = "#355C3B"

DANGER = "#C95454"
DANGER_HOVER = "#DC6B6B"
DANGER_SOFT = "#281819"
DANGER_BORDER = "#5E2A2B"

# Typography
FONT_UI = '"Segoe UI", sans-serif'
FONT_MONO = '"Consolas", "Cascadia Mono", monospace'

# Radii
RADIUS_PANEL = 6
RADIUS_CONTROL = 4


# ---------------------------------------------------------------------------
# Reusable Stylesheet Builders
# ---------------------------------------------------------------------------
def build_main_stylesheet() -> str:
    """Application-wide QMainWindow stylesheet built exclusively from theme tokens."""
    return f"""
QMainWindow {{
    background-color: {BG_GROUND};
    color: {INK_PRIMARY};
    font-family: {FONT_UI};
}}
QMenuBar {{
    background-color: {BG_GROUND};
    color: {INK_SECONDARY};
    border-bottom: 1px solid {BORDER_SUBTLE};
    font-family: {FONT_UI};
    font-size: 12px;
    padding: 2px 6px;
}}
QMenuBar::item {{
    padding: 4px 10px;
    border-radius: {RADIUS_CONTROL}px;
}}
QMenuBar::item:selected {{
    background-color: {BG_ELEVATED};
    color: {INK_PRIMARY};
}}
QMenu {{
    background-color: {BG_SURFACE};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    padding: 4px;
}}
QMenu::item {{
    padding: 5px 20px 5px 12px;
    border-radius: 3px;
}}
QMenu::item:selected {{
    background-color: {BG_ELEVATED};
    color: {ACCENT};
}}
QMenu::separator {{
    height: 1px;
    background: {BORDER_SUBTLE};
    margin: 4px 6px;
}}
QStatusBar {{
    background-color: {BG_GROUND};
    color: {INK_MUTED};
    border-top: 1px solid {BORDER_SUBTLE};
    font-family: {FONT_UI};
    font-size: 11px;
    padding: 2px 8px;
}}
QLabel {{
    color: {INK_PRIMARY};
    font-family: {FONT_UI};
}}
QSpinBox, QDoubleSpinBox {{
    background-color: {BG_INPUT};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 4px 8px;
    font-family: {FONT_MONO};
    font-size: 12px;
    selection-background-color: {ACCENT};
    selection-color: {ACCENT_INK};
}}
QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {ACCENT};
}}
QLineEdit {{
    background-color: {BG_INPUT};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 5px 8px;
    font-family: {FONT_UI};
    font-size: 12px;
    selection-background-color: {ACCENT};
    selection-color: {ACCENT_INK};
}}
QLineEdit:focus {{
    border-color: {ACCENT};
}}
QComboBox {{
    background-color: {BG_INPUT};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 4px 8px;
    font-family: {FONT_UI};
    font-size: 12px;
}}
QComboBox:focus {{
    border-color: {ACCENT};
}}
QComboBox QAbstractItemView {{
    background-color: {BG_SURFACE};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    selection-background-color: {BG_ELEVATED};
    selection-color: {ACCENT};
}}
QPushButton {{
    background-color: {BG_ELEVATED};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 5px 12px;
    font-family: {FONT_UI};
    font-size: 12px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: #2A2F35;
    border-color: {BORDER_STRONG};
}}
QPushButton:pressed {{
    background-color: {BG_INPUT};
}}
QPushButton:disabled {{
    background-color: {BG_SURFACE};
    color: {INK_MUTED};
    border-color: {BORDER_SUBTLE};
}}
QCheckBox {{
    color: {INK_PRIMARY};
    font-family: {FONT_UI};
    font-size: 12px;
    spacing: 6px;
}}
QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border-radius: 3px;
    border: 1px solid {BORDER_STRONG};
    background-color: {BG_INPUT};
}}
QCheckBox::indicator:hover {{
    border-color: {ACCENT};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT};
    border-color: {ACCENT};
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: {BORDER_DEFAULT};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {LIVE};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {INK_PRIMARY};
    border: 2px solid {LIVE};
    width: 12px;
    height: 12px;
    margin: -5px 0;
    border-radius: 7px;
}}
QScrollBar:vertical {{
    background: {BG_GROUND};
    width: 8px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER_DEFAULT};
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {BORDER_STRONG};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QToolTip {{
    background-color: {BG_SURFACE};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_STRONG};
    padding: 5px 8px;
    font-family: {FONT_UI};
    font-size: 11px;
}}
"""


def build_dialog_stylesheet() -> str:
    """Stylesheet for QMessageBox, QDialog, and QInputDialog."""
    return f"""
QMessageBox, QDialog {{
    background-color: {BG_GROUND};
    color: {INK_PRIMARY};
    font-family: {FONT_UI};
}}
QMessageBox QLabel, QDialog QLabel {{
    color: {INK_PRIMARY};
}}
QMessageBox QPushButton, QDialog QPushButton {{
    background-color: {BG_ELEVATED};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 6px 16px;
    min-width: 72px;
    font-weight: 500;
}}
QMessageBox QPushButton:hover, QDialog QPushButton:hover {{
    background-color: #2A2F35;
    border-color: {BORDER_STRONG};
}}
QMessageBox QPushButton:pressed, QDialog QPushButton:pressed {{
    background-color: {BG_INPUT};
}}
QMessageBox QPushButton:focus, QDialog QPushButton:focus {{
    border: 1px solid {ACCENT};
}}
QDialog QLineEdit, QInputDialog QLineEdit {{
    background-color: {BG_INPUT};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 5px 8px;
    selection-background-color: {ACCENT};
    selection-color: {ACCENT_INK};
}}
QDialog QLineEdit:focus, QInputDialog QLineEdit:focus {{
    border: 1px solid {ACCENT};
}}
QDialog QComboBox, QInputDialog QComboBox {{
    background-color: {BG_INPUT};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 5px 8px;
}}
QDialog QComboBox:focus, QInputDialog QComboBox:focus {{
    border: 1px solid {ACCENT};
}}
QDialog QComboBox QAbstractItemView, QInputDialog QComboBox QAbstractItemView {{
    background-color: {BG_SURFACE};
    color: {INK_PRIMARY};
    selection-background-color: {BG_ELEVATED};
    selection-color: {ACCENT};
    border: 1px solid {BORDER_DEFAULT};
}}
QDialog QSpinBox, QInputDialog QSpinBox,
QDialog QDoubleSpinBox, QInputDialog QDoubleSpinBox {{
    background-color: {BG_INPUT};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: 4px 6px;
    font-family: {FONT_MONO};
}}
QDialog QSpinBox:focus, QInputDialog QSpinBox:focus,
QDialog QDoubleSpinBox:focus, QInputDialog QDoubleSpinBox:focus {{
    border: 1px solid {ACCENT};
}}
"""


def button_primary_qss(padding: str = "6px 14px", font_size: int = 12) -> str:
    """Filled Field Amber primary action button."""
    return f"""
QPushButton {{
    background-color: {ACCENT};
    color: {ACCENT_INK};
    border: 1px solid {ACCENT};
    border-radius: {RADIUS_CONTROL}px;
    padding: {padding};
    font-family: {FONT_UI};
    font-size: {font_size}px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
}}
QPushButton:pressed {{
    background-color: #C48A2C;
}}
QPushButton:disabled {{
    background-color: {BG_ELEVATED};
    color: {INK_MUTED};
    border-color: {BORDER_SUBTLE};
}}
"""


def button_secondary_qss(padding: str = "5px 12px", font_size: int = 11) -> str:
    """Subtle outlined secondary action button."""
    return f"""
QPushButton {{
    background-color: {BG_ELEVATED};
    color: {INK_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: {RADIUS_CONTROL}px;
    padding: {padding};
    font-family: {FONT_UI};
    font-size: {font_size}px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: #2A2F35;
    border-color: {BORDER_STRONG};
    color: {INK_PRIMARY};
}}
QPushButton:checked {{
    background-color: {LIVE_SOFT};
    color: {LIVE_HOVER};
    border-color: {LIVE_BORDER};
}}
QPushButton:disabled {{
    background-color: {BG_SURFACE};
    color: {INK_MUTED};
    border-color: {BORDER_SUBTLE};
}}
"""


def button_danger_qss(padding: str = "5px 12px", font_size: int = 11) -> str:
    """Muted crimson destructive action button."""
    return f"""
QPushButton {{
    background-color: {DANGER_SOFT};
    color: {DANGER};
    border: 1px solid {DANGER_BORDER};
    border-radius: {RADIUS_CONTROL}px;
    padding: {padding};
    font-family: {FONT_UI};
    font-size: {font_size}px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: #361E20;
    color: {DANGER_HOVER};
    border-color: {DANGER};
}}
"""


def button_live_qss(padding: str = "5px 12px", font_size: int = 11) -> str:
    """Tactical teal instrument action button."""
    return f"""
QPushButton {{
    background-color: {LIVE_SOFT};
    color: {LIVE_HOVER};
    border: 1px solid {LIVE_BORDER};
    border-radius: {RADIUS_CONTROL}px;
    padding: {padding};
    font-family: {FONT_UI};
    font-size: {font_size}px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: #1E3436;
    border-color: {LIVE};
    color: {INK_PRIMARY};
}}
"""
