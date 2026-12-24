# OpenHardware — timers 0 and 2 driving their pads (OH-449).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `analogWrite` hands a pad to a timer, and `PINx` then reads the waveform the
# timer makes there. The numbers are the datasheet's: a fast PWM pad is high for
# OCRnx + 1 counts of 256, and a phase-correct one for 2 * OCRnx of 510.
#
# Every test of a waveform runs with the pad's PORTx bit clear and set, because
# `PINx` used to read that bit and either value alone could be right by luck.

import importlib.util
import pathlib
import typing

import pytest

from core.avr import abi
from webui import api
from webui.boards import atmega328p as board

TESTS = pathlib.Path(__file__).resolve().parent

SREG = 0x5F
I_FLAG = 1 << 7
SMCR = 0x53
SLEEP_ENABLE = 1 << 0        # SM2:0 zero beside it, which is idle mode
GPIOR1, GPIOR2 = 0x4A, 0x4B   # `iom328p.h`, for the compiled sketch

RETI = 0x9518
SLEEP = 0x9588
HERE = 0xCFFF                # rjmp to itself: one instruction, for ever

#: Where the program under test starts, clear of the vectors.
MAIN = 0x100

#: The bits of TIFR0 and TIMSK0: the overflow and the two compare matches.
OVERFLOW, COMPARE_A, COMPARE_B = 1 << 0, 1 << 1, 1 << 2

#: The waveform modes, as (WGMn1:0 in TCCRnA, WGMn2 in TCCRnB).
NORMAL = (0, 0)
PHASE_CORRECT = (1, 0)
CTC = (2, 0)
FAST = (3, 0)
PHASE_CORRECT_TO_OCRA = (1, 1 << 3)
FAST_TO_OCRA = (3, 1 << 3)

#: COMnx1:0 for a pad cleared on the match counting up, and for its inverse.
CLEAR, SET = 0b10, 0b11

#: Clock select 1, which is one count for each instruction in both timers.
EVERY_INSTRUCTION = 1


class Pad(typing.NamedTuple):
    """A pad and the registers of the timer that drives it."""
    label: str
    control_a: int
    control_b: int
    counter: int
    compare_a: int
    compare: int
    com_shift: int


TIMER0 = (board.TCCR0A, board.TCCR0B, board.TCNT0, board.OCR0A)
TIMER2 = (board.TCCR2A, board.TCCR2B, board.TCNT2, board.OCR2A)
PADS = (
    Pad("6", *TIMER0, board.OCR0A, 6),
    Pad("5", *TIMER0, board.OCR0B, 4),
    Pad("11", *TIMER2, board.OCR2A, 6),
    Pad("3", *TIMER2, board.OCR2B, 4),
)


@pytest.fixture
def uno(cpu):
    board.install(cpu)
    return cpu


def run(cpu, steps: int) -> None:
    for _ in range(steps):
        cpu.step()


def read_pad(cpu, label: str) -> int:
    port, bit = board.HEADER[label]
    return cpu.read_data(board.PORTS[port][0]) >> bit & 1


def start(cpu, pad: Pad, mode=FAST, com=CLEAR, compare=128, *, top=None,
          port=0, output=True, clock=EVERY_INSTRUCTION) -> None:
    """Reset, then a loop at `MAIN` and `pad` given to its timer, which starts
    at zero with this call. `port` is the pad's PORTx bit."""
    cpu.reset()
    cpu.write_program(MAIN, HERE)
    cpu.pc = MAIN
    letter, bit = board.HEADER[pad.label]
    _, direction, latch = board.PORTS[letter]
    cpu.write_data(direction, output << bit)
    cpu.write_data(latch, port << bit)
    if top is not None:
        cpu.write_data(pad.compare_a, top)
    cpu.write_data(pad.compare, compare)
    cpu.write_data(pad.control_a, com << pad.com_shift | mode[0])
    cpu.write_data(pad.control_b, mode[1] | clock)


def levels(cpu, pad: Pad, steps: int) -> list[int]:
    """The pad's level now, and after each of the next `steps - 1`."""
    seen = []
    for _ in range(steps):
        seen.append(read_pad(cpu, pad.label))
        cpu.step()
    return seen


def expect(cpu, pad: Pad, waveform: list[int], **setup) -> None:
    """`waveform` for two whole periods, whatever PORTx says, and its inverse
    from the other compare output. A period goes by first: the pad is low at
    reset, and the end of the first period is what puts it right.
    `test_compare_latch.py` has that first period."""
    for port in (0, 1):
        for com in (CLEAR, SET):
            start(cpu, pad, com=com, port=port, **setup)
            run(cpu, len(waveform))
            wanted = [level ^ (com == SET) for level in waveform]
            assert levels(cpu, pad, 2 * len(waveform)) == 2 * wanted, (
                pad.label, com, port, setup)


# --- timer 0's clock ---------------------------------------------------------


def test_timer_0_counts_at_the_clock_the_program_selects(uno):
    """Selects 6 and 7 are the T0 pin, which nothing here drives."""
    for select, prescaler in enumerate((0, 1, 8, 64, 256, 1024, 0, 0)):
        start(uno, PADS[0], NORMAL, com=0, clock=select)
        run(uno, 3 * 1024)
        wanted = 3 * 1024 // prescaler & 0xFF if prescaler else 0
        assert uno.read_data(board.TCNT0) == wanted, f"clock select {select}"
        run(uno, (prescaler or 1024) - 1)
        assert uno.read_data(board.TCNT0) == wanted, "a tick came early"


def test_a_stopped_timer_0_holds_the_count_written_to_it(uno):
    start(uno, PADS[0], NORMAL, com=0, clock=0)
    uno.write_data(board.TCNT0, 77)
    run(uno, 1024)
    assert uno.read_data(board.TCNT0) == 77


def test_a_stopped_timer_0_ends_no_idle_sleep_and_a_running_one_does(uno):
    for clock in (0, EVERY_INSTRUCTION):
        start(uno, PADS[0], NORMAL, com=0, clock=clock)
        uno.write_program(MAIN, SLEEP)
        uno.write_data(board.TIMSK0, 1 << board.TOV0)
        uno.write_data(SMCR, SLEEP_ENABLE)
        uno.write_data(SREG, I_FLAG)
        if clock:
            uno.step()
            assert uno.pc == MAIN + 1
        else:
            with pytest.raises(abi.Unimplemented, match="0x9588"):
                uno.step()


def test_timer_0_takes_its_two_compare_vectors(uno):
    """`TIMER0_COMPA_vect _VECTOR(14)` and `TIMER0_COMPB_vect _VECTOR(15)`, two
    words each, on the tick that leaves the value, and the count starting again
    at OCR0A."""
    for enable, vector in ((COMPARE_A, 28), (COMPARE_B, 30)):
        start(uno, PADS[0], CTC, com=0, compare=9)
        uno.write_data(board.OCR0B, 9)
        uno.write_program(vector, RETI)
        uno.write_data(board.TIMSK0, enable)
        uno.write_data(SREG, I_FLAG)
        run(uno, 10)
        assert uno.pc == MAIN
        assert uno.read_data(board.TCNT0) == 0
        assert uno.read_data(board.TIFR0) == COMPARE_A | COMPARE_B
        run(uno, 1)
        assert uno.pc == vector
        assert uno.read_data(board.TIFR0) == (COMPARE_A | COMPARE_B) ^ enable


# --- the waveforms -----------------------------------------------------------


def test_fast_pwm_is_high_for_the_match_and_everything_under_it(uno):
    """`analogWrite(6, 128)` leaves the first case, 129 counts of 256."""
    for pad in PADS:
        for compare in (128, 0, 1, 254, 255):
            high = compare + 1
            expect(uno, pad, [1] * high + [0] * (256 - high), mode=FAST,
                   compare=compare)


def test_phase_correct_pwm_is_high_round_the_bottom_and_steady_at_the_ends(uno):
    """Up to 255 and back in 510 counts. The pad falls on the match going up
    and rises on the one coming down, and 0 and 255 have neither."""
    for pad in PADS:
        for compare in (128, 0, 1, 254, 255):
            # Counts 0 to `compare`, then all of the way up and down above it.
            # The rest of the way down is one count shorter: 0 was the first.
            above = 2 * (255 - compare)
            waveform = ([1] * (compare + 1) + [0] * above
                        + [1] * (compare - 1) if compare else [0] * 510)
            assert len(waveform) == 510 and sum(waveform) == 2 * compare
            expect(uno, pad, waveform, mode=PHASE_CORRECT, compare=compare)


def test_the_b_pads_follow_a_period_that_ends_at_the_a_register(uno):
    """Modes 7 and 5, whose TOP is OCRnA."""
    for pad in PADS:
        if pad.compare == pad.compare_a:
            continue
        expect(uno, pad, [1] * 51 + [0] * 50, mode=FAST_TO_OCRA, compare=50,
               top=100)
        expect(uno, pad, [1] * 51 + [0] * 100 + [1] * 49,
               mode=PHASE_CORRECT_TO_OCRA, compare=50, top=100)
        expect(uno, pad, [1] * 200, mode=PHASE_CORRECT_TO_OCRA, compare=100,
               top=100)


def test_the_timer_drives_its_own_pad_and_no_other(uno):
    """Each pad alone, with every other pad of the header an output held high
    by its port."""
    for pad in PADS:
        start(uno, pad, com=SET)                 # low for the first 129 counts
        for _, direction, latch in board.PORTS.values():
            uno.write_data(direction, 0xFF)
            uno.write_data(latch, 0xFF)
        low = [label for label in board.HEADER if not read_pad(uno, label)]
        assert low == [pad.label]


# --- when the pad is the port's ----------------------------------------------


def test_a_pad_the_timer_does_not_drive_reads_its_port(uno):
    """COM 0 is a pad left to the port, and so is COM 1 in a PWM mode, but for
    OCnA where OCRnA is TOP. Fails if `connection_a` or `connection_b` drops
    its test of the mode."""
    for pad in PADS:
        unconnected = [(mode, 0) for mode in (NORMAL, CTC, FAST, PHASE_CORRECT)]
        unconnected += [(FAST, 1), (PHASE_CORRECT, 1)]
        if pad.compare != pad.compare_a:
            unconnected += [(FAST_TO_OCRA, 1), (PHASE_CORRECT_TO_OCRA, 1)]
        for mode, com in unconnected:
            for port in (0, 1):
                start(uno, pad, mode, com, port=port, top=200)
                assert levels(uno, pad, 520) == [port] * 520, (pad, mode, com)


def test_a_pad_that_is_an_input_reads_the_wire_and_not_the_timer(uno):
    """DDRx gates the compare output, as it does the port's: with it clear the
    pad reads what drives it, or its pull-up. Fails if the read of `PINx`
    leaves the direction out of the compare output."""
    for pad in PADS:
        for com in (CLEAR, SET):
            for port in (0, 1):
                start(uno, pad, com=com, port=port, output=False)
                assert levels(uno, pad, 256) == [port] * 256, "the pull-up"
                for wire in (0, 1):
                    board.drive_gpio(uno, {board.HEADER[pad.label]: wire})
                    assert levels(uno, pad, 256) == [wire] * 256, "the wire"
                board.drive_gpio(uno, {})


# --- a compiled sketch -------------------------------------------------------


def test_a_compiled_sketch_sees_its_own_analogwrite_go_up_and_down():
    """`pwm_read.cpp` looks at PIND once for each count of a period, so this is
    the pad as a program has it: 129 looks of 256 find it high."""
    spec = importlib.util.spec_from_file_location(
        "arduino_sketch_build", TESTS / "test_arduino_sketch.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    image, _ = build.compile_sketch(TESTS / "arduino" / "pwm_read.cpp",
                                    ("wiring_analog.c",))
    with api.load_firmware("Arduino Uno", image, base=0) as session:
        cpu = session.cpu
        run(cpu, 50_000)
        assert board.pin_states(cpu)["13"] == "high", "the sketch never finished"
        assert cpu.read_data(GPIOR1) | cpu.read_data(GPIOR2) << 8 == 129
