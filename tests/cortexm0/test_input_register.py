# OpenHardware — an input register whose read answers the level on each pin.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this is for (OH-274)
#
# The nRF52840's GPIO `IN` (0x510) reads each pin's input buffer. A sketch
# reading a button, or its own output back, reads whatever `IN` answers, and
# before this the core had nothing to answer with: riscv32's `map_input`
# had no Cortex-M counterpart.
#
# ## Where the expectations come from
#
# The nRF52840 Product Specification v1.7, §6.9.2: `PIN_CNF[n]` bit 1 is
# INPUT, 0 connecting the input buffer and 1 disconnecting it; bits 2-3 are
# PULL, 0 none, 1 pull-down and 3 pull-up; `IN` reads 0 for a pin whose
# buffer is disconnected (Figure 66, the buffer gated by INPUT). DIR and OUT
# are §6.9.2's registers at 0x514 and 0x504. What the board's tests hold is
# the board; what these hold is the mechanism, so the pad tests are given
# as the (mask, value) pairs nRF needs, and a pull-down reads as a floating
# pin does, by the decision OH-161's step-3 note records.
#
# No `@pytest.mark.parametrize`: `tools/inventory.py` counts tests with `ast`.

import pytest

from core.cortexm0.abi import AbiError, MemoryFault

P0 = 0x50000000
GPIO_OUT = P0 + 0x504
GPIO_IN = P0 + 0x510
GPIO_DIR = P0 + 0x514
PIN_CNF = P0 + 0x700
PAD_STRIDE = 4

#: PIN_CNF.INPUT: set disconnects the input buffer.
INPUT_DISCONNECT = 1 << 1
#: PIN_CNF.PULL, two bits: 1 pull-down, 3 pull-up.
PULL = 0b11 << 2
PULL_DOWN = 0b01 << 2
PULL_UP = 0b11 << 2

#: The pins with a pad in these tests, 0 to 3. Pin 4 has none, and nothing
#: maps its PIN_CNF, so asking it would fault.
PADS = 0b1111

PROGRAM = 0x20001000
#: `ldr r0, [r1]` and `ldrb r2, [r1]` (Thumb T1 encodings).
LDR_R0_R1 = 0x6808
LDRB_R2_R1 = 0x780A


def pad(n: int) -> int:
    return PIN_CNF + n * PAD_STRIDE


def map_pins(cpu, pads: int = PADS) -> None:
    """`map_input` over OUT and DIR, reading each pad's PIN_CNF as nRF's."""
    cpu.map_input(GPIO_IN, out=GPIO_OUT, enable=GPIO_DIR, pad_base=PIN_CNF,
                  pad_stride=PAD_STRIDE, pads=pads,
                  connect_mask=INPUT_DISCONNECT, connect_value=0,
                  pull_mask=PULL, pull_up_value=PULL_UP)


@pytest.fixture
def pins(cpu):
    """OUT and DIR, four PIN_CNF words with the buffer connected and no
    pull, and the input register reading them."""
    cpu.map_register(GPIO_OUT, 0)
    cpu.map_register(GPIO_DIR, 0)
    for n in range(4):
        cpu.map_register(pad(n), 0)
    map_pins(cpu)
    return cpu


def run(cpu, *halfwords: int, r1: int = GPIO_IN) -> None:
    for i, h in enumerate(halfwords):
        cpu.write_halfword(PROGRAM + 2 * i, h)
    regs = [0] * 16
    regs[1] = r1
    regs[13] = 0x20010000
    regs[15] = PROGRAM
    cpu.set_regs(regs, apsr=0)
    for _ in halfwords:
        cpu.step()


def test_an_input_reads_what_the_outside_drives_it_to(pins):
    pins.drive_input(GPIO_IN, driven=0b0011, levels=0b0001)
    assert pins.read_word(GPIO_IN) == 0b0001
    pins.drive_input(GPIO_IN, driven=0b0011, levels=0b0010)
    assert pins.read_word(GPIO_IN) == 0b0010


def test_a_connected_output_reads_back_its_own_level_whatever_the_outside_says(pins):
    pins.write_word(GPIO_DIR, 0b0001)
    pins.write_word(GPIO_OUT, 0b0001)
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0000)
    assert pins.read_word(GPIO_IN) == 0b0001
    pins.write_word(GPIO_OUT, 0b0000)
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    assert pins.read_word(GPIO_IN) == 0b0000


def test_an_undriven_input_reads_its_pull_up_and_a_pull_down_or_none_reads_zero(pins):
    """Pin 0 pulled up, 1 pulled down, 2 PULL = 2 (reserved), 3 none. Only
    PULL = 3 reads high: the test is the whole field against the pull-up
    value, so a bit of it is not a pull-up."""
    pins.write_word(pad(0), PULL_UP)
    pins.write_word(pad(1), PULL_DOWN)
    pins.write_word(pad(2), 0b10 << 2)
    pins.write_word(pad(3), 0)
    assert pins.read_word(GPIO_IN) == 0b0001


def test_the_outside_beats_the_pull(pins):
    pins.write_word(pad(0), PULL_UP)
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0000)
    assert pins.read_word(GPIO_IN) == 0


def test_a_disconnected_buffer_reads_zero_whatever_drives_the_pin(pins):
    """INPUT = 1, the nRF reset value: pulled up, an output driven high and
    driven high from outside, all at once, and the bit reads 0."""
    pins.write_word(pad(0), INPUT_DISCONNECT | PULL_UP)
    pins.write_word(GPIO_DIR, 0b0001)
    pins.write_word(GPIO_OUT, 0b0001)
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    assert pins.read_word(GPIO_IN) == 0


def test_the_connect_test_is_a_value_and_not_a_set_bit(cpu):
    """A board whose buffer connects with its bit SET -- the ESP32's FUN_IE
    -- gives connect_value equal to the mask, and a clear bit reads 0."""
    cpu.map_register(GPIO_OUT, 0)
    cpu.map_register(GPIO_DIR, 0)
    cpu.map_register(pad(0), 0)
    cpu.map_input(GPIO_IN, out=GPIO_OUT, enable=GPIO_DIR, pad_base=PIN_CNF,
                  pad_stride=PAD_STRIDE, pads=0b1, connect_mask=1 << 9,
                  connect_value=1 << 9, pull_mask=1 << 8, pull_up_value=1 << 8)
    cpu.drive_input(GPIO_IN, driven=0b1, levels=0b1)
    assert cpu.read_word(GPIO_IN) == 0
    cpu.write_word(pad(0), 1 << 9)
    assert cpu.read_word(GPIO_IN) == 1


def test_a_pin_with_no_pad_reads_zero_and_its_register_is_never_asked(pins):
    """Pin 4 is driven high, and nothing maps its PIN_CNF: the read answers
    rather than faulting, and pin 4's bit is 0."""
    pins.drive_input(GPIO_IN, driven=0b10001, levels=0b10001)
    assert pins.read_word(GPIO_IN) == 0b00001


def test_a_pad_register_that_cannot_be_read_faults_naming_the_input_register(cpu):
    """A board that named the wrong pad block has described pins that never
    read their own INPUT field. Pin 3's PIN_CNF is not mapped, and an
    executed load faults at IN, the address the instruction used."""
    cpu.map_register(GPIO_OUT, 0)
    cpu.map_register(GPIO_DIR, 0)
    for n in range(3):
        cpu.map_register(pad(n), 0)
    map_pins(cpu)
    with pytest.raises(MemoryFault) as caught:
        run(cpu, LDR_R0_R1)
    assert f"0x{GPIO_IN:08x}" in str(caught.value), str(caught.value)


def test_an_unreadable_out_or_dir_faults_naming_the_input_register(cpu):
    for n in range(4):
        cpu.map_register(pad(n), 0)
    cpu.map_register(GPIO_OUT, 0)
    map_pins(cpu)
    with pytest.raises(MemoryFault) as caught:
        run(cpu, LDR_R0_R1)
    assert f"0x{GPIO_IN:08x}" in str(caught.value), str(caught.value)


def test_a_program_reads_the_pins_with_a_word_and_with_a_byte(pins):
    pins.drive_input(GPIO_IN, driven=0b0110, levels=0b0110)
    run(pins, LDR_R0_R1, LDRB_R2_R1)
    regs = pins.get_regs().r
    assert (regs[0], regs[2]) == (0b0110, 0b0110)


def test_a_write_to_the_input_register_changes_nothing(pins):
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    pins.write_word(GPIO_IN, 0xFFFFFFFF)
    assert pins.read_word(GPIO_IN) == 0b0001


def test_the_input_register_is_mapped(pins):
    assert pins.is_mapped(GPIO_IN)


def test_a_drive_replaces_the_one_before_it(pins):
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    pins.drive_input(GPIO_IN, driven=0b0010, levels=0b0010)
    assert pins.read_word(GPIO_IN) == 0b0010


def test_driving_an_address_that_is_no_input_register_is_refused_by_address(pins):
    with pytest.raises(AbiError) as caught:
        pins.drive_input(GPIO_OUT, driven=0b0001, levels=0b0001)
    assert f"0x{GPIO_OUT:08x}" in str(caught.value), str(caught.value)


def test_a_level_for_a_pin_nothing_drives_is_refused_with_both_masks(pins):
    with pytest.raises(AbiError) as caught:
        pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0010)
    assert "0x00000001" in str(caught.value) and "0x00000002" in str(caught.value), (
        str(caught.value))


def test_a_mask_past_32_bits_is_refused_with_the_value(pins):
    """ctypes would pass `1 << 32` as 0: a drive of nothing, said nowhere."""
    with pytest.raises(AbiError) as caught:
        pins.drive_input(GPIO_IN, driven=1 << 32, levels=0)
    assert f"{1 << 32}" in str(caught.value), str(caught.value)


def test_mapping_the_input_again_replaces_it_and_forgets_its_drive(pins):
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    map_pins(pins)
    assert pins.read_word(GPIO_IN) == 0


def test_anything_mapped_over_an_input_replaces_it(pins):
    """A register, alias or constant mapped over a live input must replace
    it, as `map_input` over an input does: the input would otherwise go on
    answering from a table the new mapping knows nothing about."""
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    pins.map_register(GPIO_IN, 0x1234)
    assert pins.read_word(GPIO_IN) == 0x1234
    with pytest.raises(AbiError):
        pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)

    map_pins(pins)
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    pins.map_constant(GPIO_IN, 0x5678)
    assert pins.read_word(GPIO_IN) == 0x5678
    with pytest.raises(AbiError):
        pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)

    map_pins(pins)
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    pins.map_stream(GPIO_IN, enable=GPIO_OUT, enable_mask=1)
    assert pins.read_word(GPIO_IN) == 0
    with pytest.raises(AbiError):
        pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)

    map_pins(pins)
    pins.map_counter(GPIO_IN, 1)
    with pytest.raises(AbiError):
        pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)


def test_a_machine_with_no_board_keeps_no_input_behind(pins):
    """A drive is state, so one left behind would answer for the next
    board's register at the same address."""
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    pins.clear_registers()
    pins.map_register(GPIO_IN, 0x1234)
    assert pins.read_word(GPIO_IN) == 0x1234
    with pytest.raises(AbiError):
        pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)


def test_an_alias_a_mirror_or_a_field_mapped_over_an_input_replaces_it(pins):
    for remap in (lambda: pins.map_alias(GPIO_IN, GPIO_OUT, "set"),
                  lambda: pins.map_mirror(GPIO_IN, GPIO_OUT),
                  lambda: pins.map_field(GPIO_IN, GPIO_DIR, 5)):
        map_pins(pins)
        pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
        remap()
        with pytest.raises(AbiError):
            pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)


def test_an_input_mapped_over_a_counter_or_a_stream_replaces_it(pins):
    """Otherwise the counter's read, or the stream's write, would win: both
    are asked before the stored word."""
    pins.map_counter(GPIO_IN, 1)
    map_pins(pins)
    pins.drive_input(GPIO_IN, driven=0b0001, levels=0b0001)
    assert pins.read_word(GPIO_IN) == 0b0001

    pins.write_word(GPIO_OUT, 1)
    pins.map_stream(GPIO_IN, enable=GPIO_OUT, enable_mask=1)
    map_pins(pins)
    pins.write_word(GPIO_IN, 0x41)
    assert pins.stream(GPIO_IN) == b""


def test_a_compare_cannot_take_an_input_for_a_plain_word(pins):
    """An input's word is no register firmware writes, so a compare that
    read it as one would match against a value nothing stores."""
    pins.map_counter(0x50010000, 1)
    pins.map_register(0x50010004)
    with pytest.raises(AbiError):
        pins.map_compare(0x50010000, compare=GPIO_IN, event=0x50010004,
                         irq=0, enable=0x50010004, enable_mask=1)


def test_an_input_built_on_an_input_faults_and_does_not_recurse(cpu):
    """An input whose OUT, DIR or pad is an input register -- itself, or
    another one that reads it back -- would read itself until the stack ran
    out and took the process with it. The core refuses to read a word
    through an input, so a mis-built board faults at IN instead (OH-274's
    architect review)."""
    other = GPIO_IN + 0x100
    cpu.map_register(GPIO_DIR, 0)
    for n in range(4):
        cpu.map_register(pad(n), 0)
    cpu.map_input(GPIO_IN, out=GPIO_IN, enable=GPIO_DIR, pad_base=PIN_CNF,
                  pad_stride=PAD_STRIDE, pads=PADS,
                  connect_mask=INPUT_DISCONNECT, connect_value=0,
                  pull_mask=PULL, pull_up_value=PULL_UP)
    with pytest.raises(MemoryFault) as caught:
        cpu.read_word(GPIO_IN)
    assert f"0x{GPIO_IN:08x}" in str(caught.value), str(caught.value)
    cpu.map_register(GPIO_OUT, 0)
    for address, enable in ((GPIO_IN, other), (other, GPIO_IN)):
        cpu.map_input(address, out=GPIO_OUT, enable=enable, pad_base=PIN_CNF,
                      pad_stride=PAD_STRIDE, pads=PADS,
                      connect_mask=INPUT_DISCONNECT, connect_value=0,
                      pull_mask=PULL, pull_up_value=PULL_UP)
    with pytest.raises(MemoryFault) as caught:
        cpu.read_word(other)
    assert f"0x{other:08x}" in str(caught.value), str(caught.value)
    cpu.map_input(GPIO_IN, out=GPIO_OUT, enable=GPIO_DIR, pad_base=GPIO_IN,
                  pad_stride=PAD_STRIDE, pads=0b1,
                  connect_mask=0, connect_value=0,
                  pull_mask=PULL, pull_up_value=PULL_UP)
    with pytest.raises(MemoryFault):
        cpu.read_word(GPIO_IN)
