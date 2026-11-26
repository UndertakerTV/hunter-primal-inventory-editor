"""All 10 cheat definitions, 32-bit x86 code-cave builders, and enable/disable lifecycle."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Callable, Optional

from .trainer_assembler import assemble_x86, make_jmp_patch
from .trainer_memory import MemoryError, ProcessHandle

TARGET_MODULE = "thehunterprimal.exe"


@dataclass(frozen=True)
class LiveParamSpec:
    key: str
    label: str
    min_val: float
    max_val: float
    step: float
    default_val: float
    decimals: int = 2
    suffix: str = ""


@dataclass
class ActiveCheatState:
    patches: list[tuple[int, bytes]] = field(default_factory=list)
    allocs: list[int] = field(default_factory=list)
    param_addrs: dict[str, int] = field(default_factory=dict)


@dataclass
class CheatSpec:
    id: str
    name: str
    description: str
    category: str
    default_hotkey: str
    enable_fn: Callable[[ProcessHandle, dict[str, float]], ActiveCheatState]
    live_params: list[LiveParamSpec] = field(default_factory=list)


def _rollback(proc: ProcessHandle, state: ActiveCheatState) -> None:
    for addr, orig in reversed(state.patches):
        try:
            proc.write_bytes(addr, orig)
        except Exception:
            pass
    for alloc_addr in state.allocs:
        try:
            proc.free(alloc_addr)
        except Exception:
            pass


def disable_cheat(proc: ProcessHandle, state: ActiveCheatState) -> None:
    """Restore original bytes and release any allocated code-cave memory."""
    errors: list[str] = []
    for addr, orig in reversed(state.patches):
        try:
            proc.write_bytes(addr, orig)
        except Exception as exc:
            errors.append(str(exc))
    for alloc_addr in state.allocs:
        try:
            proc.free(alloc_addr)
        except Exception as exc:
            errors.append(str(exc))
    if errors:
        raise MemoryError("; ".join(errors))


# ---------------------------------------------------------------------------
# 1. Unlimited Health
# ---------------------------------------------------------------------------
def _enable_godmode(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    addr = proc.aob_scan_module(
        TARGET_MODULE, "D9 91 A8 00 00 00 D9 81 A4 00 00 00 DE D9 DF E0"
    )
    patch_len = 6
    orig = proc.read_bytes(addr, patch_len)
    ret_addr = addr + patch_len

    cave = proc.alloc(0x1000)
    state = ActiveCheatState(allocs=[cave])
    try:
        asm = f"""
            push eax
            mov eax, dword ptr [ecx+0xA4]
            mov dword ptr [ecx+0xA8], eax
            pop eax
            jmp 0x{ret_addr:X}
        """
        code = assemble_x86(asm, cave)
        proc.write_bytes(cave, code)
        proc.write_bytes(addr, make_jmp_patch(addr, cave, patch_len))
        state.patches.append((addr, orig))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 2. Unlimited Stamina
# ---------------------------------------------------------------------------
def _enable_stamina(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    base = proc.aob_scan_module(
        TARGET_MODULE, "DD D9 D9 5C 24 08 D9 44 24 08 D9 59 40 59 C2 04 00"
    )
    patch_addr = base + 0x0A
    patch_len = 7
    orig = proc.read_bytes(patch_addr, patch_len)

    cave = proc.alloc(0x1000)
    state = ActiveCheatState(allocs=[cave])
    try:
        asm = """
            push eax
            fcom dword ptr [ecx+0x40]
            fnstsw ax
            sahf
            pop eax
            jb skip_write
            fstp dword ptr [ecx+0x40]
            pop ecx
            ret 4
        skip_write:
            fstp st(0)
            pop ecx
            ret 4
        """
        code = assemble_x86(asm, cave)
        proc.write_bytes(cave, code)
        proc.write_bytes(patch_addr, make_jmp_patch(patch_addr, cave, patch_len))
        state.patches.append((patch_addr, orig))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 3. No Reload
# ---------------------------------------------------------------------------
def _enable_no_reload(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    base = proc.aob_scan_module(
        TARGET_MODULE, "8B 8B 34 01 00 00 8B C1 C1 E8 08 83 E8 01 C1 E0 08 33 C1"
    )
    patch_addr = base + 0x0B
    orig = proc.read_bytes(patch_addr, 3)
    proc.write_bytes(patch_addr, b"\x83\xE8\x00")
    return ActiveCheatState(patches=[(patch_addr, orig)])


# ---------------------------------------------------------------------------
# 4. Unlimited Ammo
# ---------------------------------------------------------------------------
def _enable_unlimited_ammo(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    save_addr = proc.aob_scan_module(
        TARGET_MODULE,
        "51 56 8B 70 2C 57 8B 7E 50 57 E8 61 62 58 00 8B 4C 24 18 8B 54 24 14",
    )
    ram_base = proc.aob_scan_module(
        TARGET_MODULE,
        "8B 7C 24 4C 29 7B 04 68 84 54 CE 00 8D 4C 24 28",
    )
    ram_addr = ram_base + 0x04

    orig_save = proc.read_bytes(save_addr, 5)
    orig_ram = proc.read_bytes(ram_addr, 8)

    ret_save = save_addr + 5
    ret_ram = ram_addr + 8

    cave = proc.alloc(0x1000)
    newmem_save = cave
    newmem_ram = cave + 0x40
    state = ActiveCheatState(allocs=[cave])
    try:
        asm_save = f"""
            cmp dword ptr [esp+0x08], 0
            jl skip_save
            push ecx
            push esi
            mov esi, dword ptr [eax+0x2C]
            jmp 0x{ret_save:X}
        skip_save:
            ret 8
        """
        asm_ram = f"""
            cmp edi, 0
            jg skip_sub
            sub dword ptr [ebx+0x04], edi
        skip_sub:
            push 0x00CE5484
            jmp 0x{ret_ram:X}
        """
        proc.write_bytes(newmem_save, assemble_x86(asm_save, newmem_save))
        proc.write_bytes(newmem_ram, assemble_x86(asm_ram, newmem_ram))

        proc.write_bytes(save_addr, make_jmp_patch(save_addr, newmem_save, 5))
        state.patches.append((save_addr, orig_save))

        proc.write_bytes(ram_addr, make_jmp_patch(ram_addr, newmem_ram, 8))
        state.patches.append((ram_addr, orig_ram))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 5. speedhack v.3
# ---------------------------------------------------------------------------
def _enable_speedhack(proc: ProcessHandle, params: dict[str, float]) -> ActiveCheatState:
    addr = proc.aob_scan_module(
        TARGET_MODULE, "D9 45 08 D9 54 24 18 8B 0D 00 32 26 01 D9 E8"
    )
    patch_len = 7
    orig = proc.read_bytes(addr, patch_len)
    ret_addr = addr + patch_len

    cave = proc.alloc(0x1000)
    speed_mult_addr = cave
    code_addr = cave + 0x10
    speed_val = float(params.get("speed_mult", 3.0))

    state = ActiveCheatState(allocs=[cave], param_addrs={"speed_mult": speed_mult_addr})
    try:
        proc.write_float(speed_mult_addr, speed_val)
        asm = f"""
            fld dword ptr [ebp+0x08]
            cmp dword ptr [ebx-0xE0], 0x00CFD20C
            jne code_lbl
            fmul dword ptr [0x{speed_mult_addr:X}]
        code_lbl:
            fst dword ptr [esp+0x18]
            jmp 0x{ret_addr:X}
        """
        proc.write_bytes(code_addr, assemble_x86(asm, code_addr))
        proc.write_bytes(addr, make_jmp_patch(addr, code_addr, patch_len))
        state.patches.append((addr, orig))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 6. MaxSlope deactivated
# ---------------------------------------------------------------------------
def _enable_max_slope(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    base = proc.aob_scan_module(
        TARGET_MODULE,
        "8B 45 08 D9 44 24 04 8B 88 84 00 00 00 D9 99 A4 00 00 00 8B E5 5D C2 08 00",
    )
    patch_addr = base + 0x0D
    patch_len = 6
    orig = proc.read_bytes(patch_addr, patch_len)
    ret_addr = patch_addr + patch_len

    cave = proc.alloc(0x1000)
    state = ActiveCheatState(allocs=[cave])
    try:
        asm = f"""
            push edx
            mov edx, dword ptr [eax+0x0C]
            test edx, edx
            je not_player
            cmp dword ptr [edx], 0x00CFD20C
            jne not_player
            pop edx
            fstp st(0)
            mov dword ptr [ecx+0xA4], 0xBF800000
            jmp 0x{ret_addr:X}
        not_player:
            pop edx
            fstp dword ptr [ecx+0xA4]
            jmp 0x{ret_addr:X}
        """
        proc.write_bytes(cave, assemble_x86(asm, cave))
        proc.write_bytes(patch_addr, make_jmp_patch(patch_addr, cave, patch_len))
        state.patches.append((patch_addr, orig))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 7. Fly Skript (shift: boost)
# ---------------------------------------------------------------------------
def build_fly_asm(
    cave: int, ret_addr: int, get_async_key_state_addr: int
) -> tuple[str, int, int, int]:
    """Return (asm_source, code_addr, fly_speed_addr, fly_turbo_addr)."""
    fly_init = cave + 0x00
    fly_pos_x = cave + 0x04
    fly_pos_y = cave + 0x08
    fly_pos_z = cave + 0x0C
    fly_speed = cave + 0x10
    fly_turbo = cave + 0x14
    fly_cur_speed = cave + 0x18
    code_addr = cave + 0x20

    asm = f"""
        cmp dword ptr [edi-0xE0], 0x00CFD20C
        jne code_fly

        cmp dword ptr [0x{fly_init:X}], 0
        jne check_keys
        mov eax, dword ptr [edi+0x30]
        mov dword ptr [0x{fly_pos_x:X}], eax
        mov eax, dword ptr [edi+0x34]
        mov dword ptr [0x{fly_pos_y:X}], eax
        mov eax, dword ptr [edi+0x38]
        mov dword ptr [0x{fly_pos_z:X}], eax
        mov dword ptr [0x{fly_init:X}], 1

    check_keys:
        push eax
        push ecx
        push edx

        mov eax, dword ptr [0x{fly_speed:X}]
        mov dword ptr [0x{fly_cur_speed:X}], eax
        push 0x10
        call 0x{get_async_key_state_addr:X}
        test ax, 0x8000
        je no_turbo
        movss xmm0, dword ptr [0x{fly_cur_speed:X}]
        mulss xmm0, dword ptr [0x{fly_turbo:X}]
        movss dword ptr [0x{fly_cur_speed:X}], xmm0
    no_turbo:

    check_space:
        push 0x20
        call 0x{get_async_key_state_addr:X}
        test ax, 0x8000
        je check_ctrl
        movss xmm0, dword ptr [0x{fly_pos_y:X}]
        addss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss dword ptr [0x{fly_pos_y:X}], xmm0

    check_ctrl:
        push 0x11
        call 0x{get_async_key_state_addr:X}
        test ax, 0x8000
        je check_w
        movss xmm0, dword ptr [0x{fly_pos_y:X}]
        subss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss dword ptr [0x{fly_pos_y:X}], xmm0

    check_w:
        push 0x57
        call 0x{get_async_key_state_addr:X}
        test ax, 0x8000
        je check_s
        movss xmm0, dword ptr [edi+0x20]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss xmm1, dword ptr [0x{fly_pos_x:X}]
        subss xmm1, xmm0
        movss dword ptr [0x{fly_pos_x:X}], xmm1

        movss xmm0, dword ptr [edi+0x24]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss xmm1, dword ptr [0x{fly_pos_y:X}]
        subss xmm1, xmm0
        movss dword ptr [0x{fly_pos_y:X}], xmm1

        movss xmm0, dword ptr [edi+0x28]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss xmm1, dword ptr [0x{fly_pos_z:X}]
        subss xmm1, xmm0
        movss dword ptr [0x{fly_pos_z:X}], xmm1

    check_s:
        push 0x53
        call 0x{get_async_key_state_addr:X}
        test ax, 0x8000
        je check_d
        movss xmm0, dword ptr [edi+0x20]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        addss xmm0, dword ptr [0x{fly_pos_x:X}]
        movss dword ptr [0x{fly_pos_x:X}], xmm0

        movss xmm0, dword ptr [edi+0x24]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        addss xmm0, dword ptr [0x{fly_pos_y:X}]
        movss dword ptr [0x{fly_pos_y:X}], xmm0

        movss xmm0, dword ptr [edi+0x28]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        addss xmm0, dword ptr [0x{fly_pos_z:X}]
        movss dword ptr [0x{fly_pos_z:X}], xmm0

    check_d:
        push 0x44
        call 0x{get_async_key_state_addr:X}
        test ax, 0x8000
        je check_a
        movss xmm0, dword ptr [edi+0x00]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        addss xmm0, dword ptr [0x{fly_pos_x:X}]
        movss dword ptr [0x{fly_pos_x:X}], xmm0

        movss xmm0, dword ptr [edi+0x04]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        addss xmm0, dword ptr [0x{fly_pos_y:X}]
        movss dword ptr [0x{fly_pos_y:X}], xmm0

        movss xmm0, dword ptr [edi+0x08]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        addss xmm0, dword ptr [0x{fly_pos_z:X}]
        movss dword ptr [0x{fly_pos_z:X}], xmm0

    check_a:
        push 0x41
        call 0x{get_async_key_state_addr:X}
        test ax, 0x8000
        je end_keys
        movss xmm0, dword ptr [edi+0x00]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss xmm1, dword ptr [0x{fly_pos_x:X}]
        subss xmm1, xmm0
        movss dword ptr [0x{fly_pos_x:X}], xmm1

        movss xmm0, dword ptr [edi+0x04]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss xmm1, dword ptr [0x{fly_pos_y:X}]
        subss xmm1, xmm0
        movss dword ptr [0x{fly_pos_y:X}], xmm1

        movss xmm0, dword ptr [edi+0x08]
        mulss xmm0, dword ptr [0x{fly_cur_speed:X}]
        movss xmm1, dword ptr [0x{fly_pos_z:X}]
        subss xmm1, xmm0
        movss dword ptr [0x{fly_pos_z:X}], xmm1

    end_keys:
        pop edx
        pop ecx
        pop eax

    apply_fly_pos:
        mov eax, dword ptr [0x{fly_pos_x:X}]
        mov dword ptr [esi+0x30], eax
        mov eax, dword ptr [0x{fly_pos_y:X}]
        mov dword ptr [esi+0x34], eax
        mov eax, dword ptr [0x{fly_pos_z:X}]
        mov dword ptr [esi+0x38], eax

    code_fly:
        rep movsd dword ptr es:[edi], dword ptr [esi]
        pop edi
        pop esi
        pop ebx
        jmp 0x{ret_addr:X}
    """
    return asm, code_addr, fly_speed, fly_turbo


def _enable_fly(proc: ProcessHandle, params: dict[str, float]) -> ActiveCheatState:
    base = proc.aob_scan_module(
        TARGET_MODULE, "8B FB B9 10 00 00 00 8B F0 F3 A5 5F 5E 5B 8B E5 5D"
    )
    patch_addr = base + 0x09
    patch_len = 5
    orig = proc.read_bytes(patch_addr, patch_len)
    ret_addr = patch_addr + patch_len

    get_async_key_state = proc.resolve_export_32("user32.dll", "GetAsyncKeyState")

    cave = proc.alloc(0x1000)
    asm, code_addr, fly_speed_addr, fly_turbo_addr = build_fly_asm(
        cave, ret_addr, get_async_key_state
    )
    state = ActiveCheatState(
        allocs=[cave],
        param_addrs={"fly_speed": fly_speed_addr, "fly_turbo": fly_turbo_addr},
    )
    try:
        # Initialize 7 dwords: init=0, pos=(0,0,0), fly_speed, fly_turbo, cur_speed=0
        fly_speed_val = float(params.get("fly_speed", 0.4))
        fly_turbo_val = float(params.get("fly_turbo", 10.0))
        header = struct.pack("<IIIIffI", 0, 0, 0, 0, fly_speed_val, fly_turbo_val, 0)
        proc.write_bytes(cave, header)
        proc.write_bytes(code_addr, assemble_x86(asm, code_addr))
        proc.write_bytes(patch_addr, make_jmp_patch(patch_addr, code_addr, patch_len))
        state.patches.append((patch_addr, orig))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 8. No Recoil
# ---------------------------------------------------------------------------
def _enable_no_recoil(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    addr1 = proc.aob_scan_module(
        TARGET_MODULE, "D9 81 C0 01 00 00 D9 81 BC 01 00 00 DC C8 D9 C1"
    )
    base2 = proc.aob_scan_module(
        TARGET_MODULE, "DD D8 8B C1 D9 80 B8 01 00 00 83 EC 08 D9 5C 24 04"
    )
    addr2 = base2 + 0x04

    orig1 = proc.read_bytes(addr1, 6)
    orig2 = proc.read_bytes(addr2, 6)
    ret1 = addr1 + 6
    ret2 = addr2 + 6

    cave = proc.alloc(0x1000)
    newmem1 = cave
    newmem2 = cave + 0x80
    state = ActiveCheatState(allocs=[cave])
    try:
        asm1 = f"""
            mov dword ptr [ecx+0x1AC], 0
            mov dword ptr [ecx+0x1B0], 0
            mov dword ptr [ecx+0x1B4], 0
            mov dword ptr [ecx+0x1B8], 0
            mov dword ptr [ecx+0x1BC], 0
            mov dword ptr [ecx+0x1C0], 0
            mov dword ptr [ecx+0x1C4], 0
            mov dword ptr [ecx+0x1C8], 0
            mov dword ptr [ecx+0x1CC], 0
            fld dword ptr [ecx+0x1C0]
            jmp 0x{ret1:X}
        """
        asm2 = f"""
            mov dword ptr [eax+0x1AC], 0
            mov dword ptr [eax+0x1B0], 0
            mov dword ptr [eax+0x1B4], 0
            mov dword ptr [eax+0x1B8], 0
            mov dword ptr [eax+0x1BC], 0
            mov dword ptr [eax+0x1C0], 0
            mov dword ptr [eax+0x1C4], 0
            mov dword ptr [eax+0x1C8], 0
            mov dword ptr [eax+0x1CC], 0
            fld dword ptr [eax+0x1B8]
            jmp 0x{ret2:X}
        """
        proc.write_bytes(newmem1, assemble_x86(asm1, newmem1))
        proc.write_bytes(newmem2, assemble_x86(asm2, newmem2))

        proc.write_bytes(addr1, make_jmp_patch(addr1, newmem1, 6))
        state.patches.append((addr1, orig1))

        proc.write_bytes(addr2, make_jmp_patch(addr2, newmem2, 6))
        state.patches.append((addr2, orig2))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 9. No Sway
# ---------------------------------------------------------------------------
def _enable_no_sway(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    base = proc.aob_scan_module(
        TARGET_MODULE,
        "D9 00 5F D8 44 24 0C 5E D9 18 D9 45 00 D8 44 24 0C D9 5D 00 5D 5B",
    )
    addr1 = base + 0x03
    addr2 = base + 0x0D
    orig1 = proc.read_bytes(addr1, 4)
    orig2 = proc.read_bytes(addr2, 4)
    nops = b"\x90\x90\x90\x90"

    state = ActiveCheatState()
    try:
        proc.write_bytes(addr1, nops)
        state.patches.append((addr1, orig1))
        proc.write_bytes(addr2, nops)
        state.patches.append((addr2, orig2))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 10. One Hit Kill
# ---------------------------------------------------------------------------
def _enable_one_hit_kill(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    mod = proc.get_module(TARGET_MODULE)
    patch_addr = mod.base_addr + 0x2CE3A0
    patch_len = 6
    orig = proc.read_bytes(patch_addr, patch_len)
    expected = b"\xD9\x96\xA8\x00\x00\x00"
    if orig != expected:
        raise MemoryError(
            f"One Hit Kill: Unerwartete Bytes @ 0x{patch_addr:08X} "
            f"(gefunden: {orig.hex(' ').upper()}, erwartet: {expected.hex(' ').upper()})."
        )
    ret_addr = patch_addr + patch_len

    cave = proc.alloc(0x1000)
    state = ActiveCheatState(allocs=[cave])
    try:
        asm = f"""
            test esi, esi
            jz originalcode
            cmp dword ptr [esi], 0x00CFD20C
            je originalcode
            cmp dword ptr [esi+0xA8], 0
            je originalcode

            fcom dword ptr [esi+0xA8]
            push eax
            fnstsw ax
            sahf
            pop eax
            jae originalcode

            fst dword ptr [esi+0xA8]
            mov dword ptr [esi+0xA8], 0
            jmp exit_lbl
        originalcode:
            fst dword ptr [esi+0xA8]
        exit_lbl:
            jmp 0x{ret_addr:X}
        """
        proc.write_bytes(cave, assemble_x86(asm, cave))
        proc.write_bytes(patch_addr, make_jmp_patch(patch_addr, cave, patch_len))
        state.patches.append((patch_addr, orig))
        return state
    except Exception:
        _rollback(proc, state)
        raise


def _enable_freeze_dinos(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    """Freeze dinosaur movement (root-motion + AI coords) and prevent aggression/attacks."""
    addr_speed = proc.aob_scan_module(
        TARGET_MODULE, "89 96 34 01 00 00 74 58 D9 86 38 01 00 00 8B 44 24 1C"
    )
    addr_move = proc.aob_scan_module(
        TARGET_MODULE, "8B 10 8B 8E FC 11 00 00 89 11 8B 50 04 89 51 04"
    )
    addr_state = proc.aob_scan_module(
        TARGET_MODULE, "8B 45 0C 83 F8 0D 74 26 3B 83 8C 12 00 00 74 1E 83 F8 0A"
    )
    addr_aggro = proc.aob_scan_module(
        TARGET_MODULE, "B8 0A 00 00 00 39 85 8C 12 00 00 0F 84 AB 04 00 00"
    )
    addr_atk = proc.aob_scan_module(
        TARGET_MODULE, "55 8B EC 83 E4 F8 81 EC 8C 00 00 00 8B 45 0C 8B 40 04"
    )

    orig_speed = proc.read_bytes(addr_speed, 6)
    orig_move = proc.read_bytes(addr_move, 2)
    orig_state = proc.read_bytes(addr_state, 6)
    orig_aggro = proc.read_bytes(addr_aggro, 5)
    orig_atk = proc.read_bytes(addr_atk, 3)

    cave_speed = proc.alloc(0x1000)
    cave_state = proc.alloc(0x1000)
    state = ActiveCheatState(allocs=[cave_speed, cave_state])
    try:
        # 1. User's 0x007A6C3F patch: zero out movement/step value [esi+0x134]
        asm_speed = f"""
            mov dword ptr [esi+0x134], 0
            jmp 0x{addr_speed + 6:X}
        """
        proc.write_bytes(cave_speed, assemble_x86(asm_speed, cave_speed))

        asm_state = f"""
            mov eax, dword ptr [ebp+0x0C]
            cmp eax, 6
            je state_ok
            cmp eax, 0x0D
            je state_ok
            mov eax, 1
        state_ok:
            cmp eax, 0x0D
            jmp 0x{addr_state + 6:X}
        """
        proc.write_bytes(cave_state, assemble_x86(asm_state, cave_state))

        proc.write_bytes(addr_speed, make_jmp_patch(addr_speed, cave_speed, 6))
        state.patches.append((addr_speed, orig_speed))

        # 2. Skip writing new movement coordinates into CAnimal+0x11FC (jmp +0x1F -> 0x005E4364)
        proc.write_bytes(addr_move, b"\xEB\x1F")
        state.patches.append((addr_move, orig_move))

        # 3. Force AI state to 1 (Idle) unless Dead/Ragdoll (6) or 0x0D
        proc.write_bytes(addr_state, make_jmp_patch(addr_state, cave_state, 6))
        state.patches.append((addr_state, orig_state))

        # 4. Force inline aggro state assignment (mov eax, 0x0A -> mov eax, 1)
        proc.write_bytes(addr_aggro, b"\xB8\x01\x00\x00\x00")
        state.patches.append((addr_aggro, orig_aggro))

        # 5. Disable CAnimalAttackHandler::OnAttack (__stdcall 2 args -> ret 8)
        proc.write_bytes(addr_atk, b"\xC2\x08\x00")
        state.patches.append((addr_atk, orig_atk))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# Registry of all 11 cheats (grouped logically)
# ---------------------------------------------------------------------------
CHEATS: list[CheatSpec] = [
    # --- Charakter & Überleben ---
    CheatSpec(
        id="godmode",
        name="Unlimited Health",
        description="Hält die Spieler-HP permanent auf Maximum.",
        category="Charakter & Überleben",
        default_hotkey="Ctrl+F1",
        enable_fn=_enable_godmode,
    ),
    CheatSpec(
        id="stamina",
        name="Unlimited Stamina",
        description="Verhindert Ausdauerverlust beim Sprinten & Springen.",
        category="Charakter & Überleben",
        default_hotkey="Ctrl+F2",
        enable_fn=_enable_stamina,
    ),
    # --- Bewegung & Welt ---
    CheatSpec(
        id="speedhack",
        name="Speedhack v.3",
        description="Multipliziert die Bewegungsgeschwindigkeit des Spielers.",
        category="Bewegung & Welt",
        default_hotkey="Ctrl+F3",
        enable_fn=_enable_speedhack,
        live_params=[
            LiveParamSpec(
                key="speed_mult",
                label="Speed-Multiplikator",
                min_val=0.2,
                max_val=15.0,
                step=0.1,
                default_val=3.0,
                decimals=1,
                suffix="x",
            )
        ],
    ),
    CheatSpec(
        id="fly",
        name="Fly Skript",
        description="Freies Fliegen (WASD, Space/Ctrl, Shift = Boost).",
        category="Bewegung & Welt",
        default_hotkey="Ctrl+F4",
        enable_fn=_enable_fly,
        live_params=[
            LiveParamSpec(
                key="fly_speed",
                label="Fly-Geschwindigkeit",
                min_val=0.05,
                max_val=5.0,
                step=0.05,
                default_val=0.4,
                decimals=2,
            ),
            LiveParamSpec(
                key="fly_turbo",
                label="Shift-Boost",
                min_val=1.0,
                max_val=50.0,
                step=0.5,
                default_val=10.0,
                decimals=1,
                suffix="x",
            ),
        ],
    ),
    CheatSpec(
        id="max_slope",
        name="MaxSlope Deactivated",
        description="Ermöglicht das Besteigen beliebig steiler Hänge.",
        category="Bewegung & Welt",
        default_hotkey="Ctrl+F5",
        enable_fn=_enable_max_slope,
    ),
    # --- Waffen & Munition ---
    CheatSpec(
        id="no_reload",
        name="No Reload",
        description="Kein Munitionsverbrauch im Magazin (kein Nachladen).",
        category="Waffen & Munition",
        default_hotkey="Ctrl+F6",
        enable_fn=_enable_no_reload,
    ),
    CheatSpec(
        id="unlimited_ammo",
        name="Unlimited Ammo",
        description="Unbegrenzte Inventar-Munition & Verbrauchsgegenstände.",
        category="Waffen & Munition",
        default_hotkey="Ctrl+F7",
        enable_fn=_enable_unlimited_ammo,
    ),
    CheatSpec(
        id="no_recoil",
        name="No Recoil",
        description="Entfernt jeglichen Waffenrückstoß.",
        category="Waffen & Munition",
        default_hotkey="Ctrl+F8",
        enable_fn=_enable_no_recoil,
    ),
    CheatSpec(
        id="no_sway",
        name="No Sway",
        description="Entfernt das Schwanken beim Zielen.",
        category="Waffen & Munition",
        default_hotkey="Ctrl+F9",
        enable_fn=_enable_no_sway,
    ),
    # --- Kampf ---
    CheatSpec(
        id="one_hit_kill",
        name="One Hit Kill",
        description="Tötet Dinosaurier & Gegner mit einem Treffer.",
        category="Kampf",
        default_hotkey="Ctrl+F10",
        enable_fn=_enable_one_hit_kill,
    ),
    CheatSpec(
        id="freeze_dinos",
        name="Dinos einfrieren & Friedlich",
        description="Friert die Bewegung aller Dinos ein und verhindert Aggression & Angriffe.",
        category="Kampf",
        default_hotkey="-",
        enable_fn=_enable_freeze_dinos,
    ),
]
