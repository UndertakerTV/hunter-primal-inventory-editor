"""
Binary/JS patcher for theHunter: Primal's pc2.arc (embedded CEF webgui/scripts/game_gui.js).

Provides automatic Steam installation discovery, live patch-state detection,
and reversible 1:1 byte-length patching/unpatching for inventory UI restrictions.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
from typing import Literal, Optional

from .trainer_memory import find_process_by_name

GAME_GUI_OFFSET = 0x2D1D2800
GAME_GUI_SIZE = 79729
TARGET_EXE = "thehunterprimal.exe"

PatchStatus = Literal["patched", "unpatched", "partial", "unknown", "missing"]


@dataclass(frozen=True)
class ByteReplacement:
    orig: bytes
    patched: bytes

    def __post_init__(self) -> None:
        if len(self.orig) != len(self.patched):
            raise ValueError(
                f"Patch replacement length mismatch: {len(self.orig)} != {len(self.patched)}"
            )


@dataclass(frozen=True)
class GamePatchSpec:
    id: str
    name: str
    description: str
    replacements: tuple[ByteReplacement, ...]


GAME_PATCHES: tuple[GamePatchSpec, ...] = (
    GamePatchSpec(
        id="free_attachments",
        name="Freie Scopes & Munition",
        description=(
            "Deaktiviert die fitItems-Prüfung im Ingame-Inventar, sodass jedes Visier "
            "und jede Munition auf jede ausgerüstete Waffe gezogen werden kann."
        ),
        replacements=(
            ByteReplacement(
                orig=b"e&&-1!==b.fitItems.indexOf(e.id)?!0:!1",
                patched=b"e?!0:!1/*b.fitItems.indexOf(e.id)0:1*/",
            ),
            ByteReplacement(
                orig=b"!f||-1===b.fitItems.indexOf(f.id)",
                patched=b"!f/*b.fitItems.indexOf(f.id)   */",
            ),
        ),
    ),
    GamePatchSpec(
        id="unlock_slot4",
        name="Alle Waffen in Slot 4 (Unterer Slot)",
        description=(
            "Hebt die Slot-4-Sperre im Ingame-Inventar auf, sodass jede Waffe "
            "(Gewehre, Schrotflinten, Bögen, etc.) auch in den unteren Waffenslot passt."
        ),
        replacements=(
            ByteReplacement(
                orig=(
                    b'if(-1!==d.data.allowedSlots.indexOf(f)){e=!0;var g=a.checkSiblings({slot:f,item:d.data});'
                    b'g||(e=!1),e&&c.children().addClass("active")}})),'
                    b'g.push(b.$on("draggable:end",function(){c.children().removeClass("active")})),'
                    b'a.$on("$destroy",function(){g.forEach(function(a){a()})}),'
                    b'a.dropItem=function(c){if(-1===c.allowedSlots.indexOf(f))return!1;a.items||(a.items=[]);'
                    b'var d=parseInt(b.carryingWeight),g=parseInt(b.maxCapacity);'
                    b'if(console.log("dropped item",c.weight,d,d+c.weight*c.units,g,d+c.weight*c.units>g),'
                    b'0!==f&&(e<=a.items.length||d+c.weight*c.units>g)){if(console.log("reached max"),'
                ),
                patched=(
                    b'if(-1!==d.data.allowedSlots.indexOf(f)||4===f&&-1!==d.data.allowedSlots.indexOf(2))'
                    b'{e=!0;var g=a.checkSiblings({slot:f,item:d.data});'
                    b'g||(e=!1),e&&c.children().addClass("active")}})),'
                    b'g.push(b.$on("draggable:end",function(){c.children().removeClass("active")})),'
                    b'a.$on("$destroy",function(){g.forEach(function(a){a()})}),'
                    b'a.dropItem=function(c){if(-1===c.allowedSlots.indexOf(f)&&(4!==f||-1===c.allowedSlots.indexOf(2)))'
                    b'return!1;a.items||(a.items=[]);'
                    b'var d=parseInt(b.carryingWeight),g=parseInt(b.maxCapacity);'
                    b'if(0!==f&&(e<=a.items.length||d+c.weight*c.units>g)){if(                       '
                ),
            ),
        ),
    ),
)

_PATCH_BY_ID: dict[str, GamePatchSpec] = {p.id: p for p in GAME_PATCHES}


def _iter_steam_roots() -> list[Path]:
    """Collect candidate Steam installation root directories safely."""
    roots: list[Path] = []
    try:
        import winreg  # type: ignore[import-not-found]

        for hive, subkey, value_name in (
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
        ):
            try:
                with winreg.OpenKey(hive, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, value_name)
                    if val:
                        roots.append(Path(val))
            except OSError:
                continue
    except ImportError:
        pass

    for drive in ("C", "D", "E", "F", "G"):
        roots.append(Path(f"{drive}:/Program Files (x86)/Steam"))
        roots.append(Path(f"{drive}:/Program Files/Steam"))
        roots.append(Path(f"{drive}:/SteamLibrary"))
        roots.append(Path(f"{drive}:/Games/Steam"))

    seen: set[str] = set()
    unique: list[Path] = []
    for r in roots:
        key = str(r).lower()
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def find_pc2_arc() -> Optional[Path]:
    """Locate game/archives/pc2.arc across Steam libraries."""
    library_dirs: list[Path] = []
    for root in _iter_steam_roots():
        try:
            if not root.is_dir():
                continue
            library_dirs.append(root)
            vdf = root / "steamapps" / "libraryfolders.vdf"
            if vdf.is_file():
                text = vdf.read_text(encoding="utf-8", errors="ignore")
                for m in re.finditer(r'"path"\s+"([^"]+)"', text):
                    lib_path = Path(m.group(1).replace("\\\\", "\\"))
                    library_dirs.append(lib_path)
        except OSError:
            continue

    rel = Path("steamapps/common/theHunterPrimal/game/archives/pc2.arc")
    for lib in library_dirs:
        try:
            cand = lib / rel
            if cand.is_file():
                return cand
            # Direct SteamLibrary/common/... fallback
            cand2 = lib / "common/theHunterPrimal/game/archives/pc2.arc"
            if cand2.is_file():
                return cand2
        except OSError:
            continue
    return None


def _read_game_gui_slice(arc_path: Path) -> bytes:
    with open(arc_path, "rb") as f:
        f.seek(GAME_GUI_OFFSET)
        return f.read(GAME_GUI_SIZE)


def detect_patch_status(arc_path: Optional[Path], patch_id: str) -> PatchStatus:
    """Detect whether a specific patch is currently applied in pc2.arc."""
    spec = _PATCH_BY_ID.get(patch_id)
    if spec is None or arc_path is None:
        return "missing"
    try:
        if not arc_path.is_file():
            return "missing"
        buf = _read_game_gui_slice(arc_path)
    except OSError:
        return "missing"

    if len(buf) < GAME_GUI_SIZE:
        return "unknown"

    patched_hits = 0
    orig_hits = 0
    for rep in spec.replacements:
        if rep.patched in buf:
            patched_hits += 1
        elif rep.orig in buf:
            orig_hits += 1

    total = len(spec.replacements)
    if patched_hits == total:
        return "patched"
    if orig_hits == total:
        return "unpatched"
    if patched_hits > 0 or orig_hits > 0:
        return "partial"
    return "unknown"


def set_patch_enabled(arc_path: Path, patch_id: str, enabled: bool) -> PatchStatus:
    """
    Apply (enabled=True) or revert (enabled=False) a 1:1 byte-length patch in pc2.arc.
    Refuses to modify pc2.arc while thehunterprimal.exe is running.
    """
    spec = _PATCH_BY_ID.get(patch_id)
    if spec is None:
        raise ValueError(f"Unbekannter Patch: {patch_id}")
    if not arc_path.is_file():
        raise FileNotFoundError(f"pc2.arc nicht gefunden: {arc_path}")
    if find_process_by_name(TARGET_EXE) is not None:
        raise RuntimeError(
            "thehunterprimal.exe läuft noch! Bitte schließe das Spiel zuerst, "
            "bevor pc2.arc gepatcht wird."
        )

    buf = _read_game_gui_slice(arc_path)
    if len(buf) < GAME_GUI_SIZE:
        raise ValueError("pc2.arc hat eine unerwartete Größe.")

    writes: list[tuple[int, bytes]] = []
    for rep in spec.replacements:
        src = rep.orig if enabled else rep.patched
        dst = rep.patched if enabled else rep.orig
        if dst in buf and src not in buf:
            continue
        count = buf.count(src)
        if count != 1:
            raise ValueError(
                f"Patch '{spec.name}' konnte nicht eindeutig lokalisiert werden (Treffer: {count})."
            )
        rel_off = buf.index(src)
        writes.append((GAME_GUI_OFFSET + rel_off, dst))

    if writes:
        with open(arc_path, "r+b") as f:
            for abs_off, data in writes:
                f.seek(abs_off)
                f.write(data)
            f.flush()
            os.fsync(f.fileno())

    return detect_patch_status(arc_path, patch_id)
