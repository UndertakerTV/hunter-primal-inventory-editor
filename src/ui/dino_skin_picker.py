"""Visual 3D-rendered Dino Skin Picker dialog for theHunter: Primal Inventory Editor."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


@dataclass(frozen=True)
class DinoSkinSpec:
    model_id: str
    species_key: str
    species_name: str
    title: str
    kind: str  # "normal" | "special" | "boss"
    badge: str
    variation: int
    gender: int  # 0 = male, 1 = female
    note: str = ""


DINO_SKIN_CATALOG: list[DinoSkinSpec] = [
    # T-Rex
    DinoSkinSpec("t_rex", "animal.t_rex_agent", "T-Rex", "Standard ♂", "normal", "Normal", 1, 0, "Standard-Männchen"),
    DinoSkinSpec("t_rex_02", "animal.t_rex_agent", "T-Rex", "Standard ♀", "normal", "Normal", 1, 1, "Standard-Weibchen"),
    DinoSkinSpec("t_rex_03", "animal.t_rex_agent", "T-Rex", "Spezial ♂", "special", "★ Spezial", 0, 0, "Kontrastreicher dunkler Skin"),
    DinoSkinSpec("t_rex_04", "animal.t_rex_agent", "T-Rex", "Spezial ♀", "special", "★ Spezial", 2, 1, "Seltene Weibchen-Variante"),
    DinoSkinSpec("t_rex_05", "animal.t_rex_agent", "T-Rex", "Alpha / Selten", "boss", "★ Alpha", 0, 1, "Mama / Alpha T-Rex (t_rex_05, automatisch freigeschaltet)"),

    # Utahraptor
    DinoSkinSpec("utahraptor", "animal.utahraptor_agent", "Utahraptor", "Standard ♀", "normal", "Normal", 1, 1, "Standard-Weibchen"),
    DinoSkinSpec("utahraptor_02", "animal.utahraptor_agent", "Utahraptor", "Standard ♂", "normal", "Normal", 1, 0, "Standard-Männchen"),
    DinoSkinSpec("utahraptor_03", "animal.utahraptor_agent", "Utahraptor", "Rotkopf ♂", "special", "★ Spezial", 0, 0, "Auffälliger roter Kopf & Gefieder"),
    DinoSkinSpec("utahraptor_04", "animal.utahraptor_agent", "Utahraptor", "Spezial ♀", "special", "★ Spezial", 2, 1, "Seltene Weibchen-Variante"),

    # Velociraptor
    DinoSkinSpec("velociraptor_02", "animal.velociraptor_agent", "Velociraptor", "Standard ♀", "normal", "Normal", 1, 1, "Standard-Weibchen"),
    DinoSkinSpec("velociraptor_03", "animal.velociraptor_agent", "Velociraptor", "Standard ♂", "normal", "Normal", 1, 0, "Standard-Männchen"),
    DinoSkinSpec("velociraptor_04", "animal.velociraptor_agent", "Velociraptor", "Spezial ♂ (Var 0)", "special", "★ Spezial", 0, 0, "Seltene Männchen-Variante (Var 0)"),
    DinoSkinSpec("velociraptor", "animal.velociraptor_agent", "Velociraptor", "Spezial ♂ (Var 2)", "special", "★ Spezial", 2, 0, "Seltene Männchen-Variante (Var 2)"),
    DinoSkinSpec("velociraptor_05", "animal.velociraptor_agent", "Velociraptor", "Spezial ♀ (Var 2)", "special", "★ Spezial", 2, 1, "Seltene Weibchen-Variante (Var 2)"),

    # Triceratops
    DinoSkinSpec("triceratops", "animal.triceratops_agent", "Triceratops", "Standard", "normal", "Normal", 1, 0, "Standard-Triceratops"),
    DinoSkinSpec("triceratops_02", "animal.triceratops_agent", "Triceratops", "Spezial ♀", "special", "★ Spezial", 2, 1, "Seltene Weibchen-Variante (Var 2)"),
    DinoSkinSpec("triceratops_03", "animal.triceratops_agent", "Triceratops", "Spezial ♂ (Var 0)", "special", "★ Spezial", 0, 0, "Seltene Männchen-Variante (Var 0)"),
    DinoSkinSpec("triceratops_04", "animal.triceratops_agent", "Triceratops", "Spezial ♂ (Var 2)", "special", "★ Spezial", 2, 0, "Seltene Männchen-Variante (Var 2)"),

    # Quetzalcoatlus
    DinoSkinSpec("quetzalcoatlus", "animal.quetzalcoatlus_agent", "Quetzalcoatlus", "Standard", "normal", "Normal", 1, 0, "Standard-Flugsaurier"),
    DinoSkinSpec("quetzalcoatlus_02", "animal.quetzalcoatlus_agent", "Quetzalcoatlus", "Spezial ♂", "special", "★ Spezial", 2, 0, "Seltene Männchen-Variante (Var 2)"),
    DinoSkinSpec("quetzalcoatlus_03", "animal.quetzalcoatlus_agent", "Quetzalcoatlus", "Melanistisch ♀", "special", "★ Spezial", 0, 1, "Dunkle / melanistische Variante"),
    DinoSkinSpec("quetzalcoatlus_04", "animal.quetzalcoatlus_agent", "Quetzalcoatlus", "Spezial ♀", "special", "★ Spezial", 2, 1, "Seltene Weibchen-Variante (Var 2)"),
]

SPECIES_ORDER: list[tuple[str, str]] = [
    ("animal.t_rex_agent", "T-Rex"),
    ("animal.utahraptor_agent", "Utahraptor"),
    ("animal.velociraptor_agent", "Velociraptor"),
    ("animal.triceratops_agent", "Triceratops"),
    ("animal.quetzalcoatlus_agent", "Quetzalcoatlus"),
]

PREVIEW_DIR = Path(__file__).resolve().parents[2] / "assets" / "dinos" / "previews"


def get_skins_for_species(species_key: str) -> list[DinoSkinSpec]:
    return [s for s in DINO_SKIN_CATALOG if s.species_key == species_key]


def find_skin_spec(species_key: str, variation: int, gender: int) -> Optional[DinoSkinSpec]:
    for s in DINO_SKIN_CATALOG:
        if s.species_key == species_key and s.variation == variation and s.gender == gender:
            return s
    return None


class _SkinCard(QFrame):
    clicked = pyqtSignal(object)

    def __init__(self, spec: DinoSkinSpec, is_current: bool = False, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.spec = spec
        self._is_current = is_current
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(220)

        border_col = "#38BDF8" if is_current else ("#855A18" if spec.kind == "special" else ("#7E22CE" if spec.kind == "boss" else "#2A3242"))
        bg_col = "#1A2636" if is_current else "#161B24"
        self.setStyleSheet(
            f"_SkinCard {{ background-color: {bg_col}; border: 2px solid {border_col}; border-radius: 10px; }}"
            f"_SkinCard:hover {{ background-color: #1E293B; border-color: #38BDF8; }}"
        )

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 10)
        lay.setSpacing(6)

        img_lbl = QLabel()
        img_lbl.setFixedSize(200, 134)
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl.setStyleSheet("background-color: #10141C; border-radius: 6px;")
        img_path = PREVIEW_DIR / f"{spec.model_id}.png"
        if img_path.exists():
            pm = QPixmap(str(img_path))
            if not pm.isNull():
                img_lbl.setPixmap(
                    pm.scaled(200, 134, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                )
        else:
            img_lbl.setText(spec.model_id)
            img_lbl.setStyleSheet("background-color: #10141C; color: #64748B; border-radius: 6px; font-size: 11px;")
        lay.addWidget(img_lbl)

        top_row = QHBoxLayout()
        top_row.setSpacing(4)
        title_lbl = QLabel(spec.title)
        title_lbl.setStyleSheet("color: #F8FAFC; font-size: 12px; font-weight: 700; border: none;")
        top_row.addWidget(title_lbl, stretch=1)

        badge_col = "#FBBF24" if spec.kind == "special" else ("#C084FC" if spec.kind == "boss" else "#4ADE80")
        badge_bg = "rgba(245,158,11,0.18)" if spec.kind == "special" else ("rgba(168,85,247,0.22)" if spec.kind == "boss" else "rgba(34,197,94,0.16)")
        badge_lbl = QLabel(spec.badge)
        badge_lbl.setStyleSheet(
            f"color: {badge_col}; background-color: {badge_bg}; border-radius: 8px; "
            f"padding: 2px 6px; font-size: 10px; font-weight: 700; border: none;"
        )
        top_row.addWidget(badge_lbl)
        lay.addLayout(top_row)

        g_sym = "♂ Männlich" if spec.gender == 0 else "♀ Weiblich"
        meta_lbl = QLabel(f"Var {spec.variation}  ·  {g_sym}")
        meta_lbl.setStyleSheet("color: #93C5FD; font-family: Consolas, monospace; font-size: 11px; border: none;")
        lay.addWidget(meta_lbl)

        if spec.note:
            note_lbl = QLabel(spec.note)
            note_lbl.setWordWrap(True)
            note_lbl.setStyleSheet("color: #94A3B8; font-size: 10px; border: none;")
            lay.addWidget(note_lbl)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.spec)
        super().mousePressEvent(event)


class DinoSkinPickerDialog(QDialog):
    """Visual picker dialog allowing one-click selection of a dinosaur skin with 3D previews."""

    def __init__(
        self,
        species_key: Optional[str] = None,
        current_variation: Optional[int] = None,
        current_gender: Optional[int] = None,
        lock_species: bool = False,
        title: str = "Dinosaurier-Aussehen (Skin) wählen",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(740, 480)
        self.resize(780, 520)
        self.setStyleSheet(
            "QDialog { background-color: #12151A; color: #E5E7EB; font-family: 'Segoe UI', sans-serif; }"
        )

        self.selected_skin: Optional[DinoSkinSpec] = None
        self._active_species = species_key or SPECIES_ORDER[0][0]
        self._current_variation = current_variation
        self._current_gender = current_gender
        self._lock_species = lock_species
        self._tab_buttons: dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QLabel("Klicke einfach auf das gewünschte Aussehen — Variante & Geschlecht (♂/♀) werden automatisch gesetzt.")
        hdr.setStyleSheet("color: #9CA3AF; font-size: 12px;")
        hdr.setWordWrap(True)
        root.addWidget(hdr)

        if not lock_species:
            tab_row = QHBoxLayout()
            tab_row.setSpacing(6)
            for sp_key, sp_name in SPECIES_ORDER:
                btn = QPushButton(sp_name)
                btn.setCheckable(True)
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.clicked.connect(lambda _=False, k=sp_key: self._select_species(k))
                self._tab_buttons[sp_key] = btn
                tab_row.addWidget(btn)
            tab_row.addStretch(1)
            root.addLayout(tab_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self._grid_host = QWidget()
        self._grid_host.setStyleSheet("background: transparent;")
        self._grid = QGridLayout(self._grid_host)
        self._grid.setSpacing(12)
        self._grid.setContentsMargins(2, 2, 2, 2)
        scroll.setWidget(self._grid_host)
        root.addWidget(scroll, stretch=1)

        footer = QHBoxLayout()
        hint = QLabel("Hinweis: Bei noch ungeladenen Dinos (>200 m) übernimmt das Spiel den Skin beim Annähern/Teleportieren.")
        hint.setStyleSheet("color: #6B7280; font-size: 11px;")
        footer.addWidget(hint, stretch=1)

        btn_cancel = QPushButton("Abbrechen")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet(
            "QPushButton { background-color: #1F242C; color: #E5E7EB; border: 1px solid #353E4E; "
            "border-radius: 6px; padding: 6px 14px; font-size: 12px; font-weight: 600; }"
            "QPushButton:hover { background-color: #28303D; }"
        )
        btn_cancel.clicked.connect(self.reject)
        footer.addWidget(btn_cancel)
        root.addLayout(footer)

        self._select_species(self._active_species)

    def _select_species(self, species_key: str) -> None:
        self._active_species = species_key
        for k, btn in self._tab_buttons.items():
            active = (k == species_key)
            btn.setChecked(active)
            btn.setStyleSheet(
                "QPushButton { background-color: #1F334D; color: #FFFFFF; border: 1px solid #38BDF8; "
                "border-radius: 6px; padding: 5px 12px; font-size: 12px; font-weight: 700; }"
                if active
                else "QPushButton { background-color: #181C22; color: #9CA3AF; border: 1px solid #2A3242; "
                     "border-radius: 6px; padding: 5px 12px; font-size: 12px; font-weight: 600; }"
                     "QPushButton:hover { color: #E5E7EB; border-color: #475569; }"
            )

        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        skins = get_skins_for_species(species_key)
        cols = 3
        for idx, spec in enumerate(skins):
            is_cur = (
                self._current_variation is not None
                and self._current_gender is not None
                and spec.variation == self._current_variation
                and spec.gender == self._current_gender
            )
            card = _SkinCard(spec, is_current=is_cur)
            card.clicked.connect(self._on_skin_clicked)
            self._grid.addWidget(card, idx // cols, idx % cols)

    def _on_skin_clicked(self, spec: DinoSkinSpec) -> None:
        self.selected_skin = spec
        self.accept()
