"""
WorldEnvironmentCard: UI component for time of day and weather severity settings.
"""
from typing import Optional
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from .card_frame import CardFrame


class WorldEnvironmentCard(CardFrame):
    """Card C: World Environment (Time of day and Weather Severity)."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("🌍  Welt & Umwelt (world)", parent)
        self.inventory_manager = inventory_manager
        self._init_ui()

    def _init_ui(self):
        layout = self.content_layout

        btn_preset_style = """
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 3px;
                padding: 3px 8px;
                font-family: 'Segoe UI';
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2D3B4E;
                color: #B4E1EC;
                border-color: #5DADE2;
            }
        """

        # Section 1: Time of Day (world.time_of_day)
        lbl_time_title = QLabel("Tageszeit (world.time_of_day):")
        lbl_time_title.setStyleSheet("color: #D8DEE9; font-weight: bold; font-size: 11px;")
        layout.addWidget(lbl_time_title)

        time_row = QHBoxLayout()
        self.slider_time = QSlider(Qt.Orientation.Horizontal)
        self.slider_time.setRange(0, 2400)
        self.slider_time.setValue(1200)
        self.slider_time.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #1F242C;
                border: 1px solid #3B4252;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #3A628A;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #88C0D0;
                border: 1px solid #ECEFF4;
                width: 14px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 7px;
            }
        """)
        self.slider_time.valueChanged.connect(self._on_time_slider_changed)

        self.spn_time = QDoubleSpinBox()
        self.spn_time.setRange(0.0, 24.0)
        self.spn_time.setDecimals(2)
        self.spn_time.setSuffix(" Uhr")
        self.spn_time.setFixedWidth(105)
        self.spn_time.valueChanged.connect(self._on_time_spinbox_changed)

        time_row.addWidget(self.slider_time, 1)
        time_row.addWidget(self.spn_time)
        layout.addLayout(time_row)

        # Quick preset buttons for Time
        presets_time_row = QHBoxLayout()
        presets_time_row.setSpacing(6)

        btn_morning = QPushButton("🌅 Morgen 06:00")
        btn_morning.setStyleSheet(btn_preset_style)
        btn_morning.clicked.connect(lambda: self.spn_time.setValue(6.0))
        presets_time_row.addWidget(btn_morning)

        btn_noon = QPushButton("☀️ Mittag 12:00")
        btn_noon.setStyleSheet(btn_preset_style)
        btn_noon.clicked.connect(lambda: self.spn_time.setValue(12.0))
        presets_time_row.addWidget(btn_noon)

        btn_evening = QPushButton("🌇 Abend 18:00")
        btn_evening.setStyleSheet(btn_preset_style)
        btn_evening.clicked.connect(lambda: self.spn_time.setValue(18.0))
        presets_time_row.addWidget(btn_evening)

        btn_night = QPushButton("🌙 Nacht 00:00")
        btn_night.setStyleSheet(btn_preset_style)
        btn_night.clicked.connect(lambda: self.spn_time.setValue(0.0))
        presets_time_row.addWidget(btn_night)

        layout.addLayout(presets_time_row)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #232832; margin-top: 4px; margin-bottom: 4px;")
        layout.addWidget(sep)

        # Section 2: Weather Severity (world.severity)
        lbl_sev_title = QLabel("Wetterschärfe / Sturmstärke (world.severity):")
        lbl_sev_title.setStyleSheet("color: #D8DEE9; font-weight: bold; font-size: 11px;")
        layout.addWidget(lbl_sev_title)

        sev_row = QHBoxLayout()
        self.slider_severity = QSlider(Qt.Orientation.Horizontal)
        self.slider_severity.setRange(0, 200)
        self.slider_severity.setValue(100)
        self.slider_severity.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #1F242C;
                border: 1px solid #3B4252;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #B48EAD;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #D08770;
                border: 1px solid #ECEFF4;
                width: 14px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 7px;
            }
        """)
        self.slider_severity.valueChanged.connect(self._on_severity_slider_changed)

        self.spn_severity = QDoubleSpinBox()
        self.spn_severity.setRange(0.0, 2.0)
        self.spn_severity.setDecimals(2)
        self.spn_severity.setFixedWidth(80)
        self.spn_severity.valueChanged.connect(self._on_severity_spinbox_changed)

        sev_row.addWidget(self.slider_severity, 1)
        sev_row.addWidget(self.spn_severity)
        layout.addLayout(sev_row)

        # Weather presets
        presets_sev_row = QHBoxLayout()
        presets_sev_row.setSpacing(6)

        btn_sev_calm = QPushButton("🌤 Ruhig (0.2)")
        btn_sev_calm.setStyleSheet(btn_preset_style)
        btn_sev_calm.clicked.connect(lambda: self.spn_severity.setValue(0.2))
        presets_sev_row.addWidget(btn_sev_calm)

        btn_sev_normal = QPushButton("🌦 Normal (1.0)")
        btn_sev_normal.setStyleSheet(btn_preset_style)
        btn_sev_normal.clicked.connect(lambda: self.spn_severity.setValue(1.0))
        presets_sev_row.addWidget(btn_sev_normal)

        btn_sev_storm = QPushButton("⛈ Starker Sturm (2.0)")
        btn_sev_storm.setStyleSheet(btn_preset_style)
        btn_sev_storm.clicked.connect(lambda: self.spn_severity.setValue(2.0))
        presets_sev_row.addWidget(btn_sev_storm)

        layout.addLayout(presets_sev_row)
        layout.addStretch()

    def update_from_manager(self):
        """Update slider and spinbox values from inventory manager without emitting signals."""
        self.spn_time.blockSignals(True)
        self.slider_time.blockSignals(True)
        self.spn_severity.blockSignals(True)
        self.slider_severity.blockSignals(True)

        tod = self.inventory_manager.time_of_day
        self.spn_time.setValue(tod)
        self.slider_time.setValue(int(round(tod * 100)))

        sev = self.inventory_manager.weather_severity
        self.spn_severity.setValue(sev)
        self.slider_severity.setValue(int(round(sev * 100)))

        self.spn_time.blockSignals(False)
        self.slider_time.blockSignals(False)
        self.spn_severity.blockSignals(False)
        self.slider_severity.blockSignals(False)

    def _on_time_slider_changed(self, int_val: int):
        float_val = int_val / 100.0
        self.spn_time.blockSignals(True)
        self.spn_time.setValue(float_val)
        self.spn_time.blockSignals(False)
        self.inventory_manager.time_of_day = float_val
        self.data_changed.emit()

    def _on_time_spinbox_changed(self, float_val: float):
        int_val = int(round(float_val * 100))
        self.slider_time.blockSignals(True)
        self.slider_time.setValue(int_val)
        self.slider_time.blockSignals(False)
        self.inventory_manager.time_of_day = float_val
        self.data_changed.emit()

    def _on_severity_slider_changed(self, int_val: int):
        float_val = int_val / 100.0
        self.spn_severity.blockSignals(True)
        self.spn_severity.setValue(float_val)
        self.spn_severity.blockSignals(False)
        self.inventory_manager.weather_severity = float_val
        self.data_changed.emit()

    def _on_severity_spinbox_changed(self, float_val: float):
        int_val = int(round(float_val * 100))
        self.slider_severity.blockSignals(True)
        self.slider_severity.setValue(int_val)
        self.slider_severity.blockSignals(False)
        self.inventory_manager.weather_severity = float_val
        self.data_changed.emit()
