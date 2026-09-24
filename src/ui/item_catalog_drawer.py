"""
Item Catalog Drawer (Sidebar) for spawning items into inventory via Drag-and-Drop or Double-Click.
"""
from typing import Dict, List, Optional
from PyQt6.QtCore import QPoint, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QDrag,
    QFont,
    QMouseEvent,
    QPainter,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.item_database import ItemDatabase
from .catalog_item_delegate import CatalogItemDelegate
from .draggable_item import get_item_pixmap

CATEGORY_DISPLAY_NAMES: Dict[str, str] = {
    "weapon": "Waffe",
    "ammo": "Munition",
    "scope": "Zielfernrohr",
    "glasses": "Brille",
    "hat": "Kopfbedeckung",
    "shirt": "Oberteil",
    "gloves": "Handschuhe",
    "pants": "Hose",
    "boots": "Schuhwerk",
    "equipment": "Ausrüstung",
    "consumable": "Verbrauchsgut",
    "caller": "Lockmittel",
}

CLOTHING_CATEGORIES = {"glasses", "hat", "shirt", "gloves", "pants", "boots"}
TOOL_CATEGORIES = {"equipment", "consumable", "caller"}


class CatalogListWidget(QListWidget):
    """Custom ListWidget in 2-column IconMode initiating QDrag on mouse movement."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_start_pos: Optional[QPoint] = None
        self.setItemDelegate(CatalogItemDelegate(self))
        self.setMouseTracking(True)
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Static)
        self.setGridSize(QSize(138, 92))
        self.setSpacing(4)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("""
            QListWidget {
                background-color: #15181E;
                border: none;
                outline: none;
                padding: 2px;
            }
            QScrollBar:vertical {
                background: #15181E;
                width: 8px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #2E3542;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #455064;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and self._drag_start_pos is not None
        ):
            distance = (event.pos() - self._drag_start_pos).manhattanLength()
            if distance >= QApplication.startDragDistance():
                self._start_drag()
                self._drag_start_pos = None
                return
        super().mouseMoveEvent(event)

    def _start_drag(self):
        item = (self.itemAt(self._drag_start_pos) if self._drag_start_pos else None) or self.currentItem()
        if not item:
            return
        item_id = item.data(Qt.ItemDataRole.UserRole)
        if item_id is None:
            return

        drag = QDrag(self)
        from PyQt6.QtCore import QMimeData
        mime_data = QMimeData()
        # Custom mime format storing the item ID
        mime_data.setData("application/x-primal-item-id", str(item_id).encode("utf-8"))
        mime_data.setText(str(item_id))
        drag.setMimeData(mime_data)

        # Set drag pixmap
        pm = get_item_pixmap(item_id)
        if pm and not pm.isNull():
            category = item.data(Qt.ItemDataRole.UserRole + 1) or ""
            pm_w = pm.width()
            pm_h = pm.height()
            ar = pm_w / pm_h if pm_h > 0 else 1.0
            if ar > 1.8 and category != "weapon":
                drag_w, drag_h = 80, 42
            else:
                drag_w, drag_h = 120, 60
            scaled = pm.scaled(
                drag_w,
                drag_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            drag.setPixmap(scaled)
            drag.setHotSpot(QPoint(scaled.width() // 2, scaled.height() // 2))

        drag.exec(Qt.DropAction.CopyAction)


class ItemCatalogDrawer(QFrame):
    """
    Collapsible side drawer displaying all items from items_db.json.
    Supports real-time search, category filters, drag-to-inventory spawning,
    and double-click quick-spawning.
    """

    item_spawn_requested = pyqtSignal(int)
    drawer_closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(310)
        self.setObjectName("ItemCatalogDrawer")
        self.setStyleSheet("""
            QFrame#ItemCatalogDrawer {
                background-color: #15181E;
                border-left: 1px solid #2B313C;
            }
            QLabel {
                color: #ECEFF4;
            }
            QLineEdit {
                background-color: #1C2027;
                color: #ECEFF4;
                border: 1px solid #333B47;
                border-radius: 4px;
                padding: 6px 8px;
                font-family: 'Segoe UI';
                font-size: 11px;
            }
            QLineEdit:focus {
                border: 1px solid #5DADE2;
            }
            QPushButton.chip {
                background-color: #1E232B;
                color: #9EABBC;
                border: 1px solid #2D3542;
                border-radius: 3px;
                padding: 3px 4px;
                font-family: 'Segoe UI';
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton.chip:hover {
                background-color: #28303B;
                color: #ECEFF4;
                border-color: #434E60;
            }
            QPushButton.chip:checked {
                background-color: #2B3A4C;
                color: #5DADE2;
                border: 1px solid #5DADE2;
            }
            QPushButton#btnCloseDrawer {
                background-color: transparent;
                color: #7D8899;
                border: none;
                font-size: 14px;
                font-weight: bold;
                padding: 2px 6px;
            }
            QPushButton#btnCloseDrawer:hover {
                color: #E74C3C;
            }
        """)

        self.db = ItemDatabase()
        self.active_category: str = "all"
        self._init_ui()
        self.populate_items()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # 1. Header with title & close button
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        lbl_title = QLabel("ITEM-KATALOG")
        lbl_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #D8DEE9; letter-spacing: 1px;")
        header_layout.addWidget(lbl_title)

        header_layout.addStretch()

        btn_close = QPushButton("✕")
        btn_close.setObjectName("btnCloseDrawer")
        btn_close.setToolTip("Katalog schließen (F2)")
        btn_close.clicked.connect(self.close_drawer)
        header_layout.addWidget(btn_close)

        layout.addLayout(header_layout)

        # 2. Search box
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Suchen nach Name oder ID...")
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.txt_search)

        # 3. Category filter chips
        chips_layout = QHBoxLayout()
        chips_layout.setContentsMargins(0, 0, 0, 0)
        chips_layout.setSpacing(3)

        self.btn_group = QButtonGroup(self)
        self.btn_group.setExclusive(True)

        categories = [
            ("Alle", "all"),
            ("Waffen", "weapon"),
            ("Muni", "ammo"),
            ("Scopes", "scope"),
            ("Kleidung", "clothing"),
            ("Tools", "equipment"),
        ]

        for label, cat_id in categories:
            btn = QPushButton(label)
            btn.setProperty("class", "chip")
            btn.setCheckable(True)
            if cat_id == "all":
                btn.setChecked(True)
            btn.clicked.connect(lambda checked, cid=cat_id: self._on_category_changed(cid))
            self.btn_group.addButton(btn)
            chips_layout.addWidget(btn)

        layout.addLayout(chips_layout)

        # Subtle separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #242933; background-color: #242933; max-height: 1px;")
        layout.addWidget(sep)

        # 4. Item List
        self.list_widget = CatalogListWidget()
        self.list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.list_widget, 1)

        # 5. Bottom hint
        lbl_hint = QLabel("Drag & Drop ins Spielfeld oder Doppel-Klick")
        lbl_hint.setStyleSheet("color: #636D7D; font-size: 10px;")
        lbl_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl_hint)

    def populate_items(self):
        """Populate list from ItemDatabase based on active category and search filter."""
        self.list_widget.clear()
        search_term = self.txt_search.text().strip().lower()

        items = self.db.get_all_items()

        # Sort items: weapons first, then ammo, scopes, tools, clothing, by ID
        cat_order = {
            "weapon": 1,
            "ammo": 2,
            "scope": 3,
            "equipment": 4,
            "shirt": 5,
            "pants": 6,
            "boots": 7,
            "hat": 8,
            "gloves": 9,
            "glasses": 10,
        }

        sorted_items = sorted(
            items.values(),
            key=lambda it: (cat_order.get(it.get("category", ""), 99), it.get("id", 0)),
        )

        for it in sorted_items:
            item_id = it.get("id")
            name_en = str(it.get("name", "")).lower()
            name_de = str(it.get("name_de", it.get("name", "")))
            category = it.get("category", "")

            # Category filter
            if self.active_category == "clothing":
                if category not in CLOTHING_CATEGORIES:
                    continue
            elif self.active_category == "equipment":
                if category not in TOOL_CATEGORIES:
                    continue
            elif self.active_category != "all":
                if category != self.active_category:
                    continue

            # Search filter (matches ID, German name, or English name)
            if search_term:
                match_id = str(item_id).startswith(search_term)
                match_de = search_term in name_de.lower()
                match_en = search_term in name_en
                if not (match_id or match_de or match_en):
                    continue

            list_item = QListWidgetItem()
            list_item.setSizeHint(QSize(130, 86))
            list_item.setData(Qt.ItemDataRole.DisplayRole, name_de)
            list_item.setData(Qt.ItemDataRole.UserRole, item_id)
            list_item.setData(Qt.ItemDataRole.UserRole + 1, category)
            list_item.setToolTip(f"ID {item_id}: {name_de} ({category})\nZiehen oder Doppel-Klick zum Spawnen.")
            self.list_widget.addItem(list_item)

    def _on_search_changed(self, text: str):
        self.populate_items()

    def _on_category_changed(self, category_id: str):
        self.active_category = category_id
        self.populate_items()

    def _on_item_double_clicked(self, item: QListWidgetItem):
        item_id = item.data(Qt.ItemDataRole.UserRole)
        if item_id is not None:
            self.item_spawn_requested.emit(item_id)

    def close_drawer(self):
        self.hide()
        self.drawer_closed.emit()
