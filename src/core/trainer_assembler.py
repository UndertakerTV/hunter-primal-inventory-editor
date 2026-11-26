"""32-bit x86 assembler helpers using Keystone Engine."""

from __future__ import annotations

import struct
from keystone import KS_ARCH_X86, KS_MODE_32, Ks, KsError

_KS = Ks(KS_ARCH_X86, KS_MODE_32)


def assemble_x86(code: str, base_addr: int = 0) -> bytes:
    """Assemble 32-bit x86 Intel-syntax assembly into machine code."""
    try:
        encoding, _ = _KS.asm(code, base_addr)
    except KsError as exc:
        raise RuntimeError(f"x86-Assembler-Fehler @ 0x{base_addr:08X}: {exc}\n{code}") from exc
    if encoding is None:
        return b""
    return bytes(encoding)


def make_jmp_patch(src_addr: int, dst_addr: int, total_len: int) -> bytes:
    """Create a 5-byte near JMP (E9 rel32) padded with NOPs (0x90) to total_len."""
    if total_len < 5:
        raise ValueError(f"JMP-Patch benötigt mindestens 5 Bytes, erhalten: {total_len}")
    rel32 = dst_addr - (src_addr + 5)
    return struct.pack("<Bi", 0xE9, rel32) + (b"\x90" * (total_len - 5))
