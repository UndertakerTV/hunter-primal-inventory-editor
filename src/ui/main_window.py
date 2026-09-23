"""
Main Window for theHunter: Primal Savegame Inventory Editor.
"""
from pathlib import Path
from PyQt6.QtCore import QPointF, QSize, Qt
from PyQt6.QtGui import QAction, QFont, QIcon, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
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
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
    QWidgetAction
)
from ..config import CLOTHING_SETS, find_steam_savegame
from ..core.inventory_manager import InventoryManager
from .canvas_scene import CanvasScene
from .canvas_view import CanvasView
from .character_select_view import CharacterSelectView
from .item_catalog_drawer import ItemCatalogDrawer
from .map_view import MapView
from .outfit_menu import OutfitMenu, OutfitRowWidget
from .player_world_view import PlayerWorldSettingsView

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
        class HeaderBar(QFrame):
            def minimumSizeHint(self):
                return QSize(600, 36)

        header_frame = HeaderBar()
        header_frame.setStyleSheet("background-color: #15191F; border-bottom: 1px solid #232832; padding: 4px;")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(15, 3, 15, 3)

        # Navigation Tabs: [ 🎒 Inventar ] [ 👤 Charakter ] [ 🗺 Karte & Spawnpunkte ] [ ⚙️ Spieler & Welt ]
        self.nav_button_group = QButtonGroup(self)
        self.nav_button_group.setExclusive(True)

        self.btn_nav_inventory = QPushButton("🎒  Inventar")
        self.btn_nav_inventory.setCheckable(True)
        self.btn_nav_inventory.setChecked(True)
        self.btn_nav_inventory.setToolTip("Zu Inventar & Ausrüstung wechseln (Ctrl+1)")
        self.nav_button_group.addButton(self.btn_nav_inventory)

        self.btn_nav_character = QPushButton("👤  Charakter")
        self.btn_nav_character.setCheckable(True)
        self.btn_nav_character.setChecked(False)
        self.btn_nav_character.setToolTip("Zur Charakterauswahl wechseln (Ctrl+2)")
        self.nav_button_group.addButton(self.btn_nav_character)

        self.btn_nav_map = QPushButton("🗺  Karte && Spawnpunkte")
        self.btn_nav_map.setCheckable(True)
        self.btn_nav_map.setChecked(False)
        self.btn_nav_map.setToolTip("Zur Weltkarte & Spawnpunkt-Auswahl wechseln (Ctrl+3)")
        self.nav_button_group.addButton(self.btn_nav_map)

        self.btn_nav_player_world = QPushButton("⚙️  Spieler && Welt")
        self.btn_nav_player_world.setCheckable(True)
        self.btn_nav_player_world.setChecked(False)
        self.btn_nav_player_world.setToolTip("Zu Spieler- & Welteinstellungen wechseln (Ctrl+4)")
        self.nav_button_group.addButton(self.btn_nav_player_world)

        nav_btn_style = """
            QPushButton {
                background-color: #1A1F27;
                color: #8C9BB0;
                border: 1px solid #2B3340;
                border-radius: 3px;
                padding: 4px 14px;
                font-family: 'Segoe UI';
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #242C38;
                color: #ECEFF4;
                border-color: #4C5E78;
            }
            QPushButton:checked {
                background-color: #1F2836;
                color: #5DADE2;
                border: 1px solid #3A628A;
            }
        """
        self.btn_nav_inventory.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self.btn_nav_inventory.setStyleSheet(nav_btn_style)

        self.btn_nav_character.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self.btn_nav_character.setStyleSheet(nav_btn_style)

        self.btn_nav_map.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self.btn_nav_map.setStyleSheet(nav_btn_style)

        self.btn_nav_player_world.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        self.btn_nav_player_world.setStyleSheet(nav_btn_style)

        self.btn_nav_inventory.clicked.connect(lambda: self._switch_page("inventory"))
        self.btn_nav_character.clicked.connect(lambda: self._switch_page("character"))
        self.btn_nav_map.clicked.connect(lambda: self._switch_page("map"))
        self.btn_nav_player_world.clicked.connect(lambda: self._switch_page("player_world"))

        header_layout.addWidget(self.btn_nav_inventory)
        header_layout.addSpacing(6)
        header_layout.addWidget(self.btn_nav_character)
        header_layout.addSpacing(6)
        header_layout.addWidget(self.btn_nav_map)
        header_layout.addSpacing(6)
        header_layout.addWidget(self.btn_nav_player_world)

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
                padding: 4px 10px;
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

        header_layout.addSpacing(8)

        # Clear Entire Inventory Button
        self.btn_clear_inventory = QPushButton("🗑 Inventar leeren")
        self.btn_clear_inventory.setToolTip("Gesamtes Inventar (Ausrüstung, Kleidung, Rucksack) leeren")
        self.btn_clear_inventory.setStyleSheet("""
            QPushButton {
                background-color: #221D22;
                color: #E06C75;
                border: 1px solid #4D2628;
                border-radius: 3px;
                padding: 4px 10px;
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

        # Stacked Widget for Page Switching (Page 0: Inventory, Page 1: Character Select)
        self.stack = QStackedWidget(self)

        # Page 0: Inventory Container (Canvas View + Edge Toggle Flap + Catalog Drawer)
        self.inventory_page = QWidget()
        inventory_layout = QHBoxLayout(self.inventory_page)
        inventory_layout.setContentsMargins(0, 0, 0, 0)
        inventory_layout.setSpacing(0)

        inventory_layout.addWidget(self.view, 1)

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
        inventory_layout.addWidget(self.btn_edge_toggle)

        # Alias for backwards-compatibility
        self.btn_toggle_catalog = self.btn_edge_toggle

        self.catalog_drawer = ItemCatalogDrawer(self)
        self.catalog_drawer.setVisible(False)
        inventory_layout.addWidget(self.catalog_drawer)

        self.stack.addWidget(self.inventory_page)

        # Page 1: Character Select View
        self.character_view = CharacterSelectView(self.inventory_manager, self)
        self.stack.addWidget(self.character_view)

        # Page 2: World Map & Spawn Points View
        self.map_view = MapView(self)
        self.map_view.camp_selected.connect(self._on_camp_preview)
        self.map_view.spawn_committed.connect(self._on_spawn_point_committed)
        self.map_view.fog_mode_selected.connect(self._on_map_fog_mode_selected)
        self.map_view.reveal_map_requested.connect(self._on_map_reveal_all)
        self.map_view.reset_fog_requested.connect(self._on_map_reset_fog)
        self.stack.addWidget(self.map_view)

        # Page 3: Player & World Settings View
        self.player_world_view = PlayerWorldSettingsView(self.inventory_manager, self)
        self.player_world_view.data_changed.connect(self._on_player_world_data_changed)
        self.stack.addWidget(self.player_world_view)

        main_layout.addWidget(self.stack, 1)

        # Keyboard shortcuts for fast page switching
        act_nav_inv = QAction(self)
        act_nav_inv.setShortcut(QKeySequence("Ctrl+1"))
        act_nav_inv.triggered.connect(lambda: self._switch_page("inventory"))
        self.addAction(act_nav_inv)

        act_nav_char = QAction(self)
        act_nav_char.setShortcut(QKeySequence("Ctrl+2"))
        act_nav_char.triggered.connect(lambda: self._switch_page("character"))
        self.addAction(act_nav_char)

        act_nav_map = QAction(self)
        act_nav_map.setShortcut(QKeySequence("Ctrl+3"))
        act_nav_map.triggered.connect(lambda: self._switch_page("map"))
        self.addAction(act_nav_map)

        act_nav_pw = QAction(self)
        act_nav_pw.setShortcut(QKeySequence("Ctrl+4"))
        act_nav_pw.triggered.connect(lambda: self._switch_page("player_world"))
        self.addAction(act_nav_pw)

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
        self.character_view.avatar_changed.connect(self._on_avatar_changed)
        self.player_world_view.data_changed.connect(self._on_player_world_data_changed)

    def _switch_page(self, page_name: str):
        if page_name == "inventory":
            self.stack.setCurrentIndex(0)
            self.btn_nav_inventory.setChecked(True)
            self.view.fit_scene_in_view()
        elif page_name == "character":
            self.stack.setCurrentIndex(1)
            self.btn_nav_character.setChecked(True)
            self.character_view.update_selection_from_manager()
        elif page_name == "map":
            self.stack.setCurrentIndex(2)
            self.btn_nav_map.setChecked(True)
            self.map_view.fit_island_in_view()
        elif page_name == "player_world":
            self.stack.setCurrentIndex(3)
            self.btn_nav_player_world.setChecked(True)
            self.player_world_view.update_view_from_manager()

    def _on_camp_preview(self, camp: dict):
        """Preview selection: user clicked a camp on the map. Savegame is NOT modified."""
        camp_name = camp.get("name", "Lager")
        cat = camp.get("category", "")
        self.statusBar().showMessage(
            f"Vorschau Spawnpunkt: '{camp_name}' ({cat}) — Klicke '[ 📍 Als Spawnpunkt festlegen ]' zum Speichern.",
            4000
        )

    def _on_spawn_point_committed(self, camp: dict):
        """Actively commit and write the spawn coordinates directly to the savegame file on disk."""
        if not self.inventory_manager.current_filepath:
            QMessageBox.warning(self, "Kein Savegame geladen", "Bitte öffne zuerst ein Savegame (tHPsave.sav).")
            return

        x = float(camp.get("ingame_x", 0.0))
        y_save = float(camp.get("ingame_z", 205.0) + 1.5)  # Altitude
        z_save = float(camp.get("ingame_y", 0.0))          # North/South

        # 1. Update ONLY coordinates in the loaded savegame
        self.inventory_manager.set_player_spawn(x=x, y=y_save, z=z_save)

        # 2. Directly save to disk (overwrite savegame file)
        try:
            self.inventory_manager.save_file()
        except Exception as e:
            QMessageBox.critical(self, "Fehler beim Speichern", f"Spawnpunkt konnte nicht gespeichert werden:\n{e}")
            return

        # 3. Re-read saved position from file
        pos = self.inventory_manager.player_position
        if pos:
            # 4. Immediately move green player marker to the new camp coordinates
            self.map_view.set_player_marker_position(pos["x"], pos["z"])

        # 5. Visual feedback on button (green for 2 seconds: '✓  Spawnpunkt gespeichert!')
        self.map_view.show_spawn_confirmed()

        # 6. Status bar & title update
        self._update_title()
        camp_name = camp.get("name", "Lager")
        self.statusBar().showMessage(
            f"✓ Spawnpunkt erfolgreich auf '{camp_name}' gespeichert.",
            5000
        )

    def _on_camp_selected(self, camp: dict):
        self._on_camp_preview(camp)

    def _on_map_fog_mode_selected(self, mode: str):
        self.inventory_manager.set_fog_mode(mode)
        self.player_world_view.update_view_from_manager()
        self.map_view.set_fog_mode(mode)
        self._update_title()
        if mode == "island":
            self.statusBar().showMessage("🏝 Insel-Modus aktiviert: 100% organische Land-Aufdeckung ohne Kanten.", 4000)
        elif mode == "box":
            self.statusBar().showMessage("📦 Voll-Raster-Modus aktiviert: 64x64 Box (alle 4096 Zellen aufgedeckt).", 4000)
        elif mode == "reset":
            self.statusBar().showMessage("🌫 Nebel-Modus aktiviert: Karte auf 0% zurückgesetzt.", 4000)

    def _on_map_reveal_all(self):
        self._on_map_fog_mode_selected("island")

    def _on_map_reset_fog(self):
        self._on_map_fog_mode_selected("reset")

    def _on_avatar_changed(self, char_id: int):
        self._update_title()
        self.statusBar().showMessage(f"Charakter geändert: ID {char_id}", 4000)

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

    @property
    def spn_tokens(self) -> QSpinBox:
        return self.player_world_view.spn_tokens

    @property
    def spn_xp(self) -> QDoubleSpinBox:
        return self.player_world_view.spn_xp

    @property
    def spn_health(self) -> QDoubleSpinBox:
        return self.player_world_view.spn_health

    @property
    def spn_rocks(self) -> QSpinBox:
        return self.player_world_view.spn_rocks

    def _on_player_world_data_changed(self):
        mode = self.inventory_manager.get_active_fog_mode()
        self.map_view.set_fog_mode(mode)
        self._update_title()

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
        self.player_world_view.update_view_from_manager()

    def _load_savegame(self, filepath: Path):
        try:
            self.inventory_manager.load_file(filepath)
            self._update_header_stats()
            self.scene.refresh_items()
            self.character_view.set_selected_avatar(self.inventory_manager.avatar)
            self._update_title()

            # Update map view with current player position / closest camp
            pos = self.inventory_manager.player_position
            if pos:
                self.map_view.set_active_camp_by_coordinates(pos["x"], pos["z"])
            else:
                self.map_view.clear_player_marker()

            # Sync map view fog mode
            fog_mode = self.inventory_manager.get_active_fog_mode()
            self.map_view.set_fog_mode(fog_mode)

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
