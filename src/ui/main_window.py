"""
Main Window for theHunter: Primal Savegame Inventory Editor.
"""
from pathlib import Path
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QAction, QFont, QIcon, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
    QWidgetAction
)
from ..config import CLOTHING_SETS, find_steam_savegame
from ..core.inventory_manager import InventoryManager
from .canvas_scene import CanvasScene
from .canvas_view import CanvasView
from .item_catalog_drawer import ItemCatalogDrawer
from .outfit_menu import OutfitMenu, OutfitRowWidget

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

        header_layout.addSpacing(20)

        # Steine (Rocks)
        header_layout.addWidget(QLabel("<b>Steine (Rocks):</b>"))
        self.spn_rocks = QSpinBox()
        self.spn_rocks.setRange(0, 999999999)
        self.spn_rocks.valueChanged.connect(self._on_rocks_changed)
        header_layout.addWidget(self.spn_rocks)

        header_layout.addStretch()

        # Presets Button
        self.btn_presets = QPushButton("⚡ Presets ▾")
        self.btn_presets.setToolTip("Preset-Manager: Komplette Loadouts speichern & laden")
        self.btn_presets.setStyleSheet("""
            QPushButton {
                background-color: #1F2836;
                color: #88C0D0;
                border: 1px solid #35495E;
                border-radius: 3px;
                padding: 3px 10px;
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
        self.btn_presets.clicked.connect(self._show_header_presets_menu)
        header_layout.addWidget(self.btn_presets)

        header_layout.addSpacing(10)

        # Clear Entire Inventory Button
        self.btn_clear_inventory = QPushButton("🗑 Inventar leeren")
        self.btn_clear_inventory.setToolTip("Gesamtes Inventar (Ausrüstung, Kleidung, Rucksack) leeren")
        self.btn_clear_inventory.setStyleSheet("""
            QPushButton {
                background-color: #221D22;
                color: #E06C75;
                border: 1px solid #4D2628;
                border-radius: 3px;
                padding: 3px 8px;
                font-family: 'Segoe UI';
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #381E22;
                color: #FF858F;
                border: 1px solid #C0392B;
            }
        """)
        self.btn_clear_inventory.clicked.connect(self._clear_entire_inventory)
        header_layout.addWidget(self.btn_clear_inventory)

        main_layout.addWidget(header_frame)

        # Content area: Canvas View + Subtle Edge Toggle Flap + Collapsible Catalog Drawer
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        content_layout.addWidget(self.view, 1)

        self.btn_edge_toggle = QPushButton("◀\n\nK\nA\nT\nA\nL\nO\nG")
        self.btn_edge_toggle.setFixedWidth(24)
        self.btn_edge_toggle.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.btn_edge_toggle.setCheckable(True)
        self.btn_edge_toggle.setChecked(False)
        self.btn_edge_toggle.setToolTip("Item-Katalog Seitenleiste ein-/ausblenden (F2)")
        self.btn_edge_toggle.clicked.connect(self._toggle_catalog)
        self.btn_edge_toggle.setStyleSheet("""
            QPushButton {
                background-color: #161A20;
                color: #8C9BB0;
                border: none;
                border-left: 1px solid #282E39;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 9px;
                padding: 4px 0px;
            }
            QPushButton:hover {
                background-color: #242C38;
                color: #5DADE2;
            }
            QPushButton:checked {
                background-color: #1F2836;
                color: #5DADE2;
                border-left: 1px solid #3A4B62;
            }
        """)
        content_layout.addWidget(self.btn_edge_toggle)

        # Alias for backwards-compatibility
        self.btn_toggle_catalog = self.btn_edge_toggle

        self.catalog_drawer = ItemCatalogDrawer(self)
        self.catalog_drawer.setVisible(False)
        content_layout.addWidget(self.catalog_drawer)

        main_layout.addLayout(content_layout, 1)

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

        act_toggle_catalog = QAction("Item-Katalog ein-/ausblenden", self)
        act_toggle_catalog.setShortcut(QKeySequence("F2"))
        act_toggle_catalog.triggered.connect(self._toggle_catalog)
        menu_edit.addAction(act_toggle_catalog)
        self.act_toggle_catalog = act_toggle_catalog

        menu_edit.addSeparator()

        # Presets Submenu
        self.menu_presets = menu_edit.addMenu("Presets")
        self.menu_load_preset = self.menu_presets.addMenu("Preset laden")
        self.menu_presets.aboutToShow.connect(self._update_presets_menu)

        act_save_preset = QAction("Aktuelles Layout als Preset speichern...", self)
        act_save_preset.triggered.connect(self._save_preset_dialog)
        self.menu_presets.addAction(act_save_preset)

        act_delete_preset = QAction("Preset löschen...", self)
        act_delete_preset.triggered.connect(self._delete_preset_dialog)
        self.menu_presets.addAction(act_delete_preset)

        # Outfits / Sets Submenu
        self.menu_outfits = menu_edit.addMenu("Outfits / Kleidungssets")
        self.act_move_clothing_to_bp = QAction("Vorherige Kleidung in Rucksack verschieben", self)
        self.act_move_clothing_to_bp.setCheckable(True)
        self.act_move_clothing_to_bp.setChecked(True)
        self.menu_outfits.aboutToShow.connect(self._update_menubar_outfits_menu)
        self._update_menubar_outfits_menu()

        menu_edit.addSeparator()

        act_clear_inventory = QAction("Gesamtes Inventar leeren...", self)
        act_clear_inventory.setShortcut(QKeySequence("Ctrl+Shift+Delete"))
        act_clear_inventory.triggered.connect(self._clear_entire_inventory)
        menu_edit.addAction(act_clear_inventory)

        menu_edit.addSeparator()

        act_reload = QAction("Neu laden (Änderungen verwerfen)", self)
        act_reload.setShortcut(QKeySequence.StandardKey.Refresh)
        act_reload.triggered.connect(self._reload_file)
        menu_edit.addAction(act_reload)

    def _connect_signals(self):
        self.scene.tab_changed.connect(self._on_scene_tab_changed)
        self.scene.status_message.connect(self.statusBar().showMessage)
        self.scene.item_moved.connect(self._on_item_moved)
        self.scene.item_deleted.connect(self._on_item_deleted)
        self.scene.request_outfit_menu.connect(self._show_outfit_menu)
        self.catalog_drawer.item_spawn_requested.connect(self.scene.spawn_item_auto)
        self.catalog_drawer.drawer_closed.connect(self._on_catalog_closed)

    def _toggle_catalog(self):
        is_visible = not self.catalog_drawer.isVisible()
        self.catalog_drawer.setVisible(is_visible)
        self.btn_edge_toggle.setChecked(is_visible)
        self.btn_edge_toggle.setText("▶\n\nK\nA\nT\nA\nL\nO\nG" if is_visible else "◀\n\nK\nA\nT\nA\nL\nO\nG")
        self.view.fit_scene_in_view()

    def _on_catalog_closed(self):
        self.btn_edge_toggle.setChecked(False)
        self.btn_edge_toggle.setText("◀\n\nK\nA\nT\nA\nL\nO\nG")
        self.view.fit_scene_in_view()

    def _on_scene_tab_changed(self, tab: str):
        pass

    def _on_tokens_changed(self, val: int):
        self.inventory_manager.tokens = val
        self._update_title()

    def _on_xp_changed(self, val: float):
        self.inventory_manager.xp = val
        self._update_title()

    def _on_health_changed(self, val: float):
        self.inventory_manager.player_health = val
        self._update_title()

    def _on_rocks_changed(self, val: int):
        self.inventory_manager.rocks = val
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
        self.spn_rocks.blockSignals(True)

        self.spn_tokens.setValue(self.inventory_manager.tokens)
        self.spn_xp.setValue(self.inventory_manager.xp)
        self.spn_health.setValue(self.inventory_manager.player_health)
        self.spn_rocks.setValue(self.inventory_manager.rocks)

        self.spn_tokens.blockSignals(False)
        self.spn_xp.blockSignals(False)
        self.spn_health.blockSignals(False)
        self.spn_rocks.blockSignals(False)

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

    def _clear_entire_inventory(self):
        """Prompt user with safety question and clear all items from inventory upon confirmation."""
        reply = QMessageBox.question(
            self,
            "Inventar leeren",
            "Möchtest du wirklich alle Items aus Ausrüstung, Kleidung und Rucksack unwiderruflich löschen?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.inventory_manager.clear_inventory()
            self.scene.refresh_items()
            self._update_title()
            self.statusBar().showMessage("✓ Gesamtes Inventar wurde geleert.", 4000)

    def _show_header_presets_menu(self):
        """Display popup menu for Presets under the header button."""
        menu = QMenu(self)
        load_menu = menu.addMenu("Preset laden")
        self._populate_preset_menu(load_menu)

        act_save = menu.addAction("Aktuelles Layout als Preset speichern...")
        act_save.triggered.connect(self._save_preset_dialog)

        act_del = menu.addAction("Preset löschen...")
        act_del.triggered.connect(self._delete_preset_dialog)

        btn_pos = self.btn_presets.mapToGlobal(self.btn_presets.rect().bottomLeft())
        menu.exec(btn_pos)

    def _update_presets_menu(self):
        """Refresh the 'Preset laden' submenu in the main menubar."""
        self._populate_preset_menu(self.menu_load_preset)

    def _populate_preset_menu(self, menu: QMenu):
        """Populate a given QMenu with available presets from presets.json."""
        menu.clear()
        presets = self.inventory_manager.get_presets()
        if not presets:
            act_none = menu.addAction("Keine Presets vorhanden")
            act_none.setEnabled(False)
        else:
            for preset_name in sorted(presets.keys()):
                desc = presets[preset_name].get("description", "")
                action_text = f"{preset_name}  ({desc})" if desc else preset_name
                act = menu.addAction(action_text)
                act.triggered.connect(lambda checked=False, name=preset_name: self._load_preset(name))

    def _load_preset(self, name: str):
        """Confirm and load a preset into inventory."""
        reply = QMessageBox.question(
            self,
            "Preset laden",
            f"Möchtest du das Preset '{name}' laden?\n\nDas aktuelle Inventar wird dadurch ersetzt.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.inventory_manager.load_preset(name):
                self.scene.refresh_items()
                self._update_title()
                self.statusBar().showMessage(f"✓ Preset '{name}' erfolgreich geladen ({len(self.inventory_manager.items)} Items).", 4000)
            else:
                QMessageBox.warning(self, "Fehler", f"Preset '{name}' konnte nicht geladen werden.")

    def _save_preset_dialog(self):
        """Prompt for a preset name and save the current inventory layout."""
        name, ok = QInputDialog.getText(
            self,
            "Preset speichern",
            "Gib einen Namen für das Preset ein:\n(z. B. 'Sniper Loadout', 'Bogen-Jagd', 'Volle Kampfausrüstung')"
        )
        if ok and name.strip():
            preset_name = name.strip()
            count = len(self.inventory_manager.items)
            desc = f"{count} Items"
            if self.inventory_manager.save_preset(preset_name, desc):
                self.statusBar().showMessage(f"✓ Preset '{preset_name}' erfolgreich gespeichert.", 4000)
                QMessageBox.information(
                    self,
                    "Preset gespeichert",
                    f"Das Preset '{preset_name}' ({count} Items) wurde erfolgreich gespeichert."
                )

    def _delete_preset_dialog(self):
        """Prompt to pick and delete a preset."""
        presets = self.inventory_manager.get_presets()
        if not presets:
            QMessageBox.information(self, "Preset löschen", "Es sind keine Presets zum Löschen vorhanden.")
            return

        names = sorted(presets.keys())
        item, ok = QInputDialog.getItem(
            self,
            "Preset löschen",
            "Wähle ein Preset zum Löschen aus:",
            names,
            0,
            False
        )
        if ok and item:
            reply = QMessageBox.question(
                self,
                "Preset löschen bestätigen",
                f"Möchtest du das Preset '{item}' wirklich unwiderruflich löschen?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                if self.inventory_manager.delete_preset(item):
                    self.statusBar().showMessage(f"✓ Preset '{item}' gelöscht.", 4000)

    def _apply_clothing_set(self, set_name: str):
        """Apply a complete clothing set to the 6 clothing slots."""
        if self.scene.active_tab != "clothing":
            self.scene.switch_tab("clothing")

        move_to_bp = self.act_move_clothing_to_bp.isChecked() if hasattr(self, "act_move_clothing_to_bp") else True
        equipped = self.inventory_manager.apply_clothing_set(
            set_name,
            move_displaced_to_backpack=move_to_bp
        )
        self.scene.refresh_items()
        self._update_title()
        self.statusBar().showMessage(f"✓ Outfit '{set_name}' ({len(equipped)} Teile) angelegt.", 4000)

    def _update_menubar_outfits_menu(self):
        """Populate the menubar Outfits menu with visual set preview rows."""
        self.menu_outfits.clear()
        active_set = self.inventory_manager.get_active_clothing_set()
        for set_key, set_def in CLOTHING_SETS.items():
            row = OutfitRowWidget(
                set_key=set_key,
                set_def=set_def,
                is_active=(active_set == set_key),
                parent=self.menu_outfits
            )
            row.outfit_selected.connect(lambda k: (self.menu_outfits.close(), self._apply_clothing_set(k)))
            act = QWidgetAction(self.menu_outfits)
            act.setDefaultWidget(row)
            self.menu_outfits.addAction(act)

        self.menu_outfits.addSeparator()
        self.menu_outfits.addAction(self.act_move_clothing_to_bp)

    def _show_outfit_menu(self, scene_pos: QPointF):
        """Popup the visual 1-click outfit selection menu with in-game icon previews at scene coordinate."""
        active_set = self.inventory_manager.get_active_clothing_set()
        move_to_bp = self.act_move_clothing_to_bp.isChecked() if hasattr(self, "act_move_clothing_to_bp") else True

        menu = OutfitMenu(
            active_set=active_set,
            move_to_bp_checked=move_to_bp,
            on_select=self._apply_clothing_set,
            on_toggle_bp=lambda checked: self.act_move_clothing_to_bp.setChecked(checked) if hasattr(self, "act_move_clothing_to_bp") else None,
            parent=self
        )

        view_pos = self.view.mapFromScene(scene_pos)
        global_pos = self.view.mapToGlobal(view_pos)
        menu.exec(global_pos)

    def showEvent(self, event):
        super().showEvent(event)
        self.view.fit_scene_in_view()
