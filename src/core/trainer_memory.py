"""Win32 memory, module enumeration, AOB scanning, and PE export resolution for 32-bit x86 targets."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import re
import struct
from dataclasses import dataclass
from typing import Optional

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# Process access rights
PROCESS_ALL_ACCESS = 0x001F0FFF

# Toolhelp32 flags
TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010

# Memory allocation / protection flags
MEM_COMMIT = 0x00001000
MEM_RESERVE = 0x00002000
MEM_RELEASE = 0x00008000
PAGE_READONLY = 0x02
PAGE_READWRITE = 0x04
PAGE_WRITECOPY = 0x08
PAGE_EXECUTE_READ = 0x20
PAGE_EXECUTE_READWRITE = 0x40
PAGE_EXECUTE_WRITECOPY = 0x80
PAGE_GUARD = 0x100
PAGE_NOACCESS = 0x01

READABLE_PROTECT = (
    PAGE_READONLY
    | PAGE_READWRITE
    | PAGE_WRITECOPY
    | PAGE_EXECUTE_READ
    | PAGE_EXECUTE_READWRITE
    | PAGE_EXECUTE_WRITECOPY
)

WAIT_TIMEOUT = 0x00000102
STILL_ACTIVE = 259
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
ERROR_BAD_LENGTH = 24
MAX_PATH = 260
MAX_MODULE_NAME32 = 255


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * MAX_PATH),
    ]


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("th32ModuleID", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("GlblcntUsage", wintypes.DWORD),
        ("ProccntUsage", wintypes.DWORD),
        ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
        ("modBaseSize", wintypes.DWORD),
        ("hModule", wintypes.HMODULE),
        ("szModule", wintypes.WCHAR * (MAX_MODULE_NAME32 + 1)),
        ("szExePath", wintypes.WCHAR * MAX_PATH),
    ]


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wintypes.DWORD),
        ("PartitionId", wintypes.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


# Configure ctypes signatures
kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE

kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL
kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL

kernel32.Module32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32FirstW.restype = wintypes.BOOL
kernel32.Module32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32NextW.restype = wintypes.BOOL

kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE

kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL

kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.WaitForSingleObject.restype = wintypes.DWORD

kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.GetExitCodeProcess.restype = wintypes.BOOL

kernel32.ReadProcessMemory.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
kernel32.ReadProcessMemory.restype = wintypes.BOOL

kernel32.WriteProcessMemory.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
kernel32.WriteProcessMemory.restype = wintypes.BOOL

kernel32.VirtualAllocEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    wintypes.DWORD,
    wintypes.DWORD,
]
kernel32.VirtualAllocEx.restype = ctypes.c_void_p

kernel32.VirtualFreeEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    wintypes.DWORD,
]
kernel32.VirtualFreeEx.restype = wintypes.BOOL

kernel32.VirtualProtectEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
kernel32.VirtualProtectEx.restype = wintypes.BOOL

kernel32.VirtualQueryEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.POINTER(MEMORY_BASIC_INFORMATION),
    ctypes.c_size_t,
]
kernel32.VirtualQueryEx.restype = ctypes.c_size_t


@dataclass(frozen=True)
class ModuleInfo:
    name: str
    base_addr: int
    size: int
    exe_path: str


class MemoryError(RuntimeError):
    """Raised when a Win32 memory or AOB operation fails."""


def find_process_by_name(exe_name: str) -> Optional[int]:
    """Return the PID of the first process matching exe_name (case-insensitive), or None."""
    target = exe_name.lower()
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE:
        return None
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snap, ctypes.byref(entry)):
            return None
        while True:
            if entry.szExeFile.lower() == target:
                return int(entry.th32ProcessID)
            if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                break
        return None
    finally:
        kernel32.CloseHandle(snap)


def parse_aob_pattern(pattern: str) -> tuple[bytes, Optional[bytes]]:
    """Parse an AOB pattern like 'D9 91 ?? 00' into (needle_bytes, regex_pattern_or_None)."""
    tokens = pattern.strip().split()
    if not tokens:
        raise ValueError("Empty AOB pattern")
    has_wildcards = any(t in ("?", "??") for t in tokens)
    if not has_wildcards:
        return bytes(int(t, 16) for t in tokens), None

    regex_parts: list[bytes] = []
    for tok in tokens:
        if tok in ("?", "??"):
            regex_parts.append(b".")
        else:
            val = int(tok, 16)
            regex_parts.append(re.escape(bytes([val])))
    return b"", b"".join(regex_parts)


class ProcessHandle:
    """Manages an open handle to a 32-bit target process."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
        if not self.handle:
            err = ctypes.get_last_error()
            raise MemoryError(
                f"OpenProcess(PID={pid}) fehlgeschlagen (WinError {err}). "
                "Ggf. als Administrator starten."
            )
        self._module_cache: dict[str, ModuleInfo] = {}
        self._export_cache: dict[tuple[str, str], int] = {}

    def close(self) -> None:
        if self.handle:
            kernel32.CloseHandle(self.handle)
            self.handle = None

    def is_alive(self) -> bool:
        if not self.handle:
            return False
        if kernel32.WaitForSingleObject(self.handle, 0) != WAIT_TIMEOUT:
            return False
        exit_code = wintypes.DWORD(0)
        if not kernel32.GetExitCodeProcess(self.handle, ctypes.byref(exit_code)):
            return False
        return exit_code.value == STILL_ACTIVE

    def get_module(self, module_name: str, use_cache: bool = True) -> ModuleInfo:
        key = module_name.lower()
        if use_cache and key in self._module_cache:
            return self._module_cache[key]

        # TH32CS_SNAPMODULE32 is essential when a 64-bit host inspects a 32-bit WoW64 process.
        snap = INVALID_HANDLE_VALUE
        for _ in range(5):
            snap = kernel32.CreateToolhelp32Snapshot(
                TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, self.pid
            )
            if snap != INVALID_HANDLE_VALUE:
                break
            if ctypes.get_last_error() != ERROR_BAD_LENGTH:
                break

        if snap == INVALID_HANDLE_VALUE:
            err = ctypes.get_last_error()
            raise MemoryError(f"CreateToolhelp32Snapshot(MODULE32) fehlgeschlagen (WinError {err})")

        try:
            me = MODULEENTRY32W()
            me.dwSize = ctypes.sizeof(MODULEENTRY32W)
            if not kernel32.Module32FirstW(snap, ctypes.byref(me)):
                raise MemoryError(f"Module32FirstW fehlgeschlagen (WinError {ctypes.get_last_error()})")

            while True:
                mod_name_cur = me.szModule.lower()
                base = ctypes.cast(me.modBaseAddr, ctypes.c_void_p).value or 0
                info = ModuleInfo(
                    name=me.szModule,
                    base_addr=base,
                    size=int(me.modBaseSize),
                    exe_path=me.szExePath,
                )
                self._module_cache[mod_name_cur] = info
                if mod_name_cur == key:
                    return info
                if not kernel32.Module32NextW(snap, ctypes.byref(me)):
                    break
        finally:
            kernel32.CloseHandle(snap)

        raise MemoryError(f"Modul '{module_name}' im Zielprozess nicht gefunden.")

    def read_bytes(self, addr: int, size: int) -> bytes:
        buf = (ctypes.c_ubyte * size)()
        read = ctypes.c_size_t(0)
        ok = kernel32.ReadProcessMemory(
            self.handle, ctypes.c_void_p(addr), buf, size, ctypes.byref(read)
        )
        if not ok or read.value != size:
            err = ctypes.get_last_error()
            raise MemoryError(f"ReadProcessMemory @ 0x{addr:08X} ({size}B) fehlgeschlagen (WinError {err})")
        return bytes(buf)

    def write_bytes(self, addr: int, data: bytes) -> None:
        size = len(data)
        old_protect = wintypes.DWORD(0)
        changed_protect = bool(
            kernel32.VirtualProtectEx(
                self.handle,
                ctypes.c_void_p(addr),
                size,
                PAGE_EXECUTE_READWRITE,
                ctypes.byref(old_protect),
            )
        )
        try:
            buf = (ctypes.c_ubyte * size).from_buffer_copy(data)
            written = ctypes.c_size_t(0)
            ok = kernel32.WriteProcessMemory(
                self.handle, ctypes.c_void_p(addr), buf, size, ctypes.byref(written)
            )
            if not ok or written.value != size:
                err = ctypes.get_last_error()
                raise MemoryError(
                    f"WriteProcessMemory @ 0x{addr:08X} ({size}B) fehlgeschlagen (WinError {err})"
                )
        finally:
            if changed_protect:
                dummy = wintypes.DWORD(0)
                kernel32.VirtualProtectEx(
                    self.handle, ctypes.c_void_p(addr), size, old_protect.value, ctypes.byref(dummy)
                )

    def read_u16(self, addr: int) -> int:
        return struct.unpack("<H", self.read_bytes(addr, 2))[0]

    def read_u32(self, addr: int) -> int:
        return struct.unpack("<I", self.read_bytes(addr, 4))[0]

    def read_float(self, addr: int) -> float:
        return struct.unpack("<f", self.read_bytes(addr, 4))[0]

    def write_float(self, addr: int, value: float) -> None:
        self.write_bytes(addr, struct.pack("<f", value))

    def alloc(self, size: int = 0x1000) -> int:
        addr = kernel32.VirtualAllocEx(
            self.handle,
            None,
            size,
            MEM_COMMIT | MEM_RESERVE,
            PAGE_EXECUTE_READWRITE,
        )
        if not addr:
            err = ctypes.get_last_error()
            raise MemoryError(f"VirtualAllocEx ({size}B) fehlgeschlagen (WinError {err})")
        if addr >= 0x100000000:
            self.free(addr)
            raise MemoryError(f"VirtualAllocEx lieferte 64-Bit-Adresse 0x{addr:X} für 32-Bit-Zielprozess.")
        return int(addr)

    def free(self, addr: int) -> None:
        if addr:
            kernel32.VirtualFreeEx(self.handle, ctypes.c_void_p(addr), 0, MEM_RELEASE)

    def aob_scan_module(self, module_name: str, pattern: str) -> int:
        """Scan the target 32-bit module for the first match of pattern."""
        mod = self.get_module(module_name)
        needle, regex_pat = parse_aob_pattern(pattern)
        compiled_re = re.compile(regex_pat, re.DOTALL) if regex_pat is not None else None

        start = mod.base_addr
        end = mod.base_addr + mod.size
        cursor = start
        mbi = MEMORY_BASIC_INFORMATION()

        while cursor < end:
            res = kernel32.VirtualQueryEx(
                self.handle, ctypes.c_void_p(cursor), ctypes.byref(mbi), ctypes.sizeof(mbi)
            )
            if not res:
                break
            region_base = mbi.BaseAddress or cursor
            region_size = mbi.RegionSize
            next_cursor = region_base + region_size

            is_committed = mbi.State == MEM_COMMIT
            is_readable = bool(mbi.Protect & READABLE_PROTECT) and not bool(
                mbi.Protect & (PAGE_GUARD | PAGE_NOACCESS)
            )

            if is_committed and is_readable:
                scan_start = max(region_base, start)
                scan_end = min(next_cursor, end)
                scan_len = scan_end - scan_start
                if scan_len > 0:
                    try:
                        chunk = self.read_bytes(scan_start, scan_len)
                    except MemoryError:
                        chunk = b""
                    if chunk:
                        if compiled_re is None:
                            idx = chunk.find(needle)
                            if idx != -1:
                                return scan_start + idx
                        else:
                            m = compiled_re.search(chunk)
                            if m is not None:
                                return scan_start + m.start()

            if next_cursor <= cursor:
                break
            cursor = next_cursor

        raise MemoryError(f"AOB-Signatur in '{module_name}' nicht gefunden: {pattern}")

    def resolve_export_32(self, module_name: str, func_name: str) -> int:
        """Resolve a 32-bit exported function address directly from the target process's PE EAT."""
        cache_key = (module_name.lower(), func_name)
        if cache_key in self._export_cache:
            return self._export_cache[cache_key]

        mod = self.get_module(module_name)
        base = mod.base_addr

        dos_sig = self.read_u16(base)
        if dos_sig != 0x5A4D:  # 'MZ'
            raise MemoryError(f"Ungültiger DOS-Header in {module_name}")
        e_lfanew = self.read_u32(base + 0x3C)
        pe_sig = self.read_u32(base + e_lfanew)
        if pe_sig != 0x00004550:  # 'PE\0\0'
            raise MemoryError(f"Ungültiger PE-Header in {module_name}")

        # 32-bit OptionalHeader starts at e_lfanew + 24; DataDirectory[0] (Export) is at +96
        magic = self.read_u16(base + e_lfanew + 24)
        if magic != 0x10B:  # IMAGE_NT_OPTIONAL_HDR32_MAGIC
            raise MemoryError(f"{module_name} ist kein 32-Bit PE-Modul (magic=0x{magic:X})")

        export_rva = self.read_u32(base + e_lfanew + 24 + 96)
        export_size = self.read_u32(base + e_lfanew + 24 + 100)
        if export_rva == 0:
            raise MemoryError(f"{module_name} hat keine Export-Tabelle")

        exp_base = base + export_rva
        num_names = self.read_u32(exp_base + 0x18)
        addr_funcs_rva = self.read_u32(exp_base + 0x1C)
        addr_names_rva = self.read_u32(exp_base + 0x20)
        addr_ords_rva = self.read_u32(exp_base + 0x24)

        names_table = self.read_bytes(base + addr_names_rva, num_names * 4)
        ords_table = self.read_bytes(base + addr_ords_rva, num_names * 2)

        target_bytes = func_name.encode("ascii")
        for i in range(num_names):
            name_rva = struct.unpack_from("<I", names_table, i * 4)[0]
            raw = self.read_bytes(base + name_rva, len(target_bytes) + 1)
            if raw[:-1] == target_bytes and raw[-1] == 0:
                ordinal = struct.unpack_from("<H", ords_table, i * 2)[0]
                func_rva = self.read_u32(base + addr_funcs_rva + ordinal * 4)
                if export_rva <= func_rva < export_rva + export_size:
                    raise MemoryError(f"Export {module_name}!{func_name} ist ein Forwarder.")
                resolved = base + func_rva
                self._export_cache[cache_key] = resolved
                return resolved

        raise MemoryError(f"Funktion '{func_name}' nicht in {module_name} gefunden.")
