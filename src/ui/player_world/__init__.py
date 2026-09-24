"""
Player & World UI module.
Provides dashboard cards for attributes, unlocked items, world settings, and savegame info.
"""
from .card_frame import CardFrame
from .player_attributes_card import PlayerAttributesCard
from .unlocked_items_card import KNOWN_UNLOCKABLE_ITEMS, UnlockedItemsCard
from .world_environment_card import WorldEnvironmentCard
from .savegame_info_card import SavegameInfoCard
from .view import PlayerWorldSettingsView

try:
    from .hunt_statistics_card import DINO_CONFIG, HuntStatisticsCard
except ImportError:
    DINO_CONFIG = []
    HuntStatisticsCard = None

__all__ = [
    "CardFrame",
    "PlayerAttributesCard",
    "UnlockedItemsCard",
    "WorldEnvironmentCard",
    "SavegameInfoCard",
    "HuntStatisticsCard",
    "PlayerWorldSettingsView",
    "KNOWN_UNLOCKABLE_ITEMS",
    "DINO_CONFIG",
]
