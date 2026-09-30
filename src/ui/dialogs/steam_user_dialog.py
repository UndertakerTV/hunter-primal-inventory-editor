"""
Dialog for selecting which Steam account's savegame to load when multiple Steam users exist
and the active user cannot be uniquely determined from the Windows Registry.
"""
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...config import APP_ICON_PATH
from ...utils.window_utils import enable_dark_title_bar

DIALOG_STYLESHEET = """
QDialog {
    background-color: #12151A;
    color: #ECEFF4;
    font-family: 'Segoe UI';
}
QLabel {
    color: #D8DEE9;
}
QListWidget {
    background-color: #181C22;
    color: #ECEFF4;
    border: 1px solid #2B313C;
    border-radius: 5px;
    padding: 4px;
    outline: none;
}
QListWidget::item {
    background-color: #1C2128;
    border: 1px solid #282F3A;
    border-radius: 4px;
    padding: 10px 12px;
    margin: 3px 2px;
}
QListWidget::item:hover {
    background-color: #242B35;
    border-color: #3D4858;
}
QListWidget::item:selected {
    background-color: #263342;
    color: #88C0D0;
    border: 1px solid #5DADE2;
}
QPushButton {
    background-color: #252B35;
    color: #D8DEE9;
    border: 1px solid #3B4252;
    border-radius: 4px;
    padding: 7px 16px;
    font-size: 12px;
}
QPushButton:hover {
    background-color: #2E3642;
    border-color: #4C566A;
}
QPushButton#btn_load {
    background-color: #1E4620;
    color: #FFFFFF;
    border: 1px solid #2ECC71;
    font-weight: bold;
}
QPushButton#btn_load:hover {
    background-color: #255828;
    border-color: #58D68D;
}
"""


class SteamUserSelectionDialog(QDialog):
    """Modal dialog allowing the user to pick from multiple discovered Steam savegames."""

    def __init__(self, savegames: List[Path], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.savegames = sorted(
            savegames,
            key=lambda p: p.stat().st_mtime if p.exists() else 0,
            reverse=True,
        )
        self.selected_savegame: Optional[Path] = self.savegames[0] if self.savegames else None

        self.setWindowTitle("Welcher Spielstand soll geladen werden?")
        if APP_ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(APP_ICON_PATH)))
        self.setMinimumWidth(520)
        self.setMinimumHeight(340)
        self.setStyleSheet(DIALOG_STYLESHEET)

        self._init_ui()

    def showEvent(self, event):
        super().showEvent(event)
        enable_dark_title_bar(self)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        title_lbl = QLabel("Welcher Spielstand soll geladen werden?")
        title_font = QFont("Segoe UI", 13, QFont.Weight.Bold)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #ECEFF4;")
        layout.addWidget(title_lbl)

        desc_lbl = QLabel(
            "Es wurden mehrere Steam-Accounts mit einem theHunter: Primal Spielstand gefunden.\n"
            "Bitte wählen Sie den gewünschten Account und Speicherstand aus:"
        )
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet("color: #9AA0A6; font-size: 12px;")
        layout.addWidget(desc_lbl)

        self.list_widget = QListWidget(self)
        for idx, save_path in enumerate(self.savegames):
            steam_id = save_path.parent.parent.parent.name
            try:
                mtime = save_path.stat().st_mtime
                date_str = datetime.fromtimestamp(mtime).strftime("%d.%m.%Y um %H:%M:%S Uhr")
            except Exception:
                date_str = "Unbekanntes Datum"

            badge = " (Neuester)" if idx == 0 else ""
            item_text = (
                f"Steam-ID: {steam_id}{badge}\n"
                f"Letzte Änderung: {date_str}\n"
                f"Pfad: {save_path}"
            )
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, str(save_path))
            self.list_widget.addItem(item)

        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

        self.list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.list_widget.currentRowChanged.connect(self._on_row_changed)
        layout.addWidget(self.list_widget, 1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)

        self.btn_cancel = QPushButton("Abbrechen", self)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_load = QPushButton("Spielstand laden", self)
        self.btn_load.setObjectName("btn_load")
        self.btn_load.setDefault(True)
        self.btn_load.clicked.connect(self._on_accept)
        btn_layout.addWidget(self.btn_load)

        layout.addLayout(btn_layout)

    def _on_row_changed(self, row: int):
        if 0 <= row < len(self.savegames):
            self.selected_savegame = self.savegames[row]

    def _on_item_double_clicked(self, item: QListWidgetItem):
        path_str = item.data(Qt.ItemDataRole.UserRole)
        if path_str:
            self.selected_savegame = Path(path_str)
            self.accept()

    def _on_accept(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self.savegames):
            self.selected_savegame = self.savegames[row]
        self.accept()


def prompt_select_steam_save(
    savegames: List[Path], parent: Optional[QWidget] = None
) -> Optional[Path]:
    """Open the SteamUserSelectionDialog and return the chosen savegame Path (or None)."""
    if not savegames:
        return None
    if len(savegames) == 1:
        return savegames[0]
    dialog = SteamUserSelectionDialog(savegames, parent=parent)
    if dialog.exec() == QDialog.DialogCode.Accepted:
        return dialog.selected_savegame
    return None
