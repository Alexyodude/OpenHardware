# OpenHardware — a mapped word that keeps only its field, from a reset value.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this is for (OH-316)
#
# The nRF52840's TEMP coefficients keep only their field -- A0-A5 12 bits,
# B0-B5 14, T0-T4 8 -- read zeros above it, and each resets to the value
# its table prints. Errata 66's workaround in `SystemInit` writes each from
# its FICR TEMP word, whose upper bits are all ones, so on the part A0 reads
# 0x320 after it. `map_register` stores the whole word, and `map_mirror` of
# an address over itself masks the read but starts at zero, losing the
# reset value. `map_masked` holds both.
#
# ## Where the expectations come from
#
# The nRF52840 Product Specification v1.7, the TEMP register table: A0 at
# 0x4000C520 resets to 0x326 and is 12 bits wide. 0xFFFFF320 is the FICR
# word the workaround copies, as `webui/boards/nrf52840.py`'s `install_temp`
# docstring quotes it. Which address, which reset and which field are the
# board's facts; these tests hold the mechanism.
#
# No `@pytest.mark.parametrize`: `tools/inventory.py` counts tests with `ast`.

import pytest

from core.cortexm0.abi import AbiError

TEMP = 0x4000C000
A0 = TEMP + 0x520
#: A0's field: twelve bits.
A_FIELD = 0xFFF
A0_RESET = 0x326

PROGRAM = 0x20001000
STACK_TOP = 0x2000C000


def test_the_word_reads_its_reset_value_until_written(cpu):
    cpu.map_masked(A0, A0_RESET, A_FIELD)
    assert cpu.read_word(A0) == A0_RESET


def test_a_write_keeps_only_the_field(cpu):
    """Errata 66's write of the FICR word: on the part A0 then reads the
    field alone, where `map_register` would read 0xFFFFF320."""
    cpu.map_masked(A0, A0_RESET, A_FIELD)
    cpu.write_word(A0, 0xFFFFF320)
    assert cpu.read_word(A0) == 0x320


def test_a_byte_store_keeps_the_rest_of_the_field(cpu):
    """A `STRB` to byte 1 replaces bits 8-15 and keeps bits 0-7, and of
    those bits only the field's 8-11 read back."""
    cpu.map_masked(A0, A0_RESET, A_FIELD)
    cpu.write_halfword(PROGRAM, 0x7001)  # strb r1, [r0]
    regs = [0] * 16
    regs[0] = A0 + 1
    regs[1] = 0xAB
    regs[13] = STACK_TOP
    regs[15] = PROGRAM
    cpu.set_regs(regs, apsr=0)
    cpu.step()
    assert cpu.read_word(A0) == 0xB26


def test_a_reset_value_outside_the_field_is_refused_and_maps_nothing(cpu):
    """A reset the field cannot hold is a board's typo: the part would never
    read it, so it is refused rather than masked into something else."""
    with pytest.raises(AbiError):
        cpu.map_masked(A0, 0x1326, A_FIELD)
    assert not cpu.is_mapped(A0)


def test_a_compare_refuses_a_masked_word(cpu):
    """A masked word is not a plain one: its read is not the word a write
    stored, so `map_compare` would match against bits a read never shows."""
    counter = TEMP + 0x800
    cpu.map_counter(counter, 1)
    cpu.map_masked(A0, A0_RESET, A_FIELD)
    cpu.map_register(TEMP + 0x804)
    with pytest.raises(AbiError):
        cpu.map_compare(counter, compare=A0, event=TEMP + 0x804, irq=0,
                        enable=TEMP + 0x804, enable_mask=1)
