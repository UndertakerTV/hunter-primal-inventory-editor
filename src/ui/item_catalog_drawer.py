"""
Item Catalog Drawer (Sidebar) for spawning items into inventory via Drag-and-Drop or Double-Click.
"""
from typing import Dict, List, Optional
from PyQt6.QtCore import QPoint, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QDrag,
    QFont,
    QIcon,
    QMouseEvent,
    QPainter,
    QPen,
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
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from ..core.item_database import ItemDatabase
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


class CatalogItemDelegate(QStyledItemDelegate):
    """Custom delegate to render compact 2-column grid item card."""

    def __init__(self, parent=None):
        super().__init__(parent)

    def sizeHint(self, option, index) -> QSize:
        return QSize(130, 86)

    def paint(self, painter: QPainter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = option.rect
        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        is_hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        # 1. Tile Container Background & Border (#1B1E23 with #2B313C)
        if is_selected:
            bg_color = QColor(34, 51, 72, 245)      # #223348
            border_color = QColor(93, 173, 226, 230) # #5DADE2
        elif is_hovered:
            bg_color = QColor(37, 44, 55, 230)      # #252C37
            border_color = QColor(76, 89, 109, 200)  # #4C596D
        else:
            bg_color = QColor(27, 30, 35, 215)      # #1B1E23
            border_color = QColor(43, 49, 60, 180)   # #2B313C

        card_rect = rect.adjusted(2, 2, -2, -2)
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(border_color, 1.0))
        painter.drawRoundedRect(card_rect, 4, 4)

        # 2. Fixed Image Bounding Box (Upper area: 112x44 px, centered)
        box_w = 112
        box_h = 44
        box_x = card_rect.x() + (card_rect.width() - box_w) // 2
        box_y = card_rect.y() + 4
        img_box = QRect(box_x, box_y, box_w, box_h)

        # Inset image background
        painter.setBrush(QBrush(QColor(18, 21, 26, 230)))  # #12151A
        painter.setPen(QPen(QColor(36, 41, 51, 160), 1.0)) # #242933
        painter.drawRoundedRect(img_box, 3, 3)

        item_id = index.data(Qt.ItemDataRole.UserRole)
        category = index.data(Qt.ItemDataRole.UserRole + 1) or ""
        pixmap = get_item_pixmap(item_id) if item_id is not None else None
        if pixmap and not pixmap.isNull():
            pm_w = pixmap.width()
            pm_h = pixmap.height()
            ar = pm_w / pm_h if pm_h > 0 else 1.0

            # Proportional bounds:
            # Upper image box is 112x44 px.
            # Very wide items (AR > 1.8 like glasses, supply drop transmitter)
            # are limited to max 76px width to maintain at least 18px horizontal padding,
            # ensuring realistic proportion alongside gloves, hats, and ammo.
            if category == "weapon":
                max_w = 88  # Weapons: 12px padding left/right
                max_h = 36
            elif ar > 1.8:
                max_w = 76  # Glasses & flat tools bounded to 76px (18px padding to box edges)
                max_h = 32
            else:
                max_w = 68  # Compact / normal items: at least 22px padding left/right
                max_h = 36

            scaled_pm = pixmap.scaled(
                max_w,
                max_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            px = img_box.x() + (box_w - scaled_pm.width()) / 2.0
            py = img_box.y() + (box_h - scaled_pm.height()) / 2.0
            painter.drawPixmap(int(round(px)), int(round(py)), scaled_pm)

        # 3. Item Name (German, 1-line centered with ellipsis, 8pt Bold)
        name_de = index.data(Qt.ItemDataRole.DisplayRole) or ""
        name_y = box_y + box_h + 3
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor(236, 239, 244)) # #ECEFF4
        name_rect = QRect(card_rect.x() + 4, name_y, card_rect.width() - 8, 14)
        elided_name = painter.fontMetrics().elidedText(name_de, Qt.TextElideMode.ElideRight, name_rect.width())
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignCenter, elided_name)

        # 4. Item ID (Subtle gray, centered, 7pt)
        id_y = name_y + 14
        painter.setFont(QFont("Segoe UI", 7))
        painter.setPen(QColor(140, 155, 176)) # #8C9BB0
        id_rect = QRect(card_rect.x() + 4, id_y, card_rect.width() - 8, 13)
        painter.drawText(id_rect, Qt.AlignmentFlag.AlignCenter, f"ID: {item_id}")

        painter.restore()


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
