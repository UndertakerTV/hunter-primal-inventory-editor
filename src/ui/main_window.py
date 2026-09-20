"""
Main Window for theHunter: Primal Savegame Inventory Editor.
"""
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QFont, QIcon, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStatusBar,
    QToolBar,
    QVBoxLayout,
    QWidget
)
from ..config import find_steam_savegame
from ..core.inventory_manager import InventoryManager
from .canvas_scene import CanvasScene
from .canvas_view import CanvasView
from .item_picker_dialog import ItemPickerDialog

DARK_STYLESHEET = """
QMainWindow {
    background-color: #12151A;
}
QMenuBar {
    background-color: #181C22;
    color: #D8DEE9;
    border-bottom: 1px solid #2B313C;
    font-family: 'Segoe UI';
}
QMenuBar::item:selected {
    background-color: #2E3440;
    color: #88C0D0;
}
QMenu {
    background-color: #1E2228;
    color: #ECEFF4;
    border: 1px solid #434C5E;
}
QMenu::item:selected {
    background-color: #3B4252;
    color: #88C0D0;
}
QToolBar {
    background-color: #181C22;
    border-bottom: 1px solid #2B313C;
    spacing: 6px;
    padding: 3px;
}
QStatusBar {
    background-color: #14171D;
    color: #9AA0A6;
    border-top: 1px solid #252A33;
    font-size: 11px;
}
QLabel {
    color: #D8DEE9;
}
QSpinBox, QDoubleSpinBox {
    background-color: #1F242C;
    color: #ECEFF4;
    border: 1px solid #3B4252;
    border-radius: 2px;
    padding: 2px 5px;
    font-family: 'Consolas';
}
QPushButton {
    background-color: #252B35;
    color: #D8DEE9;
    border: 1px solid #3B4252;
    border-radius: 3px;
    padding: 4px 10px;
    font-family: 'Segoe UI';
}
QPushButton:hover {
    background-color: #2E3642;
    border-color: #4C566A;
}
QPushButton:checked {
    background-color: #5A2020;
    color: #FF8080;
    border: 1px solid #C0392B;
}
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("theHunter: Primal - Savegame Inventory Editor")
        self.resize(1100, 750)
        self.setStyleSheet(DARK_STYLESHEET)

        self.inventory_manager = InventoryManager()

        # Canvas scene & view
        self.scene = CanvasScene(self.inventory_manager, self)
        self.view = CanvasView(self.scene, self)

        self._init_ui()
        self._init_menu()
        self._connect_signals()

        # Auto-load Steam save if found
        steam_save = find_steam_savegame()
        if steam_save and steam_save.exists():
            self._load_savegame(steam_save)
        else:
            self.statusBar().showMessage("Bereit. Öffne eine tHPsave.sav Datei über Datei -> Öffnen...")

    def _init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # In-game Header Bar (Account balance, Level/XP, Health)
        header_frame = QFrame()
        header_frame.setStyleSheet("background-color: #15191F; border-bottom: 1px solid #232832; padding: 4px;")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(15, 3, 15, 3)

        # Tokens / G
        header_layout.addWidget(QLabel("<b>Tokens (G):</b>"))
        self.spn_tokens = QSpinBox()
        self.spn_tokens.setRange(0, 999999999)
        self.spn_tokens.valueChanged.connect(self._on_tokens_changed)
        header_layout.addWidget(self.spn_tokens)

        header_layout.addSpacing(20)

        # XP / Level
        header_layout.addWidget(QLabel("<b>XP:</b>"))
        self.spn_xp = QDoubleSpinBox()
        self.spn_xp.setRange(0.0, 999999999.0)
        self.spn_xp.setDecimals(2)
        self.spn_xp.valueChanged.connect(self._on_xp_changed)
        header_layout.addWidget(self.spn_xp)

        header_layout.addSpacing(20)

        # Player Health
        header_layout.addWidget(QLabel("<b>Spieler-Health:</b>"))
        self.spn_health = QDoubleSpinBox()
        self.spn_health.setRange(0.0, 999999.0)
        self.spn_health.setDecimals(1)
        self.spn_health.valueChanged.connect(self._on_health_changed)
        header_layout.addWidget(self.spn_health)

        header_layout.addStretch()

        # In-game Tab Buttons
        self.tab_group = QButtonGroup(self)
        self.btn_tab_equip = QPushButton("Ausrüstung")
        self.btn_tab_equip.setCheckable(True)
        self.btn_tab_equip.setChecked(True)
        self.btn_tab_cloth = QPushButton("Clothing")
        self.btn_tab_cloth.setCheckable(True)

        self.tab_group.addButton(self.btn_tab_equip, 0)
        self.tab_group.addButton(self.btn_tab_cloth, 1)

        self.btn_tab_equip.clicked.connect(lambda: self.scene.switch_tab("equipment"))
        self.btn_tab_cloth.clicked.connect(lambda: self.scene.switch_tab("clothing"))

        header_layout.addWidget(self.btn_tab_equip)
        header_layout.addWidget(self.btn_tab_cloth)

        main_layout.addWidget(header_frame)

        # Filter Subbar for Backpack
        filter_bar = QFrame()
        filter_bar.setStyleSheet("background-color: #181C23; border-bottom: 1px solid #252A34; padding: 2px 10px;")
        filter_layout = QHBoxLayout(filter_bar)
        filter_layout.setContentsMargins(10, 2, 10, 2)

        filter_layout.addWidget(QLabel("<b>Rucksack-Filter:</b>"))

        self.filter_group = QButtonGroup(self)
        filter_types = [
            ("Alle", "all"),
            ("Waffen", "weapon"),
            ("Munition", "ammo"),
            ("Scopes", "scope"),
            ("Kleidung", "clothing"),
            ("Ausrüstung", "equipment")
        ]

        for idx, (label, cat_key) in enumerate(filter_types):
            btn = QPushButton(label)
            btn.setCheckable(True)
            if idx == 0:
                btn.setChecked(True)
            btn.setStyleSheet("""
                QPushButton { padding: 2px 8px; font-size: 11px; }
                QPushButton:checked { background-color: #384252; color: #88C0D0; border-color: #88C0D0; }
            """)
            self.filter_group.addButton(btn, idx)
            btn.clicked.connect(lambda _, k=cat_key: self._on_filter_changed(k))
            filter_layout.addWidget(btn)

        filter_layout.addStretch()

        btn_add = QPushButton("+ Neues Item hinzufügen")
        btn_add.setStyleSheet("""
            QPushButton {
                background-color: #2B5238;
                color: #A3BE8C;
                border: 1px solid #4E7C5D;
                font-weight: bold;
                padding: 3px 12px;
            }
            QPushButton:hover {
                background-color: #346344;
            }
        """)
        btn_add.clicked.connect(self._open_add_item_dialog)
        filter_layout.addWidget(btn_add)

        main_layout.addWidget(filter_bar)

        # Canvas View
        main_layout.addWidget(self.view, 1)

    def _init_menu(self):
        menubar = self.menuBar()

        # File menu
        menu_file = menubar.addMenu("Datei")

        act_open = QAction("Öffnen...", self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self._prompt_open_file)
        menu_file.addAction(act_open)

        act_steam = QAction("Steam-Savegame laden", self)
        act_steam.setShortcut(QKeySequence("Ctrl+Shift+O"))
        act_steam.triggered.connect(self._load_steam_savegame)
        menu_file.addAction(act_steam)

        menu_file.addSeparator()

        act_save = QAction("Speichern", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self._save_file)
        menu_file.addAction(act_save)

        act_save_as = QAction("Speichern unter...", self)
        act_save_as.setShortcut(QKeySequence.StandardKey.SaveAs)
        act_save_as.triggered.connect(self._save_file_as)
        menu_file.addAction(act_save_as)

        menu_file.addSeparator()

        act_exit = QAction("Beenden", self)
        act_exit.setShortcut(QKeySequence.StandardKey.Quit)
        act_exit.triggered.connect(self.close)
        menu_file.addAction(act_exit)

        # Edit menu
        menu_edit = menubar.addMenu("Bearbeiten")

        act_add_item = QAction("Neues Item hinzufügen...", self)
        act_add_item.setShortcut(QKeySequence.StandardKey.New)
        act_add_item.triggered.connect(self._open_add_item_dialog)
        menu_edit.addAction(act_add_item)

        act_reload = QAction("Neu laden (Änderungen verwerfen)", self)
        act_reload.setShortcut(QKeySequence.StandardKey.Refresh)
        act_reload.triggered.connect(self._reload_file)
        menu_edit.addAction(act_reload)

        # View menu
        menu_view = menubar.addMenu("Ansicht")

        act_tab_eq = QAction("Ausrüstung-Tab", self)
        act_tab_eq.setShortcut(QKeySequence("1"))
        act_tab_eq.triggered.connect(lambda: self.scene.switch_tab("equipment"))
        menu_view.addAction(act_tab_eq)

        act_tab_cl = QAction("Kleidung-Tab", self)
        act_tab_cl.setShortcut(QKeySequence("2"))
        act_tab_cl.triggered.connect(lambda: self.scene.switch_tab("clothing"))
        menu_view.addAction(act_tab_cl)

        act_fit = QAction("Ansicht einpassen", self)
        act_fit.setShortcut(QKeySequence("F"))
        act_fit.triggered.connect(self.view.fit_scene_in_view)
        menu_view.addAction(act_fit)

    def _connect_signals(self):
        self.scene.tab_changed.connect(self._on_scene_tab_changed)
        self.scene.status_message.connect(self.statusBar().showMessage)
        self.scene.item_moved.connect(self._on_item_moved)
        self.scene.item_deleted.connect(self._on_item_deleted)

    def _on_scene_tab_changed(self, tab: str):
        if tab == "equipment":
            self.btn_tab_equip.setChecked(True)
        else:
            self.btn_tab_cloth.setChecked(True)

    def _on_filter_changed(self, category_key: str):
        if category_key == "clothing":
            # Filter all clothing subcategories
            self.scene.backpack_category_filter = "clothing"
        else:
            self.scene.backpack_category_filter = category_key
        self.scene.backpack_scroll_y = 0.0
        self.scene.refresh_items()

    def _on_tokens_changed(self, val: int):
        self.inventory_manager.tokens = val
        self._update_title()

    def _on_xp_changed(self, val: float):
        self.inventory_manager.xp = val
        self._update_title()

    def _on_health_changed(self, val: float):
        self.inventory_manager.player_health = val
        self._update_title()

    def _on_item_moved(self, guid: str, new_slot_id: int):
        self._update_title()

    def _on_item_deleted(self, guid: str):
        self._update_title()

    def _update_title(self):
        filename = self.inventory_manager.current_filepath.name if self.inventory_manager.current_filepath else "Unbenannt"
        mod = " *" if self.inventory_manager.is_modified else ""
        self.setWindowTitle(f"theHunter: Primal - Savegame Inventory Editor - [{filename}{mod}]")

    def _update_header_stats(self):
        self.spn_tokens.blockSignals(True)
        self.spn_xp.blockSignals(True)
        self.spn_health.blockSignals(True)

        self.spn_tokens.setValue(self.inventory_manager.tokens)
        self.spn_xp.setValue(self.inventory_manager.xp)
        self.spn_health.setValue(self.inventory_manager.player_health)

        self.spn_tokens.blockSignals(False)
        self.spn_xp.blockSignals(False)
        self.spn_health.blockSignals(False)

    def _load_savegame(self, filepath: Path):
        try:
            self.inventory_manager.load_file(filepath)
            self._update_header_stats()
            self.scene.refresh_items()
            self._update_title()
            self.statusBar().showMessage(
                f"Geladen: {filepath} ({len(self.inventory_manager.items)} Items im Inventar)", 5000
            )
        except Exception as e:
            QMessageBox.critical(self, "Fehler beim Laden", f"Die Datei konnte nicht geladen werden:\n{e}")

    def _prompt_open_file(self):
        default_dir = ""
        steam_save = find_steam_savegame()
        if steam_save:
            default_dir = str(steam_save.parent)

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Savegame-Datei öffnen",
            default_dir,
            "theHunter: Primal Savegame (*.sav *.json *.txt);;Alle Dateien (*.*)"
        )
        if path:
            self._load_savegame(Path(path))

    def _load_steam_savegame(self):
        steam_save = find_steam_savegame()
        if steam_save and steam_save.exists():
            self._load_savegame(steam_save)
        else:
            QMessageBox.warning(
                self,
                "Steam-Savegame nicht gefunden",
                "Das Savegame im Standard Steam-Pfad konnte nicht automatisch gefunden werden.\n"
                "Bitte wähle die Datei manuell über 'Datei -> Öffnen...' aus."
            )

    def _save_file(self):
        if not self.inventory_manager.current_filepath:
            self._save_file_as()
            return
        try:
            saved_path = self.inventory_manager.save_file()
            self._update_title()
            self.statusBar().showMessage(f"✓ Erfolgreich gespeichert: {saved_path} (Backup erstellt)", 5000)
            QMessageBox.information(
                self,
                "Gespeichert",
                f"Inventar erfolgreich in Savegame gespeichert!\n\nDatei: {saved_path}\n"
                f"Ein automatisches Sicherheits-Backup (.bak_...) wurde erstellt."
            )
        except Exception as e:
            QMessageBox.critical(self, "Fehler beim Speichern", f"Fehler beim Speichern:\n{e}")

    def _save_file_as(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Savegame speichern unter...",
            str(self.inventory_manager.current_filepath or ""),
            "Savegame (*.sav);;JSON-Datei (*.json);;Alle Dateien (*.*)"
        )
        if path:
            try:
                saved_path = self.inventory_manager.save_file(target_path=path)
                self._update_title()
                self.statusBar().showMessage(f"✓ Gespeichert unter: {saved_path}", 5000)
            except Exception as e:
                QMessageBox.critical(self, "Fehler beim Speichern", f"Fehler beim Speichern:\n{e}")

    def _reload_file(self):
        if self.inventory_manager.current_filepath:
            self._load_savegame(self.inventory_manager.current_filepath)

    def _open_add_item_dialog(self):
        dlg = ItemPickerDialog(self)
        if dlg.exec():
            item_id = dlg.selected_item_id
            target_slot = dlg.selected_slot
            health = dlg.selected_health

            if item_id:
                new_item = self.inventory_manager.add_item(item_id, target_slot, health)
                self.scene.refresh_items()
                self._update_title()
                self.statusBar().showMessage(
                    f"✓ Item '{new_item.display_name}' zu Slot {target_slot} hinzugefügt.", 4000
                )

    def showEvent(self, event):
        super().showEvent(event)
        self.view.fit_scene_in_view()
