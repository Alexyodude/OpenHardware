# OpenHardware — timer 1 driving pins 9 and 10 (OH-469).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# What `test_compare_output.py` asks of timers 0 and 2, of the timer with the
# buffered compares and the tops of its own. One count is one step throughout.
# The numbers are the datasheet's: with two slopes a pad is high for 2 * OCR1x
# counts of 2 * TOP, and with one for OCR1x + 1 of TOP + 1.
#
# Each mode's waveform runs with the pad's PORTx bit clear and set, because
# `PINx` used to read that bit and either value alone could be right by luck.

import typing

import pytest

from core.avr import abi
from tests.avr.test_compare_output import HERE, MAIN, levels, read_pad
from tests.avr.test_timer1 import MAPPING, run, write16
from webui.boards import atmega328p as board


class Pad(typing.NamedTuple):
    label: str
    compare: int
    com_shift: int


PIN_9 = Pad("9", board.OCR1A, 6)
PIN_10 = Pad("10", board.OCR1B, 4)
PADS = (PIN_9, PIN_10)

#: COM1x1:0 for a pad cleared on the match counting up, and for its inverse.
CLEAR, SET = 0b10, 0b11

#: The PWM modes by WGM13:0, and what holds each one's top: a constant, ICR1 or
#: OCR1A.
ICR1, OCR1A = board.ICR1, board.OCR1A
TWO_SLOPES = {1: 0xFF, 2: 0x1FF, 3: 0x3FF, 8: ICR1, 9: OCR1A, 10: ICR1, 11: OCR1A}
ONE_SLOPE = {5: 0xFF, 6: 0x1FF, 7: 0x3FF, 14: ICR1, 15: OCR1A}
NOT_PWM = (0, 4, 12, 13)      # 13 is reserved, and counts as 0 does

#: The top for the modes that hold it in a register.
TOP = 300


@pytest.fixture
def uno(cpu):
    board.install(cpu)
    return cpu


def start(cpu, pad: Pad, mode: int, com: int, compare: int, *, top: int = TOP,
          port: int = 0, output: bool = True, clock: int = 1) -> None:
    """Reset, then a loop at `MAIN` and `pad` given to timer 1, which counts
    from zero with this call. `port` is the pad's PORTx bit."""
    cpu.reset()
    cpu.write_program(MAIN, HERE)
    cpu.pc = MAIN
    letter, bit = board.HEADER[pad.label]
    _, direction, latch = board.PORTS[letter]
    cpu.write_data(direction, output << bit)
    cpu.write_data(latch, port << bit)
    # In mode 0, where a compare is in force as soon as it is written.
    write16(cpu, OCR1A, top)
    write16(cpu, pad.compare, compare)
    cpu.write_data(board.TCCR1A, com << pad.com_shift | mode & 3)
    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12)
    write16(cpu, ICR1, top)      # which only the modes it is the top of take
    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12 | clock)


def waveform(mode: int, compare: int, top: int) -> list[int]:
    """One period from a count of 0, non-inverted."""
    if mode in ONE_SLOPE:
        return [1] * (compare + 1) + [0] * (top - compare)
    if compare == 0:
        return [0] * (2 * top)
    # 0 to `compare`, all of the way up and down above it, and the rest of the
    # way down, which is one count shorter: 0 was the first.
    return [1] * (compare + 1) + [0] * (2 * (top - compare)) + [1] * (compare - 1)


def expect(cpu, pad: Pad, mode: int, compare: int) -> None:
    """Two whole periods, whatever PORTx says, and the inverse from COM 3. One
    goes by first: the pad is low at reset, and the end of the first period is
    what puts it right. `test_timer1_latch.py` has that first period."""
    top = {**TWO_SLOPES, **ONE_SLOPE}[mode]
    period = waveform(mode, compare, TOP if top in (ICR1, OCR1A) else top)
    for port in (0, 1):
        for com in (CLEAR, SET):
            start(cpu, pad, mode, com, compare, port=port)
            run(cpu, len(period))
            wanted = [level ^ (com == SET) for level in period]
            assert levels(cpu, pad, 2 * len(period)) == 2 * wanted, (
                pad.label, mode, compare, com, port)


# --- the waveforms -----------------------------------------------------------


def test_analogwrite_128_is_high_for_256_counts_of_510(uno):
    """The Arduino core's `init()` puts timer 1 in mode 1."""
    for pad in PADS:
        for port in (0, 1):
            start(uno, pad, 1, CLEAR, 128, port=port)
            run(uno, 510)
            assert sum(levels(uno, pad, 510)) == 256


def test_fast_pwm_to_icr1_is_high_for_the_match_and_everything_under_it(uno):
    for pad in PADS:
        for port in (0, 1):
            start(uno, pad, 14, CLEAR, 100, port=port)
            run(uno, TOP + 1)
            assert sum(levels(uno, pad, TOP + 1)) == 101


def test_every_pwm_mode_follows_its_own_top(uno):
    """At the ends too, where a pad with two slopes is steady. A pad whose own
    compare is the top has only that one."""
    for mode, top in {**TWO_SLOPES, **ONE_SLOPE}.items():
        last = TOP if top in (ICR1, OCR1A) else top
        for pad in PADS:
            for compare in ([TOP] if top == pad.compare
                            else [0, 1, 128, last - 1, last]):
                expect(uno, pad, mode, compare)


def test_a_new_duty_waits_for_the_turn_that_loads_it(uno):
    """OCR1x is buffered: one written at count 20 is in force from the top in
    mode 1, and from the bottom in modes 8 and 14. Fails if the pad is worked
    out from the register."""
    old, new = 50, 200
    for pad in PADS:
        for mode, top in ((1, 0xFF), (8, TOP), (14, TOP)):
            start(uno, pad, mode, CLEAR, old)
            before, after = waveform(mode, old, top), waveform(mode, new, top)
            turn = top if mode == 1 else len(before)
            run(uno, len(before))
            seen = levels(uno, pad, 20)
            write16(uno, pad.compare, new)
            seen += levels(uno, pad, 2 * len(before) - 20)
            assert seen == before[:turn] + after[turn:] + after, (pad, mode)


def test_the_timer_drives_its_own_pad_and_no_other(uno):
    """Each pad alone, with every other pad of the header an output held high
    by its port."""
    for pad in PADS:
        start(uno, pad, 1, SET, 128)             # low until the match
        for _, direction, latch in board.PORTS.values():
            uno.write_data(direction, 0xFF)
            uno.write_data(latch, 0xFF)
        low = [label for label in board.HEADER if not read_pad(uno, label)]
        assert low == [pad.label]


def test_each_pad_has_a_compare_and_a_connection_of_its_own(uno):
    """Pin 9 driven all along, and pin 10 beside it with every COM1B."""
    for com, wanted in ((0, [0] * 510), (1, [0] * 510),
                        (CLEAR, waveform(1, 60, 0xFF)),
                        (SET, [level ^ 1 for level in waveform(1, 60, 0xFF)])):
        start(uno, PIN_10, 1, com, 60)
        uno.write_data(board.PORTS["B"][1], 0b110)
        uno.write_data(board.TCCR1A, CLEAR << 6 | com << 4 | 1)
        run(uno, 510)
        seen = []
        for _ in range(510):
            seen.append((read_pad(uno, "9"), read_pad(uno, "10")))
            uno.step()
        # Pin 9's OCR1A is `start`'s TOP, above what mode 1 counts to.
        assert seen == [(1, level) for level in wanted], com


# --- when the pad is the port's ----------------------------------------------


def test_a_pad_the_timer_does_not_drive_reads_its_port(uno):
    """COM 0 leaves the pad to the port in every mode, and so does COM 1 in a
    PWM mode, but for pin 9 in the four that toggle it. Fails if
    `timer16_connection_a` or `timer16_connection_b` drops its test of the
    mode."""
    for pad in PADS:
        toggles = (9, 11, 14, 15) if pad == PIN_9 else ()
        cases = [(mode, 0) for mode in range(16)]
        cases += [(mode, 1) for mode in (*TWO_SLOPES, *ONE_SLOPE)
                  if mode not in toggles]
        for mode, com in cases:
            for port in (0, 1):
                start(uno, pad, mode, com, 128, port=port)
                assert levels(uno, pad, 620) == [port] * 620, (pad, mode, com)


def test_a_pad_that_is_an_input_reads_the_wire_and_not_the_timer(uno):
    for pad in PADS:
        for com in (CLEAR, SET):
            for port in (0, 1):
                start(uno, pad, 1, com, 128, port=port, output=False)
                assert levels(uno, pad, 510) == [port] * 510, "the pull-up"
                for wire in (0, 1):
                    board.drive_gpio(uno, {board.HEADER[pad.label]: wire})
                    assert levels(uno, pad, 510) == [wire] * 510, "the wire"
                board.drive_gpio(uno, {})


# --- the mapping -------------------------------------------------------------


def test_a_pad_out_of_range_maps_nothing(cpu):
    """In the binding, whose ctypes would cut the number to a good one, and in
    C, for a caller that is not this binding."""
    cpu.configure(program_words=board.PROGRAM_WORDS, data_bytes=board.DATA_BYTES)
    pin = board.PORTS["B"][0]
    good = {"pad_a": (pin, 1 << 1), "pad_b": (pin, 1 << 2)}
    for name in good:
        for bad in ((board.DATA_BYTES, 2), (-1, 2), (pin + 0x10000, 2),
                    (pin, 0x100), (pin, -1)):
            with pytest.raises(abi.AbiError):
                cpu.map_timer16(**MAPPING, **{**good, name: bad})
    numbers = [MAPPING[name] for name in (
        "registers", "flag", "enable", "capture_vector", "compare_a_vector",
        "compare_b_vector", "overflow_vector")]
    for pads in ((board.DATA_BYTES, 2, pin, 4), (pin, 2, board.DATA_BYTES, 4)):
        assert not cpu._lib.avr_map_timer16(cpu._handle, *numbers, *pads)
    # And nothing was mapped: the count stays where it is written.
    cpu.write_program(MAIN, HERE)
    cpu.pc = MAIN
    cpu.write_data(board.TCCR1B, 1)
    cpu.write_data(board.TCNT1, 0x5A)
    run(cpu, 9)
    assert cpu.read_data(board.TCNT1) == 0x5A
    cpu.map_timer16(**MAPPING, **good)
