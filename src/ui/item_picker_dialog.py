"""
Dialog to search and add any item from the database to the inventory.
"""
from typing import Dict, Optional
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout
)
from ..core.item_database import ItemDatabase

class ItemPickerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Neues Item zum Inventar hinzufügen")
        self.resize(750, 500)
        self.setStyleSheet("""
            QDialog {
                background-color: #1E2228;
                color: #ECEFF4;
            }
            QLabel {
                color: #D8DEE9;
            }
            QLineEdit, QComboBox, QSpinBox {
                background-color: #2E3440;
                color: #ECEFF4;
                border: 1px solid #4C566A;
                border-radius: 3px;
                padding: 4px 8px;
            }
            QTableWidget {
                background-color: #242933;
                color: #ECEFF4;
                gridline-color: #3B4252;
                border: 1px solid #434C5E;
                selection-background-color: #434C5E;
                selection-color: #88C0D0;
            }
            QHeaderView::section {
                background-color: #2E3440;
                color: #D8DEE9;
                padding: 4px;
                border: 1px solid #3B4252;
                font-weight: bold;
            }
            QPushButton {
                background-color: #434C5E;
                color: #ECEFF4;
                border: 1px solid #4C566A;
                border-radius: 3px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #4C566A;
            }
        """)

        self.db = ItemDatabase()
        self.selected_item_id: Optional[int] = None
        self.selected_slot: int = 1
        self.selected_health: int = -2

        self._init_ui()
        self._populate_table()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Filter bar
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Suche:"))
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Name oder Item-ID eingeben...")
        self.txt_search.textChanged.connect(self._filter_items)
        filter_layout.addWidget(self.txt_search)

        filter_layout.addWidget(QLabel("Kategorie:"))
        self.cmb_category = QComboBox()
        self.cmb_category.addItems(["Alle", "Waffen", "Munition", "Scopes", "Kleidung", "Ausrüstung", "Consumables"])
        self.cmb_category.currentTextChanged.connect(self._filter_items)
        filter_layout.addWidget(self.cmb_category)

        layout.addLayout(filter_layout)

        # Items Table
        self.table = QTableWidget()
        self.table.setIconSize(QSize(42, 28))
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Name (DE)", "Name (EN)", "Kategorie", "Standard-Health"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.itemSelectionChanged.connect(self._on_item_selected)
        self.table.doubleClicked.connect(self.accept)
        layout.addWidget(self.table)

        # Options for new item
        opt_layout = QHBoxLayout()
        opt_layout.addWidget(QLabel("Ziel-Slot:"))
        self.cmb_slot = QComboBox()
        self.cmb_slot.addItem("Slot 1 (Rucksack)", 1)
        self.cmb_slot.addItem("Slot 2 (Primärwaffe)", 2)
        self.cmb_slot.addItem("Slot 3 (Sekundärwaffe)", 3)
        self.cmb_slot.addItem("Slot 4 (Tertiärwaffe)", 4)
        self.cmb_slot.addItem("Slot 8 (Primär-Munition)", 8)
        self.cmb_slot.addItem("Slot 9 (Sekundär-Munition)", 9)
        self.cmb_slot.addItem("Slot 10 (Tertiär-Munition)", 10)
        self.cmb_slot.addItem("Slot 5 (Primär-Scope)", 5)
        self.cmb_slot.addItem("Slot 6 (Sekundär-Scope)", 6)
        self.cmb_slot.addItem("Slot 7 (Tertiär-Scope)", 7)
        self.cmb_slot.addItem("Slot 11 (Ausrüstung 1)", 11)
        self.cmb_slot.addItem("Slot 12 (Ausrüstung 2)", 12)
        self.cmb_slot.addItem("Slot 18 (Oberteil)", 18)
        self.cmb_slot.addItem("Slot 19 (Hose)", 19)
        self.cmb_slot.addItem("Slot 20 (Schuhe)", 20)
        self.cmb_slot.addItem("Slot 21 (Hut/Helm)", 21)
        self.cmb_slot.addItem("Slot 22 (Handschuhe)", 22)
        self.cmb_slot.addItem("Slot 24 (Brille)", 24)
        opt_layout.addWidget(self.cmb_slot)

        opt_layout.addWidget(QLabel("Health / Munitionsanzahl:"))
        self.spn_health = QSpinBox()
        self.spn_health.setRange(-2, 999999)
        self.spn_health.setValue(-2)
        opt_layout.addWidget(self.spn_health)

        layout.addLayout(opt_layout)

        # Buttons
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Hinzufügen")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        self.button_box.accepted.connect(self._validate_and_accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    def _populate_table(self):
        items = sorted(self.db.get_all_items().values(), key=lambda x: x["id"])
        self.table.setRowCount(len(items))

        category_map = {
            "weapon": "Waffe",
            "ammo": "Munition",
            "scope": "Scope",
            "shirt": "Kleidung (Oberteil)",
            "pants": "Kleidung (Hose)",
            "boots": "Kleidung (Schuhe)",
            "hat": "Kleidung (Hut)",
            "gloves": "Kleidung (Handschuhe)",
            "glasses": "Kleidung (Brille)",
            "equipment": "Ausrüstung",
            "consumable": "Verbrauchsgut",
            "caller": "Lockrufer"
        }

        for row, item in enumerate(items):
            item_id = item["id"]
            name_de = item.get("name_de", item.get("name", ""))
            name_en = item.get("name", "")
            cat_raw = item.get("category", "")
            cat_display = category_map.get(cat_raw, cat_raw)
            def_health = item.get("default_health", -2)

            id_item = QTableWidgetItem(str(item_id))
            id_item.setData(Qt.ItemDataRole.UserRole, item_id)
            img_path = self.db.get_item_image_path(item_id)
            if img_path:
                id_item.setIcon(QIcon(str(img_path)))
            self.table.setItem(row, 0, id_item)
            self.table.setItem(row, 1, QTableWidgetItem(name_de))
            self.table.setItem(row, 2, QTableWidgetItem(name_en))
            self.table.setItem(row, 3, QTableWidgetItem(cat_display))
            self.table.setItem(row, 4, QTableWidgetItem("∞ (Unzerstörbar)" if def_health == -2 else str(def_health)))

        self.table.resizeColumnsToContents()
        self.table.setColumnWidth(1, 180)
        self.table.setColumnWidth(2, 180)

    def _filter_items(self):
        query = self.txt_search.text().strip().lower()
        selected_cat = self.cmb_category.currentText()

        clothing_cats = {"shirt", "pants", "boots", "hat", "gloves", "glasses"}

        for row in range(self.table.rowCount()):
            id_str = self.table.item(row, 0).text().lower()
            name_de = self.table.item(row, 1).text().lower()
            name_en = self.table.item(row, 2).text().lower()
            item_id = int(self.table.item(row, 0).data(Qt.ItemDataRole.UserRole))
            raw_item = self.db.get_item_info(item_id)
            cat_raw = raw_item.get("category", "") if raw_item else ""

            # Text filter
            matches_text = (not query) or (query in id_str) or (query in name_de) or (query in name_en)

            # Category filter
            if selected_cat == "Alle":
                matches_cat = True
            elif selected_cat == "Waffen":
                matches_cat = (cat_raw == "weapon")
            elif selected_cat == "Munition":
                matches_cat = (cat_raw == "ammo")
            elif selected_cat == "Scopes":
                matches_cat = (cat_raw == "scope")
            elif selected_cat == "Kleidung":
                matches_cat = (cat_raw in clothing_cats)
            elif selected_cat == "Ausrüstung":
                matches_cat = (cat_raw in ["equipment", "caller"])
            elif selected_cat == "Consumables":
                matches_cat = (cat_raw == "consumable")
            else:
                matches_cat = True

            self.table.setRowHidden(row, not (matches_text and matches_cat))

    def _on_item_selected(self):
        selected_rows = self.table.selectedItems()
        if not selected_rows:
            return
        row = selected_rows[0].row()
        item_id = int(self.table.item(row, 0).data(Qt.ItemDataRole.UserRole))
        self.selected_item_id = item_id

        raw_item = self.db.get_item_info(item_id)
        if raw_item:
            self.spn_health.setValue(raw_item.get("default_health", -2))

    def _validate_and_accept(self):
        if self.selected_item_id is None:
            QMessageBox.warning(self, "Keine Auswahl", "Bitte wähle ein Item aus der Tabelle aus.")
            return

        target_slot = self.cmb_slot.currentData()
        if not self.db.can_equip_in_slot(self.selected_item_id, target_slot):
            raw_item = self.db.get_item_info(self.selected_item_id)
            allowed = raw_item.get("allowed_slots", [1]) if raw_item else [1]
            res = QMessageBox.question(
                self,
                "Slot-Warnung",
                f"Dieses Item ist normalerweise nicht für Slot {target_slot} vorgesehen (Erlaubt: {allowed}).\n"
                f"Trotzdem in Slot {target_slot} ausrüsten?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if res != QMessageBox.StandardButton.Yes:
                return

        self.selected_slot = target_slot
        self.selected_health = self.spn_health.value()
        self.accept()
