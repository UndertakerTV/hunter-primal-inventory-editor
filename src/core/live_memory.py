"""
Live Windows memory reader/writer for theHunter: Primal (32-bit x86).
Reads and synchronizes CItemManager inventory directly in RAM when the game is running.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import struct
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

TARGET_PROCESS_NAME = "thehunterprimal.exe"

# Static addresses in thehunterprimal.exe (no ASLR, base 0x00400000)
ADDR_ITEM_MANAGER_PTR = 0x0126321C
ADDR_CHAR_MANAGER_PTR = 0x01263208
ADDR_IAT_PEEK_MESSAGE = 0x00BD66B4
FN_EQUIP_ITEM = 0x00611680
FN_REFRESH_WEAPONS = 0x00611CF0
FN_ADD_ITEM = 0x006123C0
FN_REMOVE_ITEM = 0x00612970
FN_SWITCH_WEAPON_SLOT = 0x00645290
FN_HOLSTER_WEAPON = 0x006476A0

# CItemManager / InventoryItem offsets
OFF_ITEMS_BEGIN = 0xB0
OFF_ITEMS_END = 0xB4
ITEM_STRUCT_SIZE = 0xC0

OFF_ITEM_ID = 0x00
OFF_ITEM_COUNT = 0x04
OFF_ITEM_SLOT = 0x08
OFF_ITEM_GUID = 0x10
OFF_ITEM_GUID_SIZE = 0x20
OFF_ITEM_GUID_CAP = 0x24
OFF_ITEM_LOCAL_ID = 0x28

# Win32 constants
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_CREATE_THREAD = 0x0002
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_ACCESS = (
    PROCESS_VM_READ
    | PROCESS_VM_WRITE
    | PROCESS_VM_OPERATION
    | PROCESS_CREATE_THREAD
    | PROCESS_QUERY_INFORMATION
)

MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_READWRITE = 0x04
PAGE_EXECUTE_READWRITE = 0x40
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


class LiveMemoryError(RuntimeError):
    """Raised when live process memory access or remote execution fails."""


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(wintypes.ULONG)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


def _get_kernel32():
    if sys.platform != "win32":
        raise LiveMemoryError("Live memory editing is only supported on Windows.")
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL
    k32.ReadProcessMemory.argtypes = [
        wintypes.HANDLE,
        wintypes.LPCVOID,
        wintypes.LPVOID,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    k32.ReadProcessMemory.restype = wintypes.BOOL
    k32.WriteProcessMemory.argtypes = [
        wintypes.HANDLE,
        wintypes.LPVOID,
        wintypes.LPCVOID,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    k32.WriteProcessMemory.restype = wintypes.BOOL
    k32.VirtualAllocEx.argtypes = [
        wintypes.HANDLE,
        wintypes.LPVOID,
        ctypes.c_size_t,
        wintypes.DWORD,
        wintypes.DWORD,
    ]
    k32.VirtualAllocEx.restype = wintypes.LPVOID
    k32.VirtualFreeEx.argtypes = [
        wintypes.HANDLE,
        wintypes.LPVOID,
        ctypes.c_size_t,
        wintypes.DWORD,
    ]
    k32.VirtualFreeEx.restype = wintypes.BOOL
    k32.VirtualProtectEx.argtypes = [
        wintypes.HANDLE,
        wintypes.LPVOID,
        ctypes.c_size_t,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    k32.VirtualProtectEx.restype = wintypes.BOOL
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    k32.Process32FirstW.restype = wintypes.BOOL
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    k32.Process32NextW.restype = wintypes.BOOL
    return k32


def find_game_pid(process_name: str = TARGET_PROCESS_NAME) -> Optional[int]:
    """Return the PID of the running game process, or None if not running."""
    if sys.platform != "win32":
        return None
    k32 = _get_kernel32()
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE or not snap:
        return None
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        if not k32.Process32FirstW(snap, ctypes.byref(entry)):
            return None
        target = process_name.lower()
        while True:
            if entry.szExeFile.lower() == target:
                return int(entry.th32ProcessID)
            if not k32.Process32NextW(snap, ctypes.byref(entry)):
                break
        return None
    finally:
        k32.CloseHandle(snap)


class GameProcess:
    """Context manager wrapping a Win32 handle to theHunterPrimal.exe."""

    def __init__(self, pid: int):
        self.pid = pid
        self._k32 = _get_kernel32()
        self.handle = self._k32.OpenProcess(PROCESS_ACCESS, False, pid)
        if not self.handle:
            err = ctypes.get_last_error()
            raise LiveMemoryError(
                f"Konnte Prozess {pid} nicht öffnen (WinError {err}). "
                "Eventuell als Administrator starten."
            )

    def __enter__(self) -> "GameProcess":
        return self

    def __exit__(self, *_args) -> None:
        self.close()

    def close(self) -> None:
        if self.handle:
            self._k32.CloseHandle(self.handle)
            self.handle = None

    def read_bytes(self, addr: int, size: int) -> bytes:
        buf = (ctypes.c_ubyte * size)()
        read = ctypes.c_size_t(0)
        ok = self._k32.ReadProcessMemory(
            self.handle, ctypes.c_void_p(addr), buf, size, ctypes.byref(read)
        )
        if not ok or read.value != size:
            raise LiveMemoryError(f"ReadProcessMemory fehlgeschlagen bei 0x{addr:08X}")
        return bytes(buf)

    def write_bytes(self, addr: int, data: bytes) -> None:
        buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
        written = ctypes.c_size_t(0)
        ok = self._k32.WriteProcessMemory(
            self.handle, ctypes.c_void_p(addr), buf, len(data), ctypes.byref(written)
        )
        if not ok or written.value != len(data):
            raise LiveMemoryError(f"WriteProcessMemory fehlgeschlagen bei 0x{addr:08X}")

    def read_uint32(self, addr: int) -> int:
        return struct.unpack("<I", self.read_bytes(addr, 4))[0]

    def read_int32(self, addr: int) -> int:
        return struct.unpack("<i", self.read_bytes(addr, 4))[0]

    def write_uint32(self, addr: int, value: int) -> None:
        self.write_bytes(addr, struct.pack("<I", int(value)))

    def write_int32(self, addr: int, value: int) -> None:
        self.write_bytes(addr, struct.pack("<i", int(value)))

    def protect(self, addr: int, size: int, new_protect: int) -> int:
        old = wintypes.DWORD(0)
        ok = self._k32.VirtualProtectEx(
            self.handle, ctypes.c_void_p(addr), size, new_protect, ctypes.byref(old)
        )
        if not ok:
            err = ctypes.get_last_error()
            raise LiveMemoryError(f"VirtualProtectEx fehlgeschlagen bei 0x{addr:08X} (WinError {err})")
        return int(old.value)

    def alloc(self, size: int = 0x1000) -> int:
        ptr = self._k32.VirtualAllocEx(
            self.handle, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE
        )
        if not ptr:
            raise LiveMemoryError("VirtualAllocEx fehlgeschlagen")
        return int(ptr)

    def free(self, addr: int) -> None:
        if addr:
            self._k32.VirtualFreeEx(self.handle, ctypes.c_void_p(addr), 0, MEM_RELEASE)

    def run_stub(self, code: bytes, timeout_ms: int = 3000) -> None:
        """
        Execute x86 stub on the game's Main Thread via a temporary PeekMessageA IAT hook.
        Avoids CreateRemoteThread (which can fail across WoW64 or race with CItemManager).
        """
        orig_peek = self.read_uint32(ADDR_IAT_PEEK_MESSAGE)
        cave = self.alloc(max(0x200, len(code) + 0x80))
        flag_addr = cave + 0x00
        hook_addr = cave + 0x10
        stub_addr = cave + 0x60

        try:
            self.write_uint32(flag_addr, 1)
            self.write_bytes(stub_addr, code)

            # Build hook:
            #   83 3D [flag_addr] 01   cmp dword ptr [flag_addr], 1
            #   75 0F                  jne call_orig (+15 bytes)
            #   C7 05 [flag_addr] 00000000  mov dword ptr [flag_addr], 0
            #   60                     pushad
            #   B8 [stub_addr]         mov eax, stub_addr
            #   FF D0                  call eax
            #   61                     popad
            # call_orig:
            #   B8 [orig_peek]         mov eax, orig_peek
            #   FF E0                  jmp eax
            hook_bytes = (
                b"\x83\x3D" + struct.pack("<I", flag_addr) + b"\x01"
                + b"\x75\x13"
                + b"\xC7\x05" + struct.pack("<II", flag_addr, 0)
                + b"\x60"
                + b"\xB8" + struct.pack("<I", stub_addr)
                + b"\xFF\xD0"
                + b"\x61"
                + b"\xB8" + struct.pack("<I", orig_peek)
                + b"\xFF\xE0"
            )
            self.write_bytes(hook_addr, hook_bytes)

            old_prot = self.protect(ADDR_IAT_PEEK_MESSAGE, 4, PAGE_READWRITE)
            try:
                self.write_uint32(ADDR_IAT_PEEK_MESSAGE, hook_addr)
                deadline = time.monotonic() + (timeout_ms / 1000.0)
                while time.monotonic() < deadline:
                    if self.read_uint32(flag_addr) == 0:
                        break
                    time.sleep(0.005)
                else:
                    raise LiveMemoryError("Main-Thread-Hook Timeout beim Ausführen im Spiel.")
                # Brief pause so any in-flight PeekMessageA call exits the cave before freeing
                time.sleep(0.02)
            finally:
                self.write_uint32(ADDR_IAT_PEEK_MESSAGE, orig_peek)
                self.protect(ADDR_IAT_PEEK_MESSAGE, 4, old_prot)
        finally:
            self.free(cave)


def _read_std_string(proc: GameProcess, raw: bytes, offset: int) -> str:
    sz, cap = struct.unpack_from("<II", raw, offset + 0x10)
    if sz == 0 or sz > 64 or cap < 15 or cap > 4096:
        return ""
    if cap >= 16:
        ptr = struct.unpack_from("<I", raw, offset)[0]
        if ptr < 0x10000:
            return ""
        data = proc.read_bytes(ptr, sz)
    else:
        data = raw[offset : offset + sz]
    text = data.decode("ascii", errors="ignore").rstrip("\x00")
    if len(text) != sz or not all(32 <= ord(c) < 127 for c in text):
        return ""
    return text


def _get_item_manager(proc: GameProcess) -> int:
    mgr = proc.read_uint32(ADDR_ITEM_MANAGER_PTR)
    if mgr < 0x10000:
        raise LiveMemoryError(
            "CItemManager ist noch nicht initialisiert (Spiel befindet sich evtl. im Hauptmenü)."
        )
    return mgr


def read_live_inventory(proc: GameProcess) -> List[Dict[str, Any]]:
    """
    Read all InventoryItem entries from CItemManager::m_Items in RAM.
    Returns a list of dicts with keys:
        index, addr, item_id, health, slot, guid, local_id
    """
    mgr = _get_item_manager(proc)
    vec_begin = proc.read_uint32(mgr + OFF_ITEMS_BEGIN)
    vec_end = proc.read_uint32(mgr + OFF_ITEMS_END)
    if vec_begin < 0x10000 or vec_end < vec_begin:
        return []
    total_bytes = vec_end - vec_begin
    count = total_bytes // ITEM_STRUCT_SIZE
    if count <= 0:
        return []

    raw_all = proc.read_bytes(vec_begin, count * ITEM_STRUCT_SIZE)
    result: List[Dict[str, Any]] = []
    seen_guids: set[str] = set()
    for idx in range(count):
        base = idx * ITEM_STRUCT_SIZE
        chunk = raw_all[base : base + ITEM_STRUCT_SIZE]
        item_id, item_count, slot = struct.unpack_from("<iii", chunk, OFF_ITEM_ID)
        # Skip deleted/empty slots (item_id <= 0), unassigned slots, and internal avatar parts (>= 1000000)
        if item_id <= 0 or item_id >= 1000000 or slot <= 0:
            continue
        local_id = struct.unpack_from("<i", chunk, OFF_ITEM_LOCAL_ID)[0]
        guid = _read_std_string(proc, chunk, OFF_ITEM_GUID)
        if not guid:
            guid = str(local_id) if local_id != 0 else f"live_{idx}"
        if guid in seen_guids:
            guid = f"{guid}_{local_id}_{idx}"
        seen_guids.add(guid)
        result.append(
            {
                "index": idx,
                "addr": vec_begin + base,
                "item_id": item_id,
                "health": item_count,
                "slot": slot,
                "guid": guid,
                "local_id": local_id,
            }
        )
    return result


def _build_add_item_params(item_id: int, count: int, slot: int, guid: str, local_id: int) -> bytes:
    """Build the 192-byte ItemParams struct expected by CItemManager::AddItem (0x006123C0)."""
    buf = bytearray(ITEM_STRUCT_SIZE)
    struct.pack_into("<iii", buf, 0x00, int(item_id), int(count), int(slot))
    guid_bytes = guid.encode("ascii", errors="replace")[:15]
    buf[0x0C : 0x0C + len(guid_bytes)] = guid_bytes
    struct.pack_into("<II", buf, 0x1C, len(guid_bytes), 15)
    struct.pack_into("<i", buf, 0x28, int(local_id))
    struct.pack_into("<fff", buf, 0x80, 1.0, 1.0, 1.0)
    return bytes(buf)


def call_add_item(
    proc: GameProcess, item_id: int, count: int, slot: int, guid: str, local_id: int
) -> None:
    """Invoke CItemManager::AddItem(mgr, params) in the target process."""
    mgr = _get_item_manager(proc)
    params_data = _build_add_item_params(item_id, count, slot, guid, local_id)
    params_addr = proc.alloc(ITEM_STRUCT_SIZE)
    try:
        proc.write_bytes(params_addr, params_data)
        # push params_addr; push mgr; mov eax, FN_ADD_ITEM; call eax; ret
        stub = (
            b"\x68" + struct.pack("<I", params_addr)
            + b"\x68" + struct.pack("<I", mgr)
            + b"\xB8" + struct.pack("<I", FN_ADD_ITEM)
            + b"\xFF\xD0"
            + b"\xC3"
        )
        proc.run_stub(stub)
    finally:
        proc.free(params_addr)


def call_equip_item(proc: GameProcess, local_id: int, new_slot: int, sync: bool = True) -> None:
    """Invoke CItemManager::EquipItem (0x00611680) with edi=mgr, args=(local_id, new_slot, sync)."""
    mgr = _get_item_manager(proc)
    # push edi; mov edi, mgr; push sync; push new_slot; push local_id; mov eax, FN; call eax; pop edi; ret
    stub = (
        b"\x57"
        + b"\xBF" + struct.pack("<I", mgr)
        + b"\x68" + struct.pack("<I", 1 if sync else 0)
        + b"\x68" + struct.pack("<i", int(new_slot))
        + b"\x68" + struct.pack("<i", int(local_id))
        + b"\xB8" + struct.pack("<I", FN_EQUIP_ITEM)
        + b"\xFF\xD0"
        + b"\x5F"
        + b"\xC3"
    )
    proc.run_stub(stub)


def call_remove_item(proc: GameProcess, local_id: int, sync: bool = True) -> None:
    """Invoke CItemManager::RemoveItem (0x00612970) with ecx=mgr, args=(local_id, sync)."""
    mgr = _get_item_manager(proc)
    # mov ecx, mgr; push sync; push local_id; mov eax, FN; call eax; ret
    stub = (
        b"\xB9" + struct.pack("<I", mgr)
        + b"\x68" + struct.pack("<I", 1 if sync else 0)
        + b"\x68" + struct.pack("<i", int(local_id))
        + b"\xB8" + struct.pack("<I", FN_REMOVE_ITEM)
        + b"\xFF\xD0"
        + b"\xC3"
    )
    proc.run_stub(stub)


def call_holster_weapon(proc: GameProcess) -> None:
    """
    Immediately hide all drawn 3D weapon models (via vtable+0x7C SetVisible(false))
    and switch CWeaponManager to Unarmed (slot 0) before modifying equipped slots,
    preventing leftover 3D weapon models from staying stuck in the player's hand.
    """
    cm = proc.read_uint32(ADDR_CHAR_MANAGER_PTR)
    if cm < 0x10000:
        return
    p_begin = proc.read_uint32(cm + 0x78)
    p_end = proc.read_uint32(cm + 0x7C)
    if p_begin < 0x10000 or p_end <= p_begin:
        return
    player = proc.read_uint32(p_begin)
    if player < 0x10000:
        return
    eq = proc.read_uint32(player + 0x15D4)
    if eq < 0x10000:
        return
    wm = proc.read_uint32(eq + 0x480)
    if wm < 0x10000:
        return

    # 1. Hide any currently visible/drawn 3D weapon and its attachments immediately
    for i in range(14):
        w = proc.read_uint32(wm + 0x34 + i * 8)
        if w < 0x10000:
            continue
        a2 = proc.read_bytes(w + 0xA2, 1)[0]
        f3a = proc.read_bytes(w + 0x3A, 1)[0]
        if a2 or (f3a & 1):
            vt = proc.read_uint32(w)
            if vt > 0x10000:
                fn_set_visible = proc.read_uint32(vt + 0x7C)
                if fn_set_visible > 0x10000:
                    stub_hide = (
                        b"\x6A\x00"
                        + b"\xB9" + struct.pack("<I", w)
                        + b"\xB8" + struct.pack("<I", fn_set_visible)
                        + b"\xFF\xD0\xC3"
                    )
                    proc.run_stub(stub_hide)
            if a2:
                proc.write_bytes(w + 0xA2, b"\x00")

    # 2. Switch active slot to Unarmed (jump-table index 1 -> slot[0])
    stub_unarmed = (
        b"\x56"
        + b"\xBE" + struct.pack("<I", wm)
        + b"\xB8" + struct.pack("<I", 1)
        + b"\xB9" + struct.pack("<I", FN_SWITCH_WEAPON_SLOT)
        + b"\xFF\xD1"
        + b"\x5E\xC3"
    )
    proc.run_stub(stub_unarmed)


def call_refresh_weapons(proc: GameProcess) -> None:
    """
    Invoke CItemManager::RebuildEquipped (0x00611CF0) with ecx=mgr+0x54.
    Cleanly resets the active held weapon (preventing stale-weapon shoot crashes)
    and reloads 3D equipped weapons in-game without opening the inventory.
    """
    mgr = _get_item_manager(proc)
    iface = mgr + 0x54
    stub = (
        b"\xB9" + struct.pack("<I", iface)
        + b"\xB8" + struct.pack("<I", FN_REFRESH_WEAPONS)
        + b"\xFF\xD0"
        + b"\xC3"
    )
    proc.run_stub(stub)


def apply_live_inventory(
    proc: GameProcess,
    desired_items: List[Dict[str, Any]],
    guid_to_local_id: Dict[str, int],
) -> Tuple[int, int, int, int]:
    """
    Synchronize desired_items into the running game's CItemManager.

    Returns:
        (added_count, removed_count, moved_count, updated_count)
    """
    current_live = read_live_inventory(proc)
    live_by_local: Dict[int, Dict[str, Any]] = {
        it["local_id"]: it for it in current_live if it["local_id"] != 0
    }
    live_by_guid: Dict[str, Dict[str, Any]] = {it["guid"]: it for it in current_live}

    max_local_id = max([it["local_id"] for it in current_live] + [999])
    existing_guids = {it["guid"] for it in current_live}

    def _next_guid() -> str:
        nonlocal max_local_id
        max_local_id += 1
        while str(max_local_id) in existing_guids:
            max_local_id += 1
        g = str(max_local_id)
        existing_guids.add(g)
        return g

    # Match desired items to existing live items
    matched_local_ids = set()
    matched_pairs: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    to_add: List[Dict[str, Any]] = []

    for d_item in desired_items:
        d_guid = str(d_item.get("guid", ""))
        lid = guid_to_local_id.get(d_guid)
        live_match = live_by_local.get(lid) if lid is not None else live_by_guid.get(d_guid)
        if live_match and live_match["local_id"] not in matched_local_ids:
            matched_local_ids.add(live_match["local_id"])
            matched_pairs.append((d_item, live_match))
        else:
            to_add.append(d_item)

    will_change_structure = bool(to_add) or any(
        live_it["local_id"] != 0 and live_it["local_id"] not in matched_local_ids
        for live_it in current_live
    ) or any(
        int(d_item.get("slot", 1)) != live_it["slot"]
        for d_item, live_it in matched_pairs
    )
    if will_change_structure:
        call_holster_weapon(proc)

    # 1. Remove items no longer present
    removed = 0
    for live_it in current_live:
        if live_it["local_id"] != 0 and live_it["local_id"] not in matched_local_ids:
            call_remove_item(proc, live_it["local_id"], sync=True)
            removed += 1

    # 2. Move items to backpack (slot 1) first if they are vacating a slot, then to target slots
    moved = 0
    for d_item, live_it in matched_pairs:
        target_slot = int(d_item.get("slot", 1))
        if target_slot == 1 and live_it["slot"] != 1:
            call_equip_item(proc, live_it["local_id"], 1, sync=True)
            moved += 1
    for d_item, live_it in matched_pairs:
        target_slot = int(d_item.get("slot", 1))
        if target_slot != 1 and live_it["slot"] != target_slot:
            call_equip_item(proc, live_it["local_id"], target_slot, sync=True)
            moved += 1

    # 3. Update health/count on existing items (re-read addresses after removals)
    updated = 0
    refreshed = {it["local_id"]: it for it in read_live_inventory(proc)}
    for d_item, live_it in matched_pairs:
        cur = refreshed.get(live_it["local_id"])
        if not cur:
            continue
        target_health = int(round(float(d_item.get("health", -2))))
        if cur["health"] != target_health:
            proc.write_int32(cur["addr"] + OFF_ITEM_COUNT, target_health)
            updated += 1

    # 4. Add new items
    added = 0
    for d_item in to_add:
        new_guid = _next_guid()
        new_lid = int(new_guid)
        target_health = int(round(float(d_item.get("health", -2))))
        target_slot = int(d_item.get("slot", 1))
        call_add_item(
            proc,
            item_id=int(d_item["item_id"]),
            count=target_health,
            slot=target_slot,
            guid=new_guid,
            local_id=new_lid,
        )
        added += 1

    if added or removed or moved:
        call_refresh_weapons(proc)

    return added, removed, moved, updated
