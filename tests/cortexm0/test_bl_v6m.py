# OpenHardware — Armv6-M's BL, and the BLX (immediate) beside it that
# Armv6-M does not have (OH-369).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# DDI0419 A5.3 sorts a 32-bit encoding by op2 = hw2[14:12]: 0x0 is the
# system group (MRS, MSR, DMB, DSB, ISB) and 1x1 is BL. Everything else is
# UNDEFINED, including 1x0, which Armv7-A and -R decode as BLX (immediate) --
# a branch into Arm state, which no M-profile core has. Until OH-369 the V6M
# core took any hw2 with [15:14] = 11 as BL, so 1x0 branched and wrote LR
# where it should have stopped.
#
# Both sides are checked exhaustively in hw2. The expected BL target is
# DDI0419 A6.7.13's pseudocode, written out below rather than taken from the
# core, so the two are independent.

import pytest

CODE = 0x20001000

#: Every hw1 Armv6-M decodes as the first half of BL or BLX: 11110 S imm10.
FIRSTS = range(0xF000, 0xF800)
#: op2 = 1x1, BL: 11 J1 1 J2 imm11.
BL_SECONDS = [*range(0xD000, 0xE000), *range(0xF000, 0x10000)]
#: op2 = 1x0, BLX (immediate) elsewhere and UNDEFINED here: 11 J1 0 J2 imm11.
BLX_SECONDS = [*range(0xC000, 0xD000), *range(0xE000, 0xF000)]


@pytest.fixture
def abi():
    return pytest.importorskip("core.cortexm0.abi")


@pytest.fixture
def v6m(cpu, abi):
    cpu.set_profile(abi.PROFILE_V6M)
    return cpu


def place(cpu, hw1: int, hw2: int) -> None:
    cpu.write_block(CODE, hw1.to_bytes(2, "little") + hw2.to_bytes(2, "little"))
    cpu.set_regs([0x11111111 * (r % 15 + 1) & 0xFFFFFFFF for r in range(15)] + [CODE],
                 apsr=0x60000000)


def snapshot(cpu) -> list[int]:
    return cpu.get_regs().as_list() + [cpu.get_regs().apsr]


def bl_target(address: int, hw1: int, hw2: int) -> int:
    """DDI0419 A6.7.13, encoding T1: I1 = NOT(J1 EOR S), I2 = NOT(J2 EOR S),
    imm32 = SignExtend(S:I1:I2:imm10:imm11:'0', 32), target = PC + imm32."""
    s = hw1 >> 10 & 1
    imm10 = hw1 & 0x3FF
    j1 = hw2 >> 13 & 1
    j2 = hw2 >> 11 & 1
    imm11 = hw2 & 0x7FF
    i1 = 1 - (j1 ^ s)
    i2 = 1 - (j2 ^ s)
    imm25 = s << 24 | i1 << 23 | i2 << 22 | imm10 << 12 | imm11 << 1
    imm32 = imm25 - (1 << 25) if s else imm25
    return (address + 4 + imm32) & 0xFFFFFFFF


def test_blx_immediate_is_refused_with_nothing_changed(v6m, abi):
    """Every op2 = 1x0 hw2, with every hw1 behind four of them: Unimplemented,
    which is this core's UNDEFINED, with r0-r15 and APSR as they were."""
    for index, hw2 in enumerate(BLX_SECONDS):
        hw1 = FIRSTS[index * 1031 % len(FIRSTS)]
        place(v6m, hw1, hw2)
        before = snapshot(v6m)
        with pytest.raises(abi.Unimplemented):
            v6m.step()
        assert snapshot(v6m) == before, f"{hw1:04x} {hw2:04x}"


def test_every_bl_still_branches_and_links(v6m):
    """Every op2 = 1x1 hw2 once, and every hw1 four times, paired so the sign,
    both J bits and both immediates all vary together."""
    seen = set()
    for index, hw2 in enumerate(BL_SECONDS):
        hw1 = FIRSTS[index * 1031 % len(FIRSTS)]
        seen.add(hw1)
        place(v6m, hw1, hw2)
        v6m.step()
        regs = v6m.get_regs()
        name = f"{hw1:04x} {hw2:04x}"
        assert regs.r[15] == bl_target(CODE, hw1, hw2), name
        assert regs.r[14] == (CODE + 4) | 1, name
        assert regs.apsr == 0x60000000, name
    assert seen == set(FIRSTS)
