"""
SavegameInfoCard: UI component displaying savegame file information, backup options, and quick-action boosts.
"""
from datetime import datetime
import os
from pathlib import Path
import subprocess
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...core.inventory_manager import InventoryManager
from .card_frame import CardFrame
from .unlocked_items_card import KNOWN_UNLOCKABLE_ITEMS


class ElidedLabel(QLabel):
    """QLabel that automatically truncates text with an ellipsis in the middle when resized."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self._raw_text = text

    def setText(self, text: str):
        self._raw_text = text
        self.setToolTip(text)
        self._update_elided()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self):
        fm = self.fontMetrics()
        # Keep a minimum width safety bound
        available_width = max(self.width() - 4, 60)
        elided = fm.elidedText(self._raw_text, Qt.TextElideMode.ElideMiddle, available_width)
        super().setText(elided)


class SavegameInfoCard(CardFrame):
    """Card displaying savegame file metadata, Explorer shortcut, backup creation, and max-stats boost."""

    data_changed = pyqtSignal()

    def __init__(self, inventory_manager: InventoryManager, parent: Optional[QWidget] = None):
        super().__init__("💾  Savegame-Verwaltung & Datei-Info", parent)
        self.inventory_manager = inventory_manager
        self._init_ui()

    def _init_ui(self):
        layout = self.content_layout
        layout.setSpacing(10)

        # 1. Info Frame for File Metadata
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #161A22;
                border: 1px solid #282E39;
                border-radius: 4px;
                padding: 6px 10px;
            }
        """)
        grid = QGridLayout(info_frame)
        grid.setContentsMargins(8, 8, 8, 8)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)

        lbl_path_title = QLabel("Aktiver Pfad:")
        lbl_path_title.setStyleSheet("color: #8C9BB0; font-weight: bold; font-size: 11px;")
        self.lbl_path_val = ElidedLabel("Kein Savegame geladen")
        self.lbl_path_val.setStyleSheet("color: #ECEFF4; font-size: 11px; font-family: 'Consolas', 'Segoe UI', monospace;")

        lbl_size_title = QLabel("Dateigröße:")
        lbl_size_title.setStyleSheet("color: #8C9BB0; font-weight: bold; font-size: 11px;")
        self.lbl_size_val = QLabel("-")
        self.lbl_size_val.setStyleSheet("color: #ECEFF4; font-size: 11px;")

        lbl_time_title = QLabel("Letzte Speicherung:")
        lbl_time_title.setStyleSheet("color: #8C9BB0; font-weight: bold; font-size: 11px;")
        self.lbl_time_val = QLabel("-")
        self.lbl_time_val.setStyleSheet("color: #ECEFF4; font-size: 11px;")

        grid.addWidget(lbl_path_title, 0, 0)
        grid.addWidget(self.lbl_path_val, 0, 1)
        grid.addWidget(lbl_size_title, 1, 0)
        grid.addWidget(self.lbl_size_val, 1, 1)
        grid.addWidget(lbl_time_title, 2, 0)
        grid.addWidget(self.lbl_time_val, 2, 1)
        grid.setColumnStretch(1, 1)

        layout.addWidget(info_frame)

        # 2. Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #232832; margin-top: 2px; margin-bottom: 2px;")
        layout.addWidget(sep)

        # 3. Action Buttons
        btns_row = QHBoxLayout()
        btns_row.setSpacing(8)

        self.btn_open_explorer = QPushButton("📁  Im Windows Explorer öffnen")
        self.btn_open_explorer.setToolTip("Öffnet den Speicherordner der aktuellen Savegame-Datei im Windows Explorer.")
        self.btn_open_explorer.setStyleSheet("""
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 4px;
                padding: 6px 12px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #2D3B4E;
                color: #B4E1EC;
                border-color: #5DADE2;
            }
        """)
        self.btn_open_explorer.clicked.connect(self._on_open_explorer_clicked)
        btns_row.addWidget(self.btn_open_explorer)

        self.btn_create_backup = QPushButton("💾  Sicherheits-Backup erstellen")
        self.btn_create_backup.setToolTip("Erstellt sofort eine Sicherheitskopie der aktuellen Savegame-Datei (tHPsave.sav.bak_YYYYMMDD_HHMMSS).")
        self.btn_create_backup.setStyleSheet("""
            QPushButton {
                background-color: #1A3828;
                color: #2ECC71;
                border: 1px solid #2ECC71;
                border-radius: 4px;
                padding: 6px 12px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #244C36;
                color: #40E386;
            }
        """)
        self.btn_create_backup.clicked.connect(self._on_create_backup_clicked)
        btns_row.addWidget(self.btn_create_backup)

        layout.addLayout(btns_row)

        # 4. Maximize Character & Equipment Quick-Action Button
        self.btn_maximize_all = QPushButton("⚡  Maximiere Charakter && Ausrüstung")
        self.btn_maximize_all.setToolTip("Schnellaktion: Setzt Tokens auf 999.999, HP auf 3.500, schaltet alle Blueprints frei und aktiviert seen_intro.")
        self.btn_maximize_all.setStyleSheet("""
            QPushButton {
                background-color: #383015;
                color: #F1C40F;
                border: 1px solid #F1C40F;
                border-radius: 4px;
                padding: 8px 14px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #4B411C;
                color: #F7DC6F;
            }
        """)
        self.btn_maximize_all.clicked.connect(self._on_maximize_all_clicked)
        layout.addWidget(self.btn_maximize_all)

        layout.addStretch()

    def update_from_manager(self):
        """Update file path, file size, and last modified date/time from active savegame."""
        filepath = self.inventory_manager.current_filepath
        if filepath and filepath.exists():
            resolved = str(filepath.resolve())
            self.lbl_path_val.setText(resolved)

            size = filepath.stat().st_size
            if size < 1024:
                size_str = f"{size} Bytes"
            elif size < 1024 * 1024:
                size_str = f"{size / 1024:.1f} KB ({size:,} Bytes)"
            else:
                size_str = f"{size / (1024 * 1024):.2f} MB ({size:,} Bytes)"
            self.lbl_size_val.setText(size_str)

            mtime = filepath.stat().st_mtime
            dt = datetime.fromtimestamp(mtime)
            self.lbl_time_val.setText(dt.strftime("%d.%m.%Y um %H:%M:%S Uhr"))
        elif filepath:
            self.lbl_path_val.setText(str(filepath))
            self.lbl_size_val.setText("Noch nicht gespeichert")
            self.lbl_time_val.setText("-")
        else:
            self.lbl_path_val.setText("Kein Savegame geladen")
            self.lbl_size_val.setText("-")
            self.lbl_time_val.setText("-")

    def _on_open_explorer_clicked(self):
        """Open the savegame folder in Windows Explorer and select the file."""
        filepath = self.inventory_manager.current_filepath
        if not filepath or not filepath.exists():
            QMessageBox.warning(
                self,
                "Savegame nicht gefunden",
                "Es ist derzeit keine existierende Savegame-Datei geöffnet."
            )
            return

        try:
            abs_path = str(filepath.resolve())
            subprocess.Popen(f'explorer /select,"{abs_path}"')
        except Exception as e:
            QMessageBox.critical(self, "Fehler", f"Explorer konnte nicht geöffnet werden:\n{e}")

    def _on_create_backup_clicked(self):
        """Manually trigger creation of a timestamped backup copy."""
        filepath = self.inventory_manager.current_filepath
        if not filepath or not filepath.exists():
            QMessageBox.warning(
                self,
                "Keine Datei geladen",
                "Bitte lade oder erstelle zuerst eine Savegame-Datei, um ein Backup zu erzeugen."
            )
            return

        try:
            backup_path = self.inventory_manager.create_manual_backup()
            if backup_path and backup_path.exists():
                self.update_from_manager()
                QMessageBox.information(
                    self,
                    "Backup erstellt",
                    f"Sicherheits-Backup erfolgreich erstellt:\n\n"
                    f"📄 {backup_path.name}\n\n"
                    f"Pfad:\n{backup_path}"
                )
            else:
                QMessageBox.warning(self, "Fehler", "Backup konnte nicht erstellt werden.")
        except Exception as e:
            QMessageBox.critical(self, "Fehler beim Backup", f"Sicherheitskopie fehlgeschlagen:\n{e}")

    def _on_maximize_all_clicked(self):
        """Quick action: max out tokens (999,999), HP (3,500), unlock all blueprints, and set seen_intro."""
        reply = QMessageBox.question(
            self,
            "Charakter & Ausrüstung maximieren",
            "Möchtest du den Charakter und alle Ausrüstungs-Baupläne auf das Maximum setzen?\n\n"
            "• Tokens (G-Währung): 999.999\n"
            "• Gesundheit (HP): 3.500\n"
            "• Alle Baupläne freischalten: Ja\n"
            "• Intro-Sequenz überspringen (seen_intro): Ja",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.inventory_manager.tokens = 999999
            self.inventory_manager.player_health = 3500.0
            all_ids = [item_id for item_id, _, _, _ in KNOWN_UNLOCKABLE_ITEMS]
            self.inventory_manager.unlock_all_items(all_ids)
            self.inventory_manager.seen_intro = True

            self.data_changed.emit()

            # Refresh all sibling cards in view if present
            parent_view = self.parent()
            while parent_view is not None and not hasattr(parent_view, "update_view_from_manager"):
                parent_view = parent_view.parent()

            if parent_view and hasattr(parent_view, "update_view_from_manager"):
                parent_view.update_view_from_manager()

            QMessageBox.information(
                self,
                "Erfolgreich maximiert",
                "✓ Charakterwerte und Baupläne wurden erfolgreich auf das Maximum gesetzt."
            )
