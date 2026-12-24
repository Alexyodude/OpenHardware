# OpenHardware — the Uno's PWM pads at COMnx1:COMnx0 = 01 (OH-450).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# COM 01 toggles the pad in some waveform modes and leaves it to its port in
# others. The expected modes are written out here from the ATmega328P
# datasheet (7810D) rather than imported from the board file.

import pytest

from webui.boards import atmega328p as uno

#: pad -> (TCCRnA, the position of its COM bits, how many modes its timer has,
#: the modes whose table says "normal port operation" at COM 01). Tables 14-2 to
#: 14-7 for timer 0, 15-2 to 15-4 for timer 1 and 17-2 to 17-7 for timer 2;
#: 14-8, 15-5 and 17-8 number the modes.
#: Every other mode toggles the pad or is reserved.
PADS = {
    "6": (0x44, 6, 8, {1, 3}),
    "5": (0x44, 4, 8, set()),
    "9": (0x80, 6, 16, set(range(16)) - {0, 4, 9, 11, 12, 13, 14, 15}),
    "10": (0x80, 4, 16, set(range(16)) - {0, 4, 12, 13}),
    "11": (0xB0, 6, 8, {1, 3}),
    "3": (0xB0, 4, 8, set()),
}


@pytest.fixture
def cpu():
    abi = pytest.importorskip("core.avr.abi")
    with abi.Cpu() as cpu:
        uno.install(cpu)
        for direction in (uno.DDRB, uno.DDRD):
            cpu.write_data(direction, 0xFF)
        yield cpu


def answers(cpu, label, com, mode, other_bits=0) -> tuple[str, str]:
    """What `pin_states` says of a pad with its port bit clear, then set."""
    control, shift, _, _ = PADS[label]
    cpu.write_data(control, com << shift | mode & 0b11)
    cpu.write_data(control + 1, mode >> 2 << 3 | other_bits)
    said = []
    for level in (0x00, 0xFF):
        for output in (uno.PORTB, uno.PORTD):
            cpu.write_data(output, level)
        said.append(uno.pin_states(cpu)[label])
    return tuple(said)


def test_pin_6_follows_its_port_where_wgm02_is_clear_in_a_pwm_mode(cpu):
    for mode in (1, 3):
        assert answers(cpu, "6", 0b01, mode) == ("low", "high"), mode
    for mode in (0, 2, 5, 7):
        assert answers(cpu, "6", 0b01, mode) == ("unknown", "unknown"), mode


def test_every_pad_at_com_01_answers_as_its_own_table_says(cpu):
    for label, (_, _, modes, port) in PADS.items():
        for mode in range(modes):
            expected = ("low", "high") if mode in port else ("unknown", "unknown")
            assert answers(cpu, label, 0b01, mode) == expected, (label, mode)


def test_com_00_is_always_the_port_and_10_and_11_never_are(cpu):
    for label, (_, _, modes, _) in PADS.items():
        for mode in range(modes):
            assert answers(cpu, label, 0b00, mode) == ("low", "high"), (label, mode)
            for com in (0b10, 0b11):
                assert answers(cpu, label, com, mode) == (
                    "unknown", "unknown"), (label, com, mode)


def test_the_other_bits_of_control_register_b_do_not_change_the_mode(cpu):
    """The clock select, and bit 4, which timers 0 and 2 read as zero."""
    for label in ("6", "11"):
        assert answers(cpu, label, 0b01, 3, 0b1_0111) == ("low", "high"), label
    assert answers(cpu, "9", 0b01, 5, 0b1100_0111) == ("low", "high")


def test_an_input_stays_an_input_at_com_01(cpu):
    cpu.write_data(uno.DDRD, 0)
    for mode in (1, 7):
        assert answers(cpu, "6", 0b01, mode) == ("input", "input"), mode
