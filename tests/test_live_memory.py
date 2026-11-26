"""Unit tests for live memory inventory reading/writing and InventoryManager live mode."""
import struct
from unittest.mock import MagicMock, patch

from src.core.inventory_manager import InventoryManager
from src.core.live_memory import (
    ADDR_ITEM_MANAGER_PTR,
    ITEM_STRUCT_SIZE,
    OFF_ITEM_COUNT,
    OFF_ITEM_GUID,
    OFF_ITEM_GUID_CAP,
    OFF_ITEM_GUID_SIZE,
    OFF_ITEM_ID,
    OFF_ITEM_LOCAL_ID,
    OFF_ITEM_SLOT,
    OFF_ITEMS_BEGIN,
    OFF_ITEMS_END,
    _build_add_item_params,
    apply_live_inventory,
    read_live_inventory,
)


def _pack_live_item(item_id: int, count: int, slot: int, guid: str, local_id: int) -> bytes:
    buf = bytearray(ITEM_STRUCT_SIZE)
    struct.pack_into("<iii", buf, OFF_ITEM_ID, item_id, count, slot)
    g = guid.encode("ascii")[:15]
    buf[OFF_ITEM_GUID : OFF_ITEM_GUID + len(g)] = g
    struct.pack_into("<II", buf, OFF_ITEM_GUID_SIZE, len(g), 15)
    struct.pack_into("<i", buf, OFF_ITEM_LOCAL_ID, local_id)
    return bytes(buf)


class _FakeProc:
    def __init__(self, mgr_addr: int, vec_begin: int, items_bytes: bytes):
        self.mgr_addr = mgr_addr
        self.vec_begin = vec_begin
        self.items_bytes = bytearray(items_bytes)
        self.writes = []

    def read_uint32(self, addr: int) -> int:
        if addr == ADDR_ITEM_MANAGER_PTR:
            return self.mgr_addr
        if addr == self.mgr_addr + OFF_ITEMS_BEGIN:
            return self.vec_begin
        if addr == self.mgr_addr + OFF_ITEMS_END:
            return self.vec_begin + len(self.items_bytes)
        raise AssertionError(f"Unexpected read_uint32(0x{addr:08X})")

    def read_bytes(self, addr: int, size: int) -> bytes:
        off = addr - self.vec_begin
        assert 0 <= off and off + size <= len(self.items_bytes)
        return bytes(self.items_bytes[off : off + size])

    def write_int32(self, addr: int, value: int) -> None:
        self.writes.append((addr, value))
        off = addr - self.vec_begin
        struct.pack_into("<i", self.items_bytes, off, value)


def test_build_add_item_params_layout():
    raw = _build_add_item_params(item_id=1006, count=-2, slot=1, guid="1050", local_id=1050)
    assert len(raw) == ITEM_STRUCT_SIZE
    assert struct.unpack_from("<iii", raw, 0x00) == (1006, -2, 1)
    assert raw[0x0C:0x10] == b"1050"
    assert struct.unpack_from("<II", raw, 0x1C) == (4, 15)
    assert struct.unpack_from("<i", raw, 0x28)[0] == 1050
    assert struct.unpack_from("<fff", raw, 0x80) == (1.0, 1.0, 1.0)


def test_read_live_inventory_parses_items():
    raw = (
        _pack_live_item(-1, 0, 1, "", 0)           # deleted/empty slot -> skipped
        + _pack_live_item(1000003, 1, 17, "-103", 0)  # internal avatar -> skipped
        + _pack_live_item(112, -2, 0, "99", 99)    # slot 0 -> skipped
        + _pack_live_item(112, -2, 2, "27", 27)
        + _pack_live_item(1000, 500, 8, "25", 25)
    )
    proc = _FakeProc(0x124B45F0, 0x18F8E610, raw)
    items = read_live_inventory(proc)
    assert len(items) == 2
    assert items[0]["item_id"] == 112
    assert items[0]["health"] == -2
    assert items[0]["slot"] == 2
    assert items[0]["guid"] == "27"
    assert items[0]["local_id"] == 27
    assert items[1]["item_id"] == 1000
    assert items[1]["health"] == 500
    assert items[1]["slot"] == 8


def test_apply_live_inventory_syncs_add_remove_move_update():
    raw = (
        _pack_live_item(112, -2, 2, "27", 27)
        + _pack_live_item(1000, 500, 8, "25", 25)
        + _pack_live_item(1001, 5, 1, "31", 31)
    )
    proc = _FakeProc(0x124B45F0, 0x18F8E610, raw)
    desired = [
        {"guid": "27", "item_id": 112, "health": -2, "slot": 1},     # moved to backpack
        {"guid": "25", "item_id": 1000, "health": 999, "slot": 8},   # count updated
        {"guid": "8001", "item_id": 1006, "health": -2, "slot": 2},  # newly added
        # guid "31" removed
    ]
    guid_map = {"27": 27, "25": 25, "31": 31}

    with (
        patch("src.core.live_memory.call_holster_weapon") as mock_holster,
        patch("src.core.live_memory.call_remove_item") as mock_rm,
        patch("src.core.live_memory.call_equip_item") as mock_eq,
        patch("src.core.live_memory.call_add_item") as mock_add,
        patch("src.core.live_memory.call_refresh_weapons") as mock_ref,
    ):
        added, removed, moved, updated = apply_live_inventory(proc, desired, guid_map)

    assert (added, removed, moved, updated) == (1, 1, 1, 1)
    mock_holster.assert_called_once_with(proc)
    mock_rm.assert_called_once_with(proc, 31, sync=True)
    mock_eq.assert_called_once_with(proc, 27, 1, sync=True)
    mock_add.assert_called_once()
    mock_ref.assert_called_once_with(proc)
    assert mock_add.call_args.kwargs["item_id"] == 1006
    assert mock_add.call_args.kwargs["slot"] == 2
    assert proc.writes == [(0x18F8E610 + ITEM_STRUCT_SIZE + OFF_ITEM_COUNT, 999)]


def test_read_live_inventory_deduplicates_and_sanitizes_guids():
    # Two items with identical GUID and two with non-printable GUID bytes
    b1 = _pack_live_item(112, -2, 2, "27", 27)
    b2 = _pack_live_item(112, -2, 1, "27", 28)
    b3 = bytearray(_pack_live_item(1009, -2, 1, "x", 29))
    b3[OFF_ITEM_GUID : OFF_ITEM_GUID + 4] = b"\x00\x00\x00\x04"
    struct.pack_into("<I", b3, OFF_ITEM_GUID_SIZE, 4)
    raw = b1 + b2 + bytes(b3)
    proc = _FakeProc(0x124B45F0, 0x18F8E610, raw)
    items = read_live_inventory(proc)
    guids = [it["guid"] for it in items]
    assert len(guids) == 3
    assert len(set(guids)) == 3
    assert guids[2] == "29"


def test_inventory_manager_live_mode_load_and_save(tmp_path):
    mgr = InventoryManager()
    sample = [
        {"index": 0, "addr": 0x18F8E610, "item_id": 1000, "health": 500, "slot": 8, "guid": "25", "local_id": 25}
    ]
    fake_proc = MagicMock()
    fake_proc.__enter__.return_value = fake_proc
    fake_proc.__exit__.return_value = None

    with (
        patch("src.core.inventory_manager.find_game_pid", return_value=5696),
        patch("src.core.inventory_manager.GameProcess", return_value=fake_proc),
        patch("src.core.inventory_manager.read_live_inventory", return_value=sample),
    ):
        assert mgr.load_live_inventory() is True
        assert mgr.live_mode is True
        assert len(mgr.items) == 1
        assert mgr.items[0].item_id == 1000
        assert mgr._live_guid_to_local_id["25"] == 25

        mgr.items[0].health = 777
        with patch("src.core.inventory_manager.apply_live_inventory", return_value=(0, 0, 0, 1)) as mock_apply:
            stats = mgr.save_live_inventory()
            assert stats == (0, 0, 0, 1)
            mock_apply.assert_called_once()

    # Loading a .sav file exits live mode cleanly
    sav = tmp_path / "tHPsave.sav"
    sav.write_text('{"inventory": []}', encoding="utf-8")
    mgr.load_file(sav)
    assert mgr.live_mode is False
