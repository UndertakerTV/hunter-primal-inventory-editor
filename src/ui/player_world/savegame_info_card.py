"""
SavegameInfoCard: Clean key-value file metadata without nested boxes + Explorer & Backup actions.
"""
from datetime import datetime
import subprocess
from typing import Optional

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from ..theme import (
    BORDER_SUBTLE,
    FONT_MONO,
    INK_PRIMARY,
    INK_SECONDARY,
    button_live_qss,
    button_secondary_qss,
)
from .card_frame import CardFrame, CompactLabel


class ElidedLabel(QLabel):
    """QLabel that automatically truncates text with an ellipsis in the middle when resized."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self._raw_text = text

    def minimumSizeHint(self) -> QSize:
        return QSize(60, super().minimumSizeHint().height())

    def setText(self, text: str):
        self._raw_text = text
        self.setToolTip(text)
        self._update_elided()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self):
        fm = self.fontMetrics()
        available_width = max(self.width() - 4, 60)
        elided = fm.elidedText(self._raw_text, Qt.TextElideMode.ElideMiddle, available_width)
        super().setText(elided)


class SavegameInfoCard(CardFrame):
    """Clean metadata table and backup actions for the active savegame file."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("Savegame & Backups", parent)
        self.inventory_manager = inventory_manager
        self._init_ui()

    def _init_ui(self):
        layout = self.content_layout
        layout.setSpacing(10)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)

        key_qss = f"color: {INK_SECONDARY}; font-size: 12px; font-weight: 500; background: transparent;"
        val_qss = f"color: {INK_PRIMARY}; font-family: {FONT_MONO}; font-size: 11px; background: transparent;"

        lbl_path_title = QLabel("Datei")
        lbl_path_title.setStyleSheet(key_qss)
        self.lbl_path_val = ElidedLabel("Kein Savegame geladen")
        self.lbl_path_val.setStyleSheet(val_qss)

        lbl_size_title = QLabel("Größe")
        lbl_size_title.setStyleSheet(key_qss)
        self.lbl_size_val = CompactLabel("-")
        self.lbl_size_val.setStyleSheet(val_qss)

        lbl_time_title = QLabel("Geändert")
        lbl_time_title.setStyleSheet(key_qss)
        self.lbl_time_val = CompactLabel("-")
        self.lbl_time_val.setStyleSheet(val_qss)

        grid.addWidget(lbl_path_title, 0, 0)
        grid.addWidget(self.lbl_path_val, 0, 1)
        grid.addWidget(lbl_size_title, 1, 0)
        grid.addWidget(self.lbl_size_val, 1, 1)
        grid.addWidget(lbl_time_title, 2, 0)
        grid.addWidget(self.lbl_time_val, 2, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background-color: {BORDER_SUBTLE}; border: none; margin: 2px 0;")
        layout.addWidget(sep)

        btns_row = QHBoxLayout()
        btns_row.setSpacing(8)

        self.btn_open_explorer = QPushButton("Im Explorer öffnen")
        self.btn_open_explorer.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_explorer.setToolTip("Öffnet den Speicherordner der Savegame-Datei im Windows Explorer.")
        self.btn_open_explorer.setStyleSheet(button_secondary_qss(padding="6px 12px", font_size=11))
        self.btn_open_explorer.clicked.connect(self._on_open_explorer_clicked)
        btns_row.addWidget(self.btn_open_explorer)

        self.btn_create_backup = QPushButton("Backup erstellen")
        self.btn_create_backup.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_create_backup.setToolTip("Erstellt sofort eine zeitgestempelte Sicherheitskopie (.bak_YYYYMMDD_HHMMSS).")
        self.btn_create_backup.setStyleSheet(button_live_qss(padding="6px 12px", font_size=11))
        self.btn_create_backup.clicked.connect(self._on_create_backup_clicked)
        btns_row.addWidget(self.btn_create_backup)

        btns_row.addStretch(1)
        layout.addLayout(btns_row)

    def update_from_manager(self):
        filepath = self.inventory_manager.current_filepath
        if filepath and filepath.exists():
            self.lbl_path_val.setText(str(filepath.resolve()))
            size = filepath.stat().st_size
            if size < 1024:
                size_str = f"{size} Bytes"
            elif size < 1024 * 1024:
                size_str = f"{size / 1024:.1f} KB ({size:,} Bytes)"
            else:
                size_str = f"{size / (1024 * 1024):.2f} MB"
            self.lbl_size_val.setText(size_str)
            dt = datetime.fromtimestamp(filepath.stat().st_mtime)
            self.lbl_time_val.setText(dt.strftime("%d.%m.%Y · %H:%M:%S"))
        elif filepath:
            self.lbl_path_val.setText(str(filepath))
            self.lbl_size_val.setText("Noch nicht gespeichert")
            self.lbl_time_val.setText("-")
        else:
            self.lbl_path_val.setText("Kein Savegame geladen")
            self.lbl_size_val.setText("-")
            self.lbl_time_val.setText("-")

    def _on_open_explorer_clicked(self):
        filepath = self.inventory_manager.current_filepath
        if not filepath or not filepath.exists():
            QMessageBox.warning(
                self,
                "Savegame nicht gefunden",
                "Es ist derzeit keine existierende Savegame-Datei geöffnet.",
            )
            return
        try:
            subprocess.Popen(f'explorer /select,"{filepath.resolve()}"')
        except Exception as e:
            QMessageBox.critical(self, "Fehler", f"Explorer konnte nicht geöffnet werden:\n{e}")

    def _on_create_backup_clicked(self):
        filepath = self.inventory_manager.current_filepath
        if not filepath or not filepath.exists():
            QMessageBox.warning(
                self,
                "Keine Datei geladen",
                "Bitte lade oder erstelle zuerst eine Savegame-Datei, um ein Backup zu erzeugen.",
            )
            return
        try:
            backup_path = self.inventory_manager.create_manual_backup()
            if backup_path and backup_path.exists():
                self.update_from_manager()
                QMessageBox.information(
                    self,
                    "Backup erstellt",
                    f"Sicherheits-Backup erstellt:\n\n{backup_path.name}\n\nPfad:\n{backup_path}",
                )
            else:
                QMessageBox.warning(self, "Fehler", "Backup konnte nicht erstellt werden.")
        except Exception as e:
            QMessageBox.critical(self, "Fehler beim Backup", f"Sicherheitskopie fehlgeschlagen:\n{e}")
