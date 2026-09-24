"""
Preset and inventory modal dialogs for MainWindow.
"""
from typing import Callable, Optional
from PyQt6.QtWidgets import (
    QInputDialog,
    QMenu,
    QMessageBox,
    QWidget,
)

from ...core.inventory_manager import InventoryManager


def prompt_save_preset(
    parent: QWidget,
    inventory_manager: InventoryManager,
    on_success: Optional[Callable[[str], None]] = None
) -> bool:
    """Prompt for a preset name and save the current inventory layout."""
    name, ok = QInputDialog.getText(
        parent,
        "Preset speichern",
        "Gib einen Namen für das Preset ein:\n(z. B. 'Sniper Loadout', 'Bogen-Jagd', 'Volle Kampfausrüstung')"
    )
    if ok and name.strip():
        preset_name = name.strip()
        count = len(inventory_manager.items)
        desc = f"{count} Items"
        if inventory_manager.save_preset(preset_name, desc):
            if on_success:
                on_success(preset_name)
            QMessageBox.information(
                parent,
                "Preset gespeichert",
                f"Das Preset '{preset_name}' ({count} Items) wurde erfolgreich gespeichert."
            )
            return True
    return False


def prompt_delete_preset(
    parent: QWidget,
    inventory_manager: InventoryManager,
    on_success: Optional[Callable[[str], None]] = None
) -> bool:
    """Prompt to pick and delete a preset."""
    presets = inventory_manager.get_presets()
    if not presets:
        QMessageBox.information(parent, "Preset löschen", "Es sind keine Presets zum Löschen vorhanden.")
        return False

    names = sorted(presets.keys())
    item, ok = QInputDialog.getItem(
        parent,
        "Preset löschen",
        "Wähle ein Preset zum Löschen aus:",
        names,
        0,
        False
    )
    if ok and item:
        reply = QMessageBox.question(
            parent,
            "Preset löschen bestätigen",
            f"Möchtest du das Preset '{item}' wirklich unwiderruflich löschen?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if inventory_manager.delete_preset(item):
                if on_success:
                    on_success(item)
                return True
    return False


def prompt_load_preset(
    parent: QWidget,
    inventory_manager: InventoryManager,
    name: str,
    on_success: Optional[Callable[[str], None]] = None
) -> bool:
    """Confirm and load a preset into inventory."""
    reply = QMessageBox.question(
        parent,
        "Preset laden",
        f"Möchtest du das Preset '{name}' laden?\n\nDas aktuelle Inventar wird dadurch ersetzt.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No
    )
    if reply == QMessageBox.StandardButton.Yes:
        if inventory_manager.load_preset(name):
            if on_success:
                on_success(name)
            return True
        else:
            QMessageBox.warning(parent, "Fehler", f"Preset '{name}' konnte nicht geladen werden.")
    return False


def populate_preset_menu(
    menu: QMenu,
    inventory_manager: InventoryManager,
    on_select: Callable[[str], None]
):
    """Populate a given QMenu with available presets from presets.json."""
    menu.clear()
    presets = inventory_manager.get_presets()
    if not presets:
        act_none = menu.addAction("Keine Presets vorhanden")
        act_none.setEnabled(False)
    else:
        for preset_name in sorted(presets.keys()):
            desc = presets[preset_name].get("description", "")
            action_text = f"{preset_name}  ({desc})" if desc else preset_name
            act = menu.addAction(action_text)
            act.triggered.connect(lambda checked=False, n=preset_name: on_select(n))


def prompt_clear_inventory(
    parent: QWidget,
    inventory_manager: InventoryManager,
    on_confirmed: Optional[Callable[[], None]] = None
) -> bool:
    """Prompt user with safety confirmation and clear all items from inventory."""
    reply = QMessageBox.question(
        parent,
        "Inventar leeren",
        "Möchtest du wirklich alle Items aus Ausrüstung, Kleidung und Rucksack unwiderruflich löschen?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No
    )
    if reply == QMessageBox.StandardButton.Yes:
        inventory_manager.clear_inventory()
        if on_confirmed:
            on_confirmed()
        return True
    return False
