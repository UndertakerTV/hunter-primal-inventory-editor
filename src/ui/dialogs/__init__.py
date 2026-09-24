"""
UI Dialogs module.
"""
from .preset_dialogs import (
    populate_preset_menu,
    prompt_clear_inventory,
    prompt_delete_preset,
    prompt_load_preset,
    prompt_save_preset,
)

__all__ = [
    "prompt_save_preset",
    "prompt_delete_preset",
    "prompt_load_preset",
    "populate_preset_menu",
    "prompt_clear_inventory",
]
