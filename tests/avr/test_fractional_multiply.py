# OpenHardware — every operand pair of the three fractional multiplies.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""All 65,536 operand pairs of `fmul`, `fmuls` and `fmulsu`.

`test_datasheet_edges.py` holds the rows where the three differ. This one is
exhaustive because a compiler got the sign wrong for some operands and not for
others: which ones changed with MSVC's flags and version (OH-461).
"""

def signed(byte: int) -> int:
    return byte - 0x100 if byte & 0x80 else byte


def test_every_operand_pair_gives_the_manuals_product(cpu):
    for name, encoding, left_signed, right_signed in (
        ("fmul", 0x0308, False, False),
        ("fmuls", 0x0380, True, True),
        ("fmulsu", 0x0388, True, False),
    ):
        cpu.write_program(0, encoding | (23 - 16) << 4)
        wrong = []
        for left in range(256):
            cpu.set_reg(23, left)
            a = signed(left) if left_signed else left
            for right in range(256):
                cpu.set_reg(16, right)
                cpu.pc = 0
                cpu.step()
                b = signed(right) if right_signed else right
                if cpu.reg(1) << 8 | cpu.reg(0) != a * b * 2 & 0xFFFF:
                    wrong.append((hex(left), hex(right)))
        assert not wrong, f"{name}: {len(wrong)} wrong, first {wrong[:3]}"
