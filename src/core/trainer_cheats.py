"""All 10 cheat definitions, 32-bit x86 code-cave builders, and enable/disable lifecycle."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Callable, Optional

from .trainer_assembler import assemble_x86, make_jmp_patch
from .trainer_memory import MemoryError, ProcessHandle

TARGET_MODULE = "thehunterprimal.exe"

# Tracks active Fly Cheat code-cave address per process PID so teleports stay in sync with Fly
_ACTIVE_FLY_CAVE: dict[int, int] = {}


def sync_fly_position_if_active(proc: ProcessHandle, x: float, y: float, z: float) -> bool:
    """If Fly Cheat is active for this process, update its cached world position to (x, y, z)."""
    pid = getattr(proc, "pid", 0)
    cave = _ACTIVE_FLY_CAVE.get(pid)
    if not cave:
        return False
    try:
        # cave+0x00 = fly_init (1), cave+0x04..0x0C = (fly_pos_x, fly_pos_y, fly_pos_z)
        proc.write_bytes(cave, struct.pack("<Ifff", 1, float(x), float(y), float(z)))
        return True
    except MemoryError:
        return False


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
    sub_cheats: list["CheatSpec"] = field(default_factory=list)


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
        pid = getattr(proc, "pid", 0)
        if _ACTIVE_FLY_CAVE.get(pid) == alloc_addr:
            _ACTIVE_FLY_CAVE.pop(pid, None)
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
# 5. Speedhack (Glitch-Free Horizontal Velocity)
# ---------------------------------------------------------------------------
def _enable_speedhack(proc: ProcessHandle, params: dict[str, float]) -> ActiveCheatState:
    base = proc.aob_scan_module(
        TARGET_MODULE,
        "D9 47 08 88 44 24 50 D9 5C 24 68 88 8C 24 90 00 00 00",
    )
    patch_addr = base + 0x0B  # mov byte ptr [esp+0x90], cl (7 bytes)
    patch_len = 7
    orig = proc.read_bytes(patch_addr, patch_len)
    ret_addr = patch_addr + patch_len

    cave = proc.alloc(0x1000)
    speed_mult_addr = cave
    code_addr = cave + 0x10
    speed_val = float(params.get("speed_mult", 3.0))

    state = ActiveCheatState(allocs=[cave], param_addrs={"speed_mult": speed_mult_addr})
    try:
        proc.write_float(speed_mult_addr, speed_val)
        asm = f"""
            mov byte ptr [esp+0x90], cl
            push eax
            mov eax, dword ptr [ebx+0x0C]
            test eax, eax
            je done_speed
            cmp dword ptr [eax], 0x00CFD20C
            jne done_speed
            fld dword ptr [esp+0x64]
            fmul dword ptr [0x{speed_mult_addr:X}]
            fstp dword ptr [esp+0x64]
            fld dword ptr [esp+0x6C]
            fmul dword ptr [0x{speed_mult_addr:X}]
            fstp dword ptr [esp+0x6C]
        done_speed:
            pop eax
            jmp 0x{ret_addr:X}
        """
        proc.write_bytes(code_addr, assemble_x86(asm, code_addr))
        proc.write_bytes(patch_addr, make_jmp_patch(patch_addr, code_addr, patch_len))
        state.patches.append((patch_addr, orig))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# 6. MaxSlope Deactivated + 90-Degree Wall Climb
# ---------------------------------------------------------------------------
def _enable_max_slope(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    slope_base = proc.aob_scan_module(
        TARGET_MODULE,
        "8B 45 08 D9 44 24 04 8B 88 84 00 00 00 D9 99 A4 00 00 00 8B E5 5D C2 08 00",
    )
    vel_base = proc.aob_scan_module(
        TARGET_MODULE,
        "8D 4C 24 30 51 8B 8B 84 00 00 00 E8 40 56 30 00",
    )

    slope_patch = slope_base + 0x0D  # fstp dword ptr [ecx+0xA4] (6 bytes)
    slope_len = 6
    orig_slope = proc.read_bytes(slope_patch, slope_len)
    ret_slope = slope_patch + slope_len

    vel_patch = vel_base + 0x05  # mov ecx, dword ptr [ebx+0x84] (6 bytes)
    vel_len = 6
    orig_vel = proc.read_bytes(vel_patch, vel_len)
    ret_vel = vel_patch + vel_len

    cave = proc.alloc(0x1000)
    # Float constants stored at cave + 0x00..0x1F
    c_min_speed_sq = cave + 0x00   # 0.25f
    c_max_wall_ny = cave + 0x04    # 0.65f  (slopes > ~49 deg up to 90 deg walls)
    c_min_wall_ny = cave + 0x08    # -0.35f (ignore ceilings)
    c_push_dot = cave + 0x0C       # -0.15f (must be moving into the wall)
    c_climb_scale = cave + 0x10    # 1.15f
    c_climb_min = cave + 0x14      # 6.0f
    c_climb_max = cave + 0x18      # 40.0f

    slope_code = cave + 0x30
    climb_code = cave + 0x80

    state = ActiveCheatState(allocs=[cave])
    try:
        consts = struct.pack(
            "<fffffff", 0.25, 0.65, -0.35, -0.15, 1.15, 6.0, 40.0
        )
        proc.write_bytes(cave, consts)

        asm_slope = f"""
            push edx
            mov edx, dword ptr [eax+0x0C]
            test edx, edx
            je not_player_slope
            cmp dword ptr [edx], 0x00CFD20C
            jne not_player_slope
            pop edx
            fstp st(0)
            mov dword ptr [ecx+0xA4], 0xBF800000
            jmp 0x{ret_slope:X}
        not_player_slope:
            pop edx
            fstp dword ptr [ecx+0xA4]
            jmp 0x{ret_slope:X}
        """

        asm_climb = f"""
            mov ecx, dword ptr [ebx+0x84]
            push eax
            push edx
            push esi
            push edi

            mov eax, dword ptr [ebx+0x0C]
            test eax, eax
            je done_climb
            cmp dword ptr [eax], 0x00CFD20C
            jne done_climb

            mov edx, dword ptr [esp+0x10]
            movss xmm0, dword ptr [edx]
            movss xmm1, dword ptr [edx+0x08]
            movss xmm2, xmm0
            mulss xmm2, xmm2
            movss xmm3, xmm1
            mulss xmm3, xmm3
            addss xmm2, xmm3
            comiss xmm2, dword ptr [0x{c_min_speed_sq:X}]
            jbe done_climb

            mov esi, dword ptr [ecx+0x74]
            test esi, esi
            je done_climb
            mov edi, dword ptr [ecx+0x78]
            test edi, edi
            jle done_climb
            cmp edi, 64
            jle loop_contacts
            mov edi, 64

        loop_contacts:
            movss xmm3, dword ptr [esi+0x14]
            comiss xmm3, dword ptr [0x{c_max_wall_ny:X}]
            jae next_contact
            comiss xmm3, dword ptr [0x{c_min_wall_ny:X}]
            jbe next_contact

            movss xmm3, dword ptr [esi+0x10]
            mulss xmm3, xmm0
            movss xmm4, dword ptr [esi+0x18]
            mulss xmm4, xmm1
            addss xmm3, xmm4
            comiss xmm3, dword ptr [0x{c_push_dot:X}]
            jp next_contact
            jae next_contact

            sqrtss xmm2, xmm2
            mulss xmm2, dword ptr [0x{c_climb_scale:X}]
            maxss xmm2, dword ptr [0x{c_climb_min:X}]
            minss xmm2, dword ptr [0x{c_climb_max:X}]
            movss xmm3, dword ptr [edx+0x04]
            comiss xmm2, xmm3
            jbe done_climb
            movss dword ptr [edx+0x04], xmm2
            jmp done_climb

        next_contact:
            add esi, 0x50
            dec edi
            jne loop_contacts

        done_climb:
            pop edi
            pop esi
            pop edx
            pop eax
            jmp 0x{ret_vel:X}
        """

        proc.write_bytes(slope_code, assemble_x86(asm_slope, slope_code))
        proc.write_bytes(climb_code, assemble_x86(asm_climb, climb_code))

        proc.write_bytes(slope_patch, make_jmp_patch(slope_patch, slope_code, slope_len))
        state.patches.append((slope_patch, orig_slope))

        proc.write_bytes(vel_patch, make_jmp_patch(vel_patch, climb_code, vel_len))
        state.patches.append((vel_patch, orig_vel))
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
        _ACTIVE_FLY_CAVE[getattr(proc, "pid", 0)] = cave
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
# 10. One Hit Kill (100% Damage Share -> volles Geld & volle XP)
# ---------------------------------------------------------------------------
def _enable_one_hit_kill(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    instant_base = proc.aob_scan_module(
        TARGET_MODULE,
        "8B 97 04 14 00 00 D9 44 2A 14 8B C2 85 C0 D8 44 24 0C",
    )
    bleed_base = proc.aob_scan_module(
        TARGET_MODULE,
        "8B 73 04 D9 44 37 04 D8 4C 24 20 D9 5C 24 14 D9 43 10",
    )

    instant_addr = instant_base + 0x06  # fld [edx+ebp+0x14]; mov eax, edx (6 bytes)
    bleed_addr = bleed_base + 0x03      # fld [edi+esi+0x04]; fmul [esp+0x20] (8 bytes)

    orig_instant = proc.read_bytes(instant_addr, 6)
    orig_bleed = proc.read_bytes(bleed_addr, 8)

    ret_instant = instant_addr + 6
    ret_bleed = bleed_addr + 8

    cave = proc.alloc(0x1000)
    ohk_dmg_addr = cave
    code_instant = cave + 0x10
    code_bleed = cave + 0x40
    state = ActiveCheatState(allocs=[cave])
    try:
        proc.write_float(ohk_dmg_addr, 999999.0)

        # 1) Instant-damage path in CAnimal::ProcessWounds:
        #    Boost wound.damage ([edx+ebp+0x14]) before AddPlayerDamage & InflictDamage.
        asm_instant = f"""
            mov dword ptr [edx+ebp+0x14], 0x497423F0
            fld dword ptr [edx+ebp+0x14]
            mov eax, edx
            jmp 0x{ret_instant:X}
        """
        # 2) Bleed-damage path in WoundBleed (used by guns/bows on dinos):
        #    [esp+0x24] is CAnimal* (NULL for player) -> boost to 999999.0f only for dinos!
        asm_bleed = f"""
            cmp dword ptr [esp+0x24], 0
            je normal_bleed
            fld dword ptr [0x{ohk_dmg_addr:X}]
            jmp 0x{ret_bleed:X}
        normal_bleed:
            fld dword ptr [edi+esi+0x04]
            fmul dword ptr [esp+0x20]
            jmp 0x{ret_bleed:X}
        """

        proc.write_bytes(code_instant, assemble_x86(asm_instant, code_instant))
        proc.write_bytes(code_bleed, assemble_x86(asm_bleed, code_bleed))

        proc.write_bytes(instant_addr, make_jmp_patch(instant_addr, code_instant, 6))
        state.patches.append((instant_addr, orig_instant))

        proc.write_bytes(bleed_addr, make_jmp_patch(bleed_addr, code_bleed, 8))
        state.patches.append((bleed_addr, orig_bleed))
        return state
    except Exception:
        _rollback(proc, state)
        raise


def _enable_freeze_dinos(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    """Freeze dinosaur movement on all 3 axes (ground dinos + flying Quetzalcoatlus) without blocking spawns."""
    addr_speed = proc.aob_scan_module(
        TARGET_MODULE, "89 96 34 01 00 00 74 58 D9 86 38 01 00 00 8B 44 24 1C"
    )
    # 1) Zero flight-spline advance speed (fld dword ptr [ebx+0x158] -> fldz; nop x4)
    flt_speed_addr = proc.aob_scan_module(
        TARGET_MODULE, "D9 83 58 01 00 00 50 D8 4D 0C 8B C7"
    )
    # 2) Zero flight-position lerp delta time (fld dword ptr [ebp+0x0C] -> fldz; nop)
    #    so new_pos = target * 0 + old_pos * 1 = old_pos while init & 3D spawning still run!
    flt_lerp_addr = proc.aob_scan_module(
        TARGET_MODULE, "D9 45 0C DD 05 48 77 D2 00 8D 70 18"
    )
    patch_len = 6
    orig_speed = proc.read_bytes(addr_speed, patch_len)
    ret_addr = addr_speed + patch_len

    orig_flt_speed = proc.read_bytes(flt_speed_addr, 6)
    orig_flt_lerp = proc.read_bytes(flt_lerp_addr, 3)

    cave_speed = proc.alloc(0x1000)
    state = ActiveCheatState(allocs=[cave_speed])
    try:
        asm_speed = f"""
            mov dword ptr [esi+0x12C], 0
            mov dword ptr [esi+0x130], 0
            mov dword ptr [esi+0x134], 0
            jmp 0x{ret_addr:X}
        """
        proc.write_bytes(cave_speed, assemble_x86(asm_speed, cave_speed))
        proc.write_bytes(addr_speed, make_jmp_patch(addr_speed, cave_speed, patch_len))
        state.patches.append((addr_speed, orig_speed))

        proc.write_bytes(flt_speed_addr, b"\xD9\xEE\x90\x90\x90\x90")
        state.patches.append((flt_speed_addr, orig_flt_speed))

        proc.write_bytes(flt_lerp_addr, b"\xD9\xEE\x90")
        state.patches.append((flt_lerp_addr, orig_flt_lerp))
        return state
    except Exception:
        _rollback(proc, state)
        raise


def _enable_passive_dinos(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    """Disable dinosaur aggression (Angry, FindTargetPlayer, and EatPlayer)."""
    angry_base = proc.aob_scan_module(
        TARGET_MODULE, "83 FD 02 0F 94 C2 52 E8 E6 1A 00 00"
    )
    find_base = proc.aob_scan_module(
        TARGET_MODULE,
        "83 7C 24 0C 02 8B 4F 04 8D 04 9B 8A 5C 81 08 75 41",
    )
    eat_base = proc.aob_scan_module(
        TARGET_MODULE,
        "C7 40 08 00 00 00 00 BE 01 00 00 00 89 70 0C C6 40 08 01",
    )

    angry_addr = angry_base + 0x03  # sete dl (0F 94 C2) -> xor dl, dl; nop (30 D2 90)
    find_addr = find_base + 0x0F    # jne +0x41 (75 41)  -> jmp +0x41 (EB 41)
    eat_addr = eat_base + 0x0F      # mov byte ptr [eax+08], 01 -> 00

    orig_angry = proc.read_bytes(angry_addr, 3)
    orig_find = proc.read_bytes(find_addr, 2)
    orig_eat = proc.read_bytes(eat_addr, 4)

    state = ActiveCheatState()
    try:
        proc.write_bytes(angry_addr, b"\x30\xD2\x90")
        state.patches.append((angry_addr, orig_angry))

        proc.write_bytes(find_addr, b"\xEB\x41")
        state.patches.append((find_addr, orig_find))

        proc.write_bytes(eat_addr, b"\xC6\x40\x08\x00")
        state.patches.append((eat_addr, orig_eat))
        return state
    except Exception:
        _rollback(proc, state)
        raise


def _enable_stealth_smell(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    """Disable dinosaur scent detection (Geruchlos) in CThreatenedSense."""
    base = proc.aob_scan_module(
        TARGET_MODULE, "D8 5C 24 4C DF E0 F6 C4 05 0F 8A 75 01 00 00"
    )
    patch_addr = base + 0x09  # jp +0x175 -> jmp +0x176; nop
    orig = proc.read_bytes(patch_addr, 6)
    proc.write_bytes(patch_addr, b"\xE9\x76\x01\x00\x00\x90")
    return ActiveCheatState(patches=[(patch_addr, orig)])


def _enable_stealth_hearing(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    """Disable dinosaur hearing detection (Lautlos) in CThreatenedSense."""
    base = proc.aob_scan_module(
        TARGET_MODULE, "D8 5C 24 58 DF E0 F6 C4 05 0F 8A D0 01 00 00"
    )
    patch_addr = base + 0x09  # jp +0x1D0 -> jmp +0x1D1; nop
    orig = proc.read_bytes(patch_addr, 6)
    proc.write_bytes(patch_addr, b"\xE9\xD1\x01\x00\x00\x90")
    return ActiveCheatState(patches=[(patch_addr, orig)])


def _enable_stealth_vision(proc: ProcessHandle, _params: dict[str, float]) -> ActiveCheatState:
    """Disable dinosaur visual detection (Unsichtbar) in CThreatenedSense."""
    base = proc.aob_scan_module(
        TARGET_MODULE, "D8 5C 24 50 DF E0 F6 C4 05 0F 8A 44 02 00 00"
    )
    patch_addr = base + 0x09  # jp +0x244 -> jmp +0x245; nop
    orig = proc.read_bytes(patch_addr, 6)
    proc.write_bytes(patch_addr, b"\xE9\x45\x02\x00\x00\x90")
    return ActiveCheatState(patches=[(patch_addr, orig)])


def _enable_max_score(proc: ProcessHandle, params: dict[str, float]) -> ActiveCheatState:
    """Force max dinosaur weight & 100% trophy integrity and apply optional score multiplier."""
    weight_base = proc.aob_scan_module(
        TARGET_MODULE,
        "D9 5C 24 04 D9 44 24 0C D9 04 24 D9 C0 DE EA D8",
    )
    end_base = proc.aob_scan_module(
        TARGET_MODULE,
        "DE C1 D9 5C 24 0C D9 44 24 0C 83 C4 10 C3",
    )

    weight_addr = weight_base + 0x04  # fld [esp+0x0C]; fld [esp] (7 bytes)
    end_addr = end_base + 0x02        # fstp [esp+0x0C]; fld [esp+0x0C] (8 bytes)

    orig_weight = proc.read_bytes(weight_addr, 7)
    orig_end = proc.read_bytes(end_addr, 8)

    ret_weight = weight_addr + 7
    ret_end = end_addr + 8

    cave = proc.alloc(0x1000)
    score_mult_addr = cave
    code_weight = cave + 0x10
    code_end = cave + 0x60
    mult_val = float(params.get("score_mult", 1.0))

    state = ActiveCheatState(allocs=[cave], param_addrs={"score_mult": score_mult_addr})
    try:
        proc.write_float(score_mult_addr, mult_val)

        # In CAnimal::CalculateScore (edx = CAnimal*):
        # [esp+0x04] = max_w, [esp+0x0C] = weight, [edx+0x1354] = m_weight, [edx+0x1374] = m_trophyIntegrity
        asm_weight = f"""
            push eax
            mov eax, dword ptr [esp+0x08]
            mov dword ptr [edx+0x1354], eax
            mov dword ptr [esp+0x10], eax
            mov dword ptr [edx+0x1374], 0x3F800000
            pop eax
            fld dword ptr [esp+0x0C]
            fld dword ptr [esp]
            jmp 0x{ret_weight:X}
        """
        asm_end = f"""
            fmul dword ptr [0x{score_mult_addr:X}]
            fstp dword ptr [esp+0x0C]
            fld dword ptr [esp+0x0C]
            jmp 0x{ret_end:X}
        """

        proc.write_bytes(code_weight, assemble_x86(asm_weight, code_weight))
        proc.write_bytes(code_end, assemble_x86(asm_end, code_end))

        proc.write_bytes(weight_addr, make_jmp_patch(weight_addr, code_weight, 7))
        state.patches.append((weight_addr, orig_weight))

        proc.write_bytes(end_addr, make_jmp_patch(end_addr, code_end, 8))
        state.patches.append((end_addr, orig_end))
        return state
    except Exception:
        _rollback(proc, state)
        raise


# ---------------------------------------------------------------------------
# Registry of all 13 cheats (grouped logically)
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
        name="MaxSlope & Wandklettern",
        description="Ermöglicht das Hochlaufen beliebiger Steigungen und 90°-Wände.",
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
        description="Tötet Dinosaurier mit einem Treffer bei 100 % Schadensanteil (volles Geld & XP).",
        category="Kampf",
        default_hotkey="Ctrl+F10",
        enable_fn=_enable_one_hit_kill,
    ),
    CheatSpec(
        id="max_score",
        name="Max Trophy Score",
        description="Setzt Dino-Gewicht auf Maximum, Trophy Integrity auf 100 % und multipliziert den Score.",
        category="Kampf",
        default_hotkey="-",
        enable_fn=_enable_max_score,
        live_params=[
            LiveParamSpec(
                key="score_mult",
                label="Score-Multiplikator",
                min_val=1.0,
                max_val=10.0,
                step=0.5,
                default_val=1.0,
                decimals=1,
                suffix="x",
            )
        ],
    ),
    CheatSpec(
        id="freeze_dinos",
        name="Dinos einfrieren",
        description="Friert die Bewegung aller Dinosaurier an Ort und Stelle ein.",
        category="Kampf",
        default_hotkey="-",
        enable_fn=_enable_freeze_dinos,
    ),
    CheatSpec(
        id="passive_dinos",
        name="Friedliche Dinos & Stealth",
        description="Aktiviert kompletten Ghost-Modus (keine Aggression, lautlos, geruchlos & unsichtbar) – aufklappbar für Einzeloptionen.",
        category="Kampf",
        default_hotkey="-",
        enable_fn=_enable_passive_dinos,
        sub_cheats=[
            CheatSpec(
                id="passive_aggression",
                name="Keine Aggression / Angriffe",
                description="Deaktiviert Dino-Aggression, Verfolgen und Fressen.",
                category="Kampf",
                default_hotkey="-",
                enable_fn=_enable_passive_dinos,
            ),
            CheatSpec(
                id="stealth_hearing",
                name="Lautlos (Kein Geräusch)",
                description="Dinos können deine Schritte, Bewegungen und Schüsse nicht mehr hören.",
                category="Kampf",
                default_hotkey="-",
                enable_fn=_enable_stealth_hearing,
            ),
            CheatSpec(
                id="stealth_smell",
                name="Geruchlos (Kein Geruch)",
                description="Dinos können deinen Geruch auch bei ungünstigem Wind nicht mehr wahrnehmen.",
                category="Kampf",
                default_hotkey="-",
                enable_fn=_enable_stealth_smell,
            ),
            CheatSpec(
                id="stealth_vision",
                name="Unsichtbar (Keine Sicht)",
                description="Dinos können dich visuell nicht mehr erkennen (Stealth / Ghost-Modus).",
                category="Kampf",
                default_hotkey="-",
                enable_fn=_enable_stealth_vision,
            ),
        ],
    ),
]
