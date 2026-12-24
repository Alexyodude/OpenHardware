# OpenHardware — one pad, seen by PINx and by the ADC, OH-458.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# The port and the converter used to be told about a pad separately, so a
# pulled-up A0 read high and converted to 0. Each check here asks both. The
# first half is the core, with codes it was handed; then the board, with volts;
# then a compiled sketch.

import pytest

from core.avr import abi
from tests.avr.test_adc import AVCC, INTERNAL, convert
from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch
from tests.avr.test_arduino_sketch import HERE as SKETCHES
from webui import api
from webui.boards import atmega328p as board

PINC, DDRC, PORTC = board.PORTS["C"]
PINB = board.PORTS["B"][0]
A0 = board.HEADER["A0"]
A1 = board.HEADER["A1"]

#: What channel 0 converts to while a voltage is held: neither end of the scale.
CODE = 0x155
FULL = 0x3FF


def fill_with_nops(cpu) -> None:
    for address in range(0x400):
        cpu.write_program(address, 0)


@pytest.fixture
def pad(cpu):
    """A port and an ADC whose channel 0 is bit 0 of it, and no board."""
    cpu.map_port(pin=PINC, direction=DDRC, output=PORTC)
    cpu.map_adc(data=board.ADCL, control=board.ADCSRA, mux=board.ADMUX,
                vector=board.ADC_VECTOR)
    cpu.hold_adc({AVCC | 0: CODE, AVCC | 1: CODE, INTERNAL | 0: CODE})
    cpu.map_adc_pad(0, pin=PINC, bit=0)
    fill_with_nops(cpu)
    return cpu


@pytest.fixture
def uno(cpu):
    board.install(cpu)
    fill_with_nops(cpu)
    return cpu


def both(cpu, reference: int = AVCC) -> tuple[int, int]:
    """What the pad converts to, and what PINC says of it."""
    return convert(cpu, reference | 0), cpu.read_data(PINC) & 1


# --- the core ---------------------------------------------------------------


def test_the_port_and_the_adc_agree_on_every_kind_of_pad(pad):
    """Every way the outside can be, against every way DDRx and PORTx can."""
    outside = {
        # name: drive_port, hold_port, then the answer for a plain input and
        # for one with its pull-up on
        "open": ((0, 0), (0, 0, 0), (0, 0), (FULL, 1)),
        "driven high": ((1, 1), (0, 0, 0), (FULL, 1), (FULL, 1)),
        "driven low": ((1, 0), (0, 0, 0), (0, 0), (0, 0)),
        "held high": ((0, 0), (1, 1, 0), (CODE, 1), (CODE, 1)),
        "held low": ((0, 0), (1, 0, 1), (CODE, 0), (CODE, 0)),
        "held between": ((0, 0), (1, 0, 0), (CODE, 0), (CODE, 1)),
        "held high, driven low": ((1, 0), (1, 1, 0), (CODE, 1), (CODE, 1)),
        "held low, driven high": ((1, 1), (1, 0, 1), (CODE, 0), (CODE, 0)),
        "held between, driven high": ((1, 1), (1, 0, 0), (CODE, 0), (CODE, 1)),
        "held between, driven low": ((1, 0), (1, 0, 0), (CODE, 0), (CODE, 1)),
    }
    for name, (drive, hold, plain, pulled_up) in outside.items():
        pad.drive_port(PINC, driven=drive[0], levels=drive[1])
        pad.hold_port(PINC, held=hold[0], high=hold[1], low=hold[2])
        for direction, output, expected in (
            (0, 0, plain), (0, 1, pulled_up), (1, 0, (0, 0)), (1, 1, (FULL, 1)),
        ):
            pad.write_data(DDRC, direction)
            pad.write_data(PORTC, output)
            assert both(pad) == expected, (name, direction, output)


def test_a_high_pad_is_full_scale_on_a_lower_reference_too(pad):
    pad.write_data(PORTC, 1)
    assert both(pad, INTERNAL) == (FULL, 1)


def test_neither_statement_undoes_the_other(pad):
    pad.hold_port(PINC, held=1, high=1, low=0)
    pad.drive_port(PINC, driven=1, levels=0)
    assert both(pad) == (CODE, 1)
    pad.hold_port(PINC, held=0, high=0, low=0)
    assert both(pad) == (0, 0), "the level is still there under the voltage"
    pad.write_data(PORTC, 1)
    assert both(pad) == (0, 0), "and beats the pull-up"


def test_only_the_channel_s_own_pin_decides_it(pad):
    pad.hold_port(PINC, held=0xFE, high=0xFE, low=0)
    assert both(pad) == (0, 0)
    assert convert(pad, AVCC | 1) == CODE, "channel 1 was given no pad"
    pad.map_adc_pad(1, pin=PINC, bit=7)
    pad.write_data(DDRC, 0x80)
    assert convert(pad, AVCC | 1) == 0


def test_a_channel_with_no_code_is_refused_whatever_its_pad_does(pad):
    """0 on REFS is AREF, which nothing states a voltage for."""
    pad.write_data(PORTC, 1)
    with pytest.raises(abi.MemoryFault, match="channel 0 with REFS1:0 at 0"):
        convert(pad, 0)


def test_the_pad_is_sampled_when_the_conversion_starts(pad):
    pad.write_data(PORTC, 1)
    pad.write_data(board.ADMUX, AVCC)
    pad.write_data(board.ADCSRA, 0xC0)
    pad.write_data(PORTC, 0)
    while pad.read_data(board.ADCSRA) & 0x40:
        pad.step()
    assert pad.read_data(board.ADCL) | pad.read_data(board.ADCL + 1) << 8 == FULL


def test_a_held_voltage_and_the_pads_survive_a_reset(pad):
    pad.hold_port(PINC, held=1, high=1, low=0)
    pad.reset()
    fill_with_nops(pad)
    assert both(pad) == (CODE, 1)
    pad.hold_port(PINC, held=0, high=0, low=0)
    assert both(pad) == (0, 0)


def test_mapping_again_forgets_them(pad):
    pad.hold_port(PINC, held=1, high=1, low=0)
    pad.map_port(pin=PINC, direction=DDRC, output=PORTC)
    assert both(pad) == (0, 0)
    pad.map_adc(data=board.ADCL, control=board.ADCSRA, mux=board.ADMUX,
                vector=board.ADC_VECTOR)
    pad.hold_adc({AVCC | 0: CODE})
    assert both(pad) == (CODE, 0), "and the channel has no pad any more"


def test_a_port_that_cannot_be_held_is_refused_and_nothing_changes(pad):
    pad.hold_port(PINC, held=1, high=1, low=0)
    for address in (PINB, DDRC, PINC + 0x10000, PINC - 0x10000):
        with pytest.raises(abi.AbiError):
            pad.hold_port(address, held=0, high=0, low=0)
    for held, high, low in ((0x100, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1),
                            (1, 1, 1), (1, 0x100, 0), (1, 0, 0x100),
                            (1, -1, 0), (1, 0, -1)):
        with pytest.raises(abi.AbiError):
            pad.hold_port(PINC, held=held, high=high, low=low)
    # C on its own, for a caller that is not this binding.
    for held, high, low in ((0, 1, 0), (0, 0, 1), (1, 1, 1)):
        assert not pad._lib.avr_hold_port(pad._handle, PINC, held, high, low)
    assert both(pad) == (CODE, 1)


def test_a_pad_that_does_not_exist_is_refused_and_nothing_changes(pad):
    pad.write_data(PORTC, 1)
    for channel, pin, bit in ((16, PINC, 0), (-1, PINC, 0), (256, PINC, 0),
                              (0, PINB, 0), (0, PINC + 0x10000, 1),
                              (0, PINC - 0x10000, 1), (0, PINC, 8),
                              (0, PINC, -1), (0, PINC, 256)):
        with pytest.raises(abi.AbiError):
            pad.map_adc_pad(channel, pin=pin, bit=bit)
    for channel, pin, bit in ((16, PINC, 0), (0, PINB, 0), (0, PINC, 8)):
        assert not pad._lib.avr_map_adc_pad(pad._handle, channel, pin, bit)
    assert both(pad) == (FULL, 1)


def test_a_pad_needs_an_adc(cpu):
    cpu.map_port(pin=PINC, direction=DDRC, output=PORTC)
    with pytest.raises(abi.AbiError):
        cpu.map_adc_pad(0, pin=PINC, bit=0)


def test_a_held_voltage_that_changes_the_level_is_an_edge(pad):
    """The pin interrupts watch the same pad, so a voltage raises them too."""
    pad.map_pin_change(flag=board.PCIFR, enable=board.PCICR, bit=1, vector=4,
                       pin=PINC, mask=board.PCMSK1, last_bit=6)
    pad.write_data(board.PCMSK1, 1)
    for held, high, low, edge in (
        (1, 1, 0, 1), (1, 1, 0, 0), (1, 0, 0, 1), (1, 0, 1, 0), (1, 1, 0, 1),
    ):
        pad.write_data(board.PCIFR, 0xFF)
        pad.hold_port(PINC, held=held, high=high, low=low)
        assert pad.read_data(board.PCIFR) >> 1 & 1 == edge, (held, high, low)


# --- the board, in volts ----------------------------------------------------


def test_a_voltage_is_a_level_too(uno):
    board.hold_volts(uno, {A0: 5.0})
    assert both(uno) == (FULL, 1)
    board.hold_volts(uno, {})
    assert both(uno) == (0, 0)
    uno.write_data(PORTC, 1)
    board.hold_volts(uno, {A0: 0.0})
    assert both(uno) == (0, 0)


def test_a_level_is_a_voltage_too(uno):
    board.drive_gpio(uno, {A0: True})
    assert both(uno) == (FULL, 1)
    uno.write_data(PORTC, 1)
    board.drive_gpio(uno, {A0: False})
    assert both(uno) == (0, 0)


def test_the_input_levels_are_where_a_voltage_becomes_one(uno):
    """At each limit, just inside it, and with the pull-up off and on."""
    for volts, plain, pulled_up in (
        (3.0, 1, 1), (2.999, 0, 1), (1.501, 0, 1), (1.5, 0, 0),
    ):
        board.hold_volts(uno, {A0: volts})
        code = int(volts * 1024 / 5)
        uno.write_data(PORTC, 0)
        assert both(uno) == (code, plain), volts
        uno.write_data(PORTC, 1)
        assert both(uno) == (code, pulled_up), volts


def test_the_page_s_two_statements_agree_in_either_order(uno):
    """The page posts every voltage, and a level for each that is one."""
    volts, levels = {A0: 2.0, A1: 4.0}, {A1: True}
    for first, second in (
        (lambda: board.hold_volts(uno, volts), lambda: board.drive_gpio(uno, levels)),
        (lambda: board.drive_gpio(uno, levels), lambda: board.hold_volts(uno, volts)),
    ):
        first()
        second()
        assert uno.read_data(PINC) == 0b10
        assert convert(uno, AVCC | 0) == int(2.0 * 1024 / 5)
        assert convert(uno, AVCC | 1) == int(4.0 * 1024 / 5)


def test_every_analog_pin_is_its_own_pad(uno):
    for channel in range(6):
        port, bit = board.HEADER[f"A{channel}"]
        uno.write_data(board.PORTS[port][2], 1 << bit)
        assert [convert(uno, AVCC | other) for other in range(6)] == [
            FULL if other == channel else 0 for other in range(6)]


def test_a_voltage_on_a_digital_pin_reads_there_too(uno):
    board.hold_volts(uno, {board.HEADER["8"]: 5.0})
    assert uno.read_data(PINB) == 1
    assert uno.read_data(PINC) == 0


def test_the_spi_reads_a_voltage_on_miso(uno):
    uno.write_data(board.SPCR, 0x50)
    for volts, byte in ((5.0, 0xFF), (0.0, 0x00)):
        board.hold_volts(uno, {board.HEADER["12"]: volts})
        uno.write_data(board.SPDR, 0x5A)
        assert uno.read_data(board.SPDR) == byte, volts


# --- a compiled sketch ------------------------------------------------------


def test_a_compiled_sketch_reads_one_pad_both_ways():
    image, _ = compile_sketch(SKETCHES / "arduino" / "pad.cpp",
                              (*SERIAL_SOURCES, "wiring_analog.c"))
    for volts, expected in (
        ({}, b"1023 1\r\n0 0\r\n1023 1\r\n"),
        ({A0: 5.0}, b"1023 1\r\n1023 1\r\n1023 1\r\n"),
        ({A0: 2.0}, b"409 1\r\n409 0\r\n1023 1\r\n"),
    ):
        with api.load_firmware(BOARD, image, base=0) as session:
            board.hold_volts(session.cpu, volts)
            for _ in range(60_000):
                session.step()
            assert board.uart0_output(session.cpu) == expected, volts
            assert session.cpu.read_data(PINB) & 0x20, "pin 13, at the end"
