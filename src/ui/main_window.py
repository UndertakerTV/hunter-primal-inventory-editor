"""
Main Window for theHunter: Primal Savegame Inventory Editor.
Coordinates top navigation, canvas view, character select, world map, and player settings.
"""
from pathlib import Path
from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)
from PyQt6.QtGui import QIcon

from ..config import (
    APP_ICON_PATH,
    CLOTHING_SETS,
    DEFAULT_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    find_all_steam_savegames,
    find_steam_savegame,
    get_active_steam_user,
    resource_path,
)
from ..core.inventory_manager import InventoryManager
from ..utils.window_utils import enable_dark_title_bar
from .canvas_scene import CanvasScene
from .canvas_view import CanvasView
from .character_select_view import CharacterSelectView
from .cheats_view import CheatsView
from .dialogs import (
    populate_preset_menu,
    prompt_clear_inventory,
    prompt_delete_preset,
    prompt_load_preset,
    prompt_save_preset,
    prompt_select_steam_save,
)
from .item_catalog_drawer import ItemCatalogDrawer
from .map_view import MapView
from .navigation_bar import NavigationBar
from .outfit_menu import OutfitMenu, OutfitRowWidget
from .player_world_view import PlayerWorldSettingsView
from .theme import (
    ACCENT,
    BG_ELEVATED,
    BG_SURFACE,
    BORDER_DEFAULT,
    BORDER_STRONG,
    FONT_UI,
    INK_PRIMARY,
    INK_SECONDARY,
    build_main_stylesheet,
)

DARK_STYLESHEET = build_main_stylesheet()


class MainWindow(QMainWindow):
    """Main application window for theHunter: Primal Savegame Editor."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("theHunter: Primal - Savegame Inventory Editor")
        self.resize(DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)
        self.setStyleSheet(DARK_STYLESHEET)

        if APP_ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(APP_ICON_PATH)))

        self.inventory_manager = InventoryManager()

        self.scene = CanvasScene(self.inventory_manager, self)
        self.view = CanvasView(self.scene, self)

        self._init_ui()
        self._init_menu()
        self._connect_signals()

        initial_save = self._resolve_initial_savegame()
        if initial_save and initial_save.exists():
            self._load_savegame(initial_save)

        pid = self.inventory_manager.is_game_running()
        if pid:
            self._try_load_live_inventory(pid, silent=True)

        if not self.inventory_manager.live_mode and not self.inventory_manager.current_filepath:
            self.statusBar().showMessage("Bereit. Öffne eine tHPsave.sav Datei über Datei -> Öffnen...")

        self._live_sync_timer = QTimer(self)
        self._live_sync_timer.setInterval(1500)
        self._live_sync_timer.timeout.connect(self._poll_live_inventory)
        self._live_sync_timer.start()

        # Non-blocking floating toast notification for Save feedback (no modal popup)
        self._toast_label = QLabel(self)
        self._toast_label.setVisible(False)
        self._toast_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._toast_label.hide)

    def _show_toast(self, message: str, accent: str = "live", duration_ms: int = 2800):
        """Show a non-blocking toast banner in the bottom-right corner of the window."""
        from ..theme import ACCENT, ACCENT_BORDER, ACCENT_SOFT, INK_PRIMARY, LIVE_BORDER, LIVE_HOVER, LIVE_SOFT, OK, OK_BORDER, OK_SOFT

        if accent == "ok":
            bg, fg, bd = OK_SOFT, OK, OK_BORDER
        elif accent == "amber":
            bg, fg, bd = ACCENT_SOFT, ACCENT, ACCENT_BORDER
        else:
            bg, fg, bd = LIVE_SOFT, LIVE_HOVER, LIVE_BORDER

        self._toast_label.setText(message)
        self._toast_label.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border: 1px solid {bd};"
            f"border-radius: 5px; padding: 8px 14px; font-family: 'Segoe UI'; font-size: 12px; font-weight: 600;"
        )
        self._toast_label.adjustSize()
        x = max(16, self.width() - self._toast_label.width() - 20)
        y = max(54, self.height() - self._toast_label.height() - 34)
        self._toast_label.move(x, y)
        self._toast_label.raise_()
        self._toast_label.show()
        self._toast_timer.start(duration_ms)

    def _resolve_initial_savegame(self) -> Path | None:
        """
        Locate the savegame to load on startup:
        1. If 1 savegame exists under Steam userdata: return it directly.
        2. If MULTIPLE exist:
           a) Primary: match the currently logged in Steam user via Windows Registry (ActiveUser).
           b) Fallback: if active user is unclear or not found, prompt the user with a selection dialog.
        """
        savegames = find_all_steam_savegames()
        if not savegames:
            return None
        if len(savegames) == 1:
            return savegames[0]

        active_user = get_active_steam_user()
        if active_user:
            match = next((s for s in savegames if s.parent.parent.parent.name == str(active_user)), None)
            if match:
                return match

        # If active user is unclear or Steam is offline, present a selection dialog
        return prompt_select_steam_save(savegames, parent=self)

    def _init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Top Navigation Bar (4 tabs + context-aware inventory actions + status)
        self.nav_bar = NavigationBar(self)
        self.nav_bar.page_switch_requested.connect(self._switch_page)
        self.nav_bar.presets_menu_requested.connect(self._show_header_presets_menu)
        self.nav_bar.clear_inventory_requested.connect(self._clear_entire_inventory)
        self.nav_bar.save_requested.connect(self._save_file)
        main_layout.addWidget(self.nav_bar)

        # Direct button references for backwards-compatibility
        self.nav_button_group = self.nav_bar.nav_button_group
        self.btn_nav_inventory = self.nav_bar.btn_nav_inventory
        self.btn_nav_map = self.nav_bar.btn_nav_map
        self.btn_nav_profile = self.nav_bar.btn_nav_profile
        self.btn_nav_character = self.nav_bar.btn_nav_profile
        self.btn_nav_player_world = self.nav_bar.btn_nav_profile
        self.btn_nav_cheats = self.nav_bar.btn_nav_cheats
        self.btn_presets = self.nav_bar.btn_presets
        self.btn_clear_inventory = self.nav_bar.btn_clear_inventory

        # Stacked Pages (4 tabs: Inventory, Map, Profile, Live-Cheats)
        self.stack = QStackedWidget(self)

        # Page 0: Inventory
        self.inventory_page = QWidget()
        inv_layout = QHBoxLayout(self.inventory_page)
        inv_layout.setContentsMargins(0, 0, 0, 0)
        inv_layout.setSpacing(0)
        inv_layout.addWidget(self.view, 1)

        self.btn_edge_toggle = QPushButton("◀\n\nK\nA\nT\nA\nL\nO\nG")
        self.btn_edge_toggle.setFixedWidth(24)
        self.btn_edge_toggle.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.btn_edge_toggle.setCheckable(True)
        self.btn_edge_toggle.setChecked(False)
        self.btn_edge_toggle.setToolTip("Item-Katalog ein-/ausblenden (F2)")
        self.btn_edge_toggle.clicked.connect(self._toggle_catalog)
        self.btn_edge_toggle.setStyleSheet(f"""
            QPushButton {{
                background-color: {BG_SURFACE};
                color: {INK_SECONDARY};
                border: none;
                border-left: 1px solid {BORDER_DEFAULT};
                border-radius: 0px;
                font-family: {FONT_UI};
                font-weight: 600;
                font-size: 10px;
                padding: 0px;
            }}
            QPushButton:hover {{ background-color: {BG_ELEVATED}; color: {ACCENT}; }}
            QPushButton:checked {{ background-color: {BG_ELEVATED}; color: {ACCENT}; border-left: 2px solid {ACCENT}; }}
        """)
        inv_layout.addWidget(self.btn_edge_toggle)
        self.btn_toggle_catalog = self.btn_edge_toggle

        self.catalog_drawer = ItemCatalogDrawer(self)
        self.catalog_drawer.setVisible(False)
        inv_layout.addWidget(self.catalog_drawer)

        self.stack.addWidget(self.inventory_page)

        # Page 1: Map
        self.map_view = MapView(self)
        self.map_view.camp_selected.connect(self._on_camp_preview)
        self.map_view.spawn_committed.connect(self._on_spawn_point_committed)
        self.map_view.fog_mode_selected.connect(self._on_map_fog_mode_selected)
        self.map_view.reveal_map_requested.connect(self._on_map_reveal_all)
        self.map_view.reset_fog_requested.connect(self._on_map_reset_fog)
        self.stack.addWidget(self.map_view)

        # Page 2: Unified Profile (Character + Player Attributes + Blueprints + Savegame)
        self.player_world_view = PlayerWorldSettingsView(self.inventory_manager, self)
        self.profile_view = self.player_world_view
        self.character_view = self.player_world_view.character_view
        self.player_world_view.data_changed.connect(self._on_player_world_data_changed)
        self.stack.addWidget(self.player_world_view)

        # Page 3: Live-Cheats (AOB-Trainer)
        self.cheats_view = CheatsView(self)
        self.cheats_view.status_message.connect(self.statusBar().showMessage)
        self.map_view.set_proc_provider(lambda: self.cheats_view._proc)
        self.map_view.status_message.connect(self.statusBar().showMessage)
        self.player_world_view.set_proc_provider(lambda: self.cheats_view._proc)
        self.player_world_view.status_message.connect(self.statusBar().showMessage)
        self.stack.addWidget(self.cheats_view)

        main_layout.addWidget(self.stack, 1)

        # Keyboard shortcuts (4 tabs)
        shortcuts = [
            ("Ctrl+1", "inventory"),
            ("Ctrl+2", "map"),
            ("Ctrl+3", "profile"),
            ("Ctrl+4", "cheats"),
        ]
        for key, page in shortcuts:
            act = QAction(self)
            act.setShortcut(QKeySequence(key))
            act.triggered.connect(lambda _, p=page: self._switch_page(p))
            self.addAction(act)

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

        self.act_toggle_catalog = QAction("Item-Katalog ein-/ausblenden", self)
        self.act_toggle_catalog.setShortcut(QKeySequence("F2"))
        self.act_toggle_catalog.triggered.connect(self._toggle_catalog)
        menu_edit.addAction(self.act_toggle_catalog)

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

        # Outfits Submenu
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
        self.inventory_manager.add_modified_listener(lambda _m: self._update_title())
        self.scene.tab_changed.connect(lambda _: None)
        self.scene.status_message.connect(self.statusBar().showMessage)
        self.scene.item_moved.connect(lambda _g, _s: self._update_title())
        self.scene.item_deleted.connect(lambda _g: self._update_title())
        self.scene.request_outfit_menu.connect(self._show_outfit_menu)
        self.catalog_drawer.item_spawn_requested.connect(self.scene.spawn_item_auto)
        self.catalog_drawer.drawer_closed.connect(self._on_catalog_closed)
        self.character_view.avatar_changed.connect(self._on_avatar_changed)
        self.player_world_view.data_changed.connect(self._on_player_world_data_changed)

    def _switch_page(self, page_name: str):
        mapping = {
            "inventory": 0,
            "map": 1,
            "profile": 2,
            "character": 2,
            "player_world": 2,
            "cheats": 3,
        }
        idx = mapping.get(page_name, 0)
        self.stack.setCurrentIndex(idx)
        self.nav_bar.set_active_page(page_name)

        if idx == 0:
            self.view.fit_scene_in_view()
            self.scene.update_doll()
        elif idx == 1:
            self.map_view.fit_island_in_view()
        elif idx == 2:
            self.player_world_view.update_view_from_manager()

    def _on_camp_preview(self, camp: dict):
        camp_name = camp.get("name", "Lager")
        cat = camp.get("category", "")
        self.statusBar().showMessage(
            f"Vorschau Spawnpunkt: '{camp_name}' ({cat}) — Klicke '[ 📍 Als Spawnpunkt festlegen ]' zum Speichern.",
            4000
        )

    def _on_spawn_point_committed(self, camp: dict):
        if not self.inventory_manager.current_filepath:
            QMessageBox.warning(self, "Kein Savegame geladen", "Bitte öffne zuerst ein Savegame (tHPsave.sav).")
            return

        x = float(camp.get("ingame_x", 0.0))
        y_save = float(camp.get("ingame_z", 205.0) + 1.5)
        z_save = float(camp.get("ingame_y", 0.0))

        self.inventory_manager.set_player_spawn(x=x, y=y_save, z=z_save)

        try:
            self.inventory_manager.save_file()
        except Exception as e:
            QMessageBox.critical(self, "Fehler beim Speichern", f"Spawnpunkt konnte nicht gespeichert werden:\n{e}")
            return

        pos = self.inventory_manager.player_position
        if pos:
            self.map_view.set_player_marker_position(pos["x"], pos["z"])

        self.map_view.show_spawn_confirmed()
        self._update_title()
        camp_name = camp.get("name", "Lager")
        self.statusBar().showMessage(f"✓ Spawnpunkt erfolgreich auf '{camp_name}' gespeichert.", 5000)

    def _on_map_fog_mode_selected(self, mode: str):
        self.inventory_manager.set_fog_mode(mode)
        self.player_world_view.update_view_from_manager()
        self.map_view.set_fog_mode(mode)
        self._update_title()
        messages = {
            "island": "🏝 Insel-Modus aktiviert: 100% organische Land-Aufdeckung ohne Kanten.",
            "box": "📦 Voll-Raster-Modus aktiviert: 64x64 Box (alle 4096 Zellen aufgedeckt).",
            "reset": "🌫 Nebel-Modus aktiviert: Karte auf 0% zurückgesetzt.",
        }
        self.statusBar().showMessage(messages.get(mode, f"Nebel-Modus: {mode}"), 4000)

    def _on_map_reveal_all(self):
        self._on_map_fog_mode_selected("island")

    def _on_map_reset_fog(self):
        self._on_map_fog_mode_selected("reset")

    def _on_avatar_changed(self, char_id: int):
        self._update_title()
        self.scene.update_doll()
        gender = self.inventory_manager.avatar_gender
        gender_de = "Männlich" if gender == "male" else "Weiblich"
        self.statusBar().showMessage(f"Charakter geändert: ID {char_id} ({gender_de})", 4000)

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

    def _update_title(self):
        mod = " *" if self.inventory_manager.is_modified else ""
        if self.inventory_manager.live_mode:
            self.setWindowTitle(
                f"theHunter: Primal - Savegame Inventory Editor - [LIVE: theHunterPrimal.exe{mod}]"
            )
            self.nav_bar.set_connection_status(True, "thehunterprimal.exe", self.inventory_manager.is_modified)
            return
        filename = self.inventory_manager.current_filepath.name if self.inventory_manager.current_filepath else "Unbenannt"
        self.setWindowTitle(f"theHunter: Primal - Savegame Inventory Editor - [{filename}{mod}]")
        self.nav_bar.set_connection_status(False, filename, self.inventory_manager.is_modified)

    def _update_header_stats(self):
        self.player_world_view.update_view_from_manager()

    def _load_savegame(self, filepath: Path):
        try:
            self.inventory_manager.load_file(filepath)
            self._update_header_stats()
            self.scene.refresh_items()
            self.scene.update_doll()
            self.character_view.set_selected_avatar(self.inventory_manager.avatar)
            self._update_title()

            pos = self.inventory_manager.player_position
            if pos:
                self.map_view.set_active_camp_by_coordinates(pos["x"], pos["z"])
            else:
                self.map_view.clear_player_marker()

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

    def _poll_live_inventory(self):
        """Periodically sync with the running game if no unsaved edits or drag are active."""
        if self.inventory_manager.is_modified or self.scene.current_dragged_item is not None:
            return

        pid = self.inventory_manager.is_game_running()
        if pid:
            was_live = self.inventory_manager.live_mode
            old_snapshot = [
                (it.item_id, int(round(it.health)), it.slot, it.guid)
                for it in self.inventory_manager.items
            ]
            try:
                self.inventory_manager.load_live_inventory(pid)
            except Exception:
                return
            new_snapshot = [
                (it.item_id, int(round(it.health)), it.slot, it.guid)
                for it in self.inventory_manager.items
            ]
            if not was_live or new_snapshot != old_snapshot:
                self.scene.refresh_items()
                self.scene.update_doll()
                self._update_title()
                self.statusBar().showMessage(
                    f"Live-Modus: theHunterPrimal.exe ({len(self.inventory_manager.items)} Items synchronisiert)",
                    3000,
                )
        elif self.inventory_manager.live_mode:
            self.inventory_manager.live_mode = False
            self.inventory_manager.live_pid = None
            if self.inventory_manager.current_filepath and self.inventory_manager.current_filepath.exists():
                self._load_savegame(self.inventory_manager.current_filepath)
            else:
                self._update_title()

    def _try_load_live_inventory(self, pid: int | None = None, silent: bool = False) -> bool:
        try:
            self.inventory_manager.load_live_inventory(pid)
            self.scene.refresh_items()
            self.scene.update_doll()
            self._update_title()
            self.statusBar().showMessage(
                f"Live-Modus: theHunterPrimal.exe ({len(self.inventory_manager.items)} Items aus RAM geladen)",
                6000,
            )
            return True
        except Exception as e:
            if not silent:
                QMessageBox.warning(
                    self,
                    "Live-Modus nicht verfügbar",
                    f"Das Inventar konnte nicht aus dem laufenden Spiel gelesen werden:\n{e}",
                )
            return False

    def _save_file(self):
        if self.inventory_manager.live_mode:
            if self.inventory_manager.is_game_running():
                try:
                    added, removed, moved, updated = self.inventory_manager.save_live_inventory()
                    self.scene.refresh_items()
                    self._update_title()
                    msg = (
                        f"Live-Inventar aktualisiert "
                        f"(+{added} neu, -{removed} entfernt, {moved} verschoben, {updated} geändert)"
                    )
                    self.statusBar().showMessage(f"✓ {msg}", 6000)
                    self._show_toast(f"✓ {msg}", accent="live", duration_ms=3000)
                except Exception as e:
                    QMessageBox.critical(
                        self,
                        "Fehler im Live-Modus",
                        f"Fehler beim Schreiben ins laufende Spiel:\n{e}",
                    )
                return
            self.inventory_manager.live_mode = False
            self._update_title()

        if not self.inventory_manager.current_filepath:
            self._save_file_as()
            return
        try:
            saved_path = self.inventory_manager.save_file()
            self._update_header_stats()
            self._update_title()
            self.statusBar().showMessage(f"✓ Gespeichert: {saved_path} (Backup erstellt)", 5000)
            self._show_toast(f"✓ Gespeichert: {saved_path.name} (Backup erstellt)", accent="ok", duration_ms=2800)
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
                self._update_header_stats()
                self._update_title()
                self.statusBar().showMessage(f"✓ Gespeichert unter: {saved_path}", 5000)
            except Exception as e:
                QMessageBox.critical(self, "Fehler beim Speichern", f"Fehler beim Speichern:\n{e}")

    def _reload_file(self):
        pid = self.inventory_manager.is_game_running()
        if pid and self._try_load_live_inventory(pid, silent=True):
            return
        if self.inventory_manager.current_filepath:
            self._load_savegame(self.inventory_manager.current_filepath)

    def _clear_entire_inventory(self):
        prompt_clear_inventory(
            self,
            self.inventory_manager,
            on_confirmed=lambda: (
                self.scene.refresh_items(),
                self._update_title(),
                self.statusBar().showMessage("✓ Gesamtes Inventar wurde geleert.", 4000)
            )
        )

    def _show_header_presets_menu(self):
        menu = QMenu(self)
        load_menu = menu.addMenu("Preset laden")
        populate_preset_menu(load_menu, self.inventory_manager, self._load_preset)

        act_save = menu.addAction("Aktuelles Layout als Preset speichern...")
        act_save.triggered.connect(self._save_preset_dialog)

        act_del = menu.addAction("Preset löschen...")
        act_del.triggered.connect(self._delete_preset_dialog)

        btn_pos = self.btn_presets.mapToGlobal(self.btn_presets.rect().bottomLeft())
        menu.exec(btn_pos)

    def _update_presets_menu(self):
        populate_preset_menu(self.menu_load_preset, self.inventory_manager, self._load_preset)

    def _load_preset(self, name: str):
        prompt_load_preset(
            self,
            self.inventory_manager,
            name,
            on_success=lambda n: (
                self.scene.refresh_items(),
                self._update_title(),
                self.statusBar().showMessage(f"✓ Preset '{n}' erfolgreich geladen ({len(self.inventory_manager.items)} Items).", 4000)
            )
        )

    def _save_preset_dialog(self):
        prompt_save_preset(
            self,
            self.inventory_manager,
            on_success=lambda n: self.statusBar().showMessage(f"✓ Preset '{n}' erfolgreich gespeichert.", 4000)
        )

    def _delete_preset_dialog(self):
        prompt_delete_preset(
            self,
            self.inventory_manager,
            on_success=lambda n: self.statusBar().showMessage(f"✓ Preset '{n}' gelöscht.", 4000)
        )

    def _apply_clothing_set(self, set_name: str):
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
        enable_dark_title_bar(self)

    def closeEvent(self, event):
        if hasattr(self, "cheats_view"):
            self.cheats_view.shutdown()
        super().closeEvent(event)
