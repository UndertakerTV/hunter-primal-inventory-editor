"""
Interactive Map View for theHunter: Primal Savegame Editor.
Re-exports modularized components from src.ui.map for backward compatibility.
"""
from .map import (
    CATEGORY_COLORS,
    CampMarkerItem,
    FogOverlayItem,
    MapControlsPanel,
    MapScene,
    MapView,
    PlayerMarkerItem,
    SPAWN_BTN_DEFAULT_STYLE,
    SPAWN_BTN_SUCCESS_STYLE,
    SelectedCampCardPanel,
)

# Backward-compatibility alias
FogOutlineItem = FogOverlayItem

__all__ = [
    "MapView",
    "MapScene",
    "CampMarkerItem",
    "PlayerMarkerItem",
    "FogOverlayItem",
    "FogOutlineItem",
    "CATEGORY_COLORS",
    "MapControlsPanel",
    "SelectedCampCardPanel",
    "SPAWN_BTN_DEFAULT_STYLE",
    "SPAWN_BTN_SUCCESS_STYLE",
]
