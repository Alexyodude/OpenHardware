# OpenHardware — timer 1's compare outputs hold their level (OH-478).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# What `test_compare_latch.py` asks of timers 0 and 2, of timer 1. A match, the
# turn that loads OCR1x or a FOC1x strobe moves the pad, and a program's other
# writes do not. `test_timer1_output.py` has the steady waveforms.
#
# One count is one step throughout.

import pytest

from tests.avr.test_compare_output import levels, read_pad
from tests.avr.test_timer1 import read16, run, write16
from tests.avr.test_timer1_output import (
    CLEAR, ICR1, NOT_PWM, OCR1A, ONE_SLOPE, PADS, PIN_9, PIN_10, SET, TOP,
    TWO_SLOPES, start, waveform)
from webui.boards import atmega328p as board

TOGGLE = 1
TCCR1C = board.TCCR1A + 2


@pytest.fixture
def uno(cpu):
    board.install(cpu)
    return cpu


def connect(cpu, pad, com, mode) -> None:
    """The control registers alone, with the clock running."""
    cpu.write_data(board.TCCR1A, com << pad.com_shift | mode & 3)
    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12 | 1)


def strobe(cpu, *pads) -> None:
    """FOC1A is bit 7 of TCCR1C and FOC1B bit 6."""
    cpu.write_data(TCCR1C, sum(1 << 7 if pad == PIN_9 else 1 << 6 for pad in pads))


def held_at(cpu, pad, level, mode, com, compare, *, top=TOP) -> None:
    """`start` with the pad put at `level` by a strobe, its port the other way."""
    start(cpu, pad, 12, SET if level else CLEAR, compare, top=top,
          port=1 - level, clock=0)
    strobe(cpu, pad)
    assert read_pad(cpu, pad.label) == level
    connect(cpu, pad, com, mode)


# --- a match -----------------------------------------------------------------


def test_a_toggled_pad_is_a_square_wave_in_clear_on_compare(uno):
    """Half a period is TOP + 1 counts, so 99 makes a wave of 200, and OCR1x
    says where in it the edges fall."""
    for mode, held_in in ((4, OCR1A), (12, ICR1)):
        for pad in PADS:
            for top in (0, 1, 99, 1000):
                for compare in ({top} if pad.compare == held_in
                                else {0, top // 2, top}):
                    for port in (0, 1):
                        start(uno, pad, mode, TOGGLE, compare, top=top, port=port)
                        wanted = [(step + top - compare) // (top + 1) & 1
                                  for step in range(4 * (top + 1))]
                        assert levels(uno, pad, len(wanted)) == wanted, (
                            pad.label, mode, top, compare, port)


def test_a_compare_past_the_top_toggles_nothing(uno):
    for mode, pad in ((4, PIN_10), (12, PIN_9), (12, PIN_10)):
        start(uno, pad, mode, TOGGLE, 10, top=9, port=1)
        assert levels(uno, pad, 60) == [0] * 60, (mode, pad.label)


def test_outside_pwm_a_pad_moves_at_the_first_match(uno):
    """To the level it is given, where neither the next match nor the wrap moves
    it. A toggled one goes back when the count has come round."""
    for pad in PADS:
        for mode in NOT_PWM:
            for com, level in ((CLEAR, 0), (SET, 1)):
                held_at(uno, pad, 1 - level, mode, com, 9, top=9)
                wanted = [1 - level] * 10 + [level] * 40
                assert levels(uno, pad, 50) == wanted, (pad.label, mode, com)
        for mode in (0, 13):
            start(uno, pad, mode, TOGGLE, 9)
            assert levels(uno, pad, 50) == [0] * 10 + [1] * 40, (pad.label, mode)
            write16(uno, board.TCNT1, 0xFFFE)
            # A step for the write, two to the wrap and ten to the match's end.
            assert levels(uno, pad, 20) == [1] * 13 + [0] * 7, (pad.label, mode)


def test_pin_9_toggles_in_the_four_pwm_modes_that_let_it(uno):
    """Once a period: at the top where that is OCR1A, and at OCR1A in fast PWM
    to ICR1."""
    for mode, compare, period in (
            (9, TOP, 2 * TOP), (11, TOP, 2 * TOP), (15, TOP, TOP + 1),
            (14, 0, TOP + 1), (14, 100, TOP + 1), (14, TOP, TOP + 1)):
        for port in (0, 1):
            start(uno, PIN_9, mode, TOGGLE, compare, port=port)
            wanted = [(step + period - compare - 1) // period & 1
                      for step in range(4 * period)]
            assert levels(uno, PIN_9, len(wanted)) == wanted, (mode, compare)


def test_a_match_that_a_write_of_the_count_hides_does_not_move_the_pad(uno):
    for pad in PADS:
        start(uno, pad, 0, SET, 9)
        write16(uno, board.TCNT1, 9)
        assert levels(uno, pad, 20) == [0] * 20
        write16(uno, board.TCNT1, 8)
        assert levels(uno, pad, 4) == [0, 0, 0, 1]


# --- a strobe ----------------------------------------------------------------


def test_a_strobe_is_a_match_on_the_pad_and_on_nothing_else(uno):
    for pad in PADS:
        for mode in NOT_PWM:
            for com, after in ((TOGGLE, [1, 0]), (SET, [1, 1]), (CLEAR, [0, 0])):
                start(uno, pad, mode, com, 0, clock=0)
                write16(uno, board.TCNT1, 7)
                for level in after:
                    strobe(uno, pad)
                    assert read_pad(uno, pad.label) == level, (pad.label, mode, com)
                assert read16(uno, board.TCNT1) == 7
                assert uno.read_data(board.TIFR1) == 0
                assert uno.read_data(TCCR1C) == 0


def test_a_strobe_moves_its_own_pad_only(uno):
    for strobed in ((PIN_9,), (PIN_10,), PADS):
        start(uno, PIN_9, 0, SET, 128, clock=0)
        uno.write_data(board.DDRB, 0b110)
        uno.write_data(board.TCCR1A, SET << 6 | SET << 4)
        strobe(uno, *strobed)
        for pad in PADS:
            assert read_pad(uno, pad.label) == (pad in strobed)


def test_a_strobe_in_a_pwm_mode_does_nothing(uno):
    for pad in PADS:
        for mode in (*TWO_SLOPES, *ONE_SLOPE):
            start(uno, pad, mode, SET, 100, clock=0)
            strobe(uno, pad)
            assert read_pad(uno, pad.label) == 0, (pad.label, mode)


def test_a_strobe_sets_up_a_pad_that_is_still_an_input(uno):
    """How the datasheet says to give a pad its first level. COM 0 ignores the
    strobe."""
    for pad in PADS:
        for com, level in ((0, 0), (SET, 1)):
            start(uno, pad, 0, com, 128, clock=0, output=False)
            strobe(uno, pad)
            connect(uno, pad, SET, 0)
            uno.write_data(board.DDRB, 0b110)
            assert read_pad(uno, pad.label) == level, (pad.label, com)


# --- what does not move a pad ------------------------------------------------


def test_a_write_between_matches_leaves_the_pad_alone(uno):
    """A pad set at count 9 in clear-on-compare, then each write that would have
    moved a level worked out from the count."""
    for pad in PADS:
        def toggled():
            start(uno, pad, 4, TOGGLE, 9, top=9)
            run(uno, 12)
            assert read_pad(uno, pad.label) == 1

        for address, value in ((pad.compare, 200), (pad.compare, 3),
                               (board.TCNT1, 0), (board.TCNT1, 1000)):
            toggled()
            write16(uno, address, value)
            assert read_pad(uno, pad.label) == 1, (pad.label, address, value)
        for mode in range(16):
            for com in (CLEAR, SET):
                toggled()
                connect(uno, pad, com, mode)
                assert read_pad(uno, pad.label) == 1, (pad.label, mode, com)


# --- the turns of the PWM modes ----------------------------------------------


def test_a_new_duty_cycle_starts_at_the_turn_that_loads_it(uno):
    """The wrap of fast PWM, the top of phase correct and the bottom of phase
    and frequency correct. The compare may have moved past the count there, and
    then the pad moves with no match."""
    for mode, load in ((14, TOP + 1), (10, TOP + 1), (8, 2 * TOP + 1)):
        for pad in PADS:
            for old, new in ((200, 50), (50, 200), (TOP, 50), (50, TOP),
                             (50, 0), (0, 50), (TOP, 0), (0, TOP)):
                for com in (CLEAR, SET):
                    start(uno, pad, mode, com, old)
                    before, after = (waveform(mode, each, TOP) for each in (old, new))
                    period = len(before)
                    run(uno, period + 100)
                    write16(uno, pad.compare, new)
                    wanted = (2 * before)[:load] + (3 * after)[load:]
                    wanted = [level ^ (com == SET) for level in wanted[100:]]
                    assert levels(uno, pad, len(wanted)) == wanted, (
                        pad.label, mode, old, new, com)


def test_phase_correct_started_past_its_compare_comes_right_at_the_top(uno):
    """The match on the way up is missed, so the pad is high until the top puts
    it low."""
    for pad in PADS:
        held_at(uno, pad, 1, 10, CLEAR, 50)
        write16(uno, board.TCNT1, TOP - 5)
        run(uno, 1)                              # which the write takes
        assert levels(uno, pad, 10) == [1] * 6 + [0] * 4


def test_a_top_of_zero_holds_a_two_slope_pad(uno):
    """The count stands at 0. A compare of 0 is low and any other is high."""
    for pad in PADS:
        for mode in (8, 10):
            for compare in (0, 5):
                for com in (CLEAR, SET):
                    start(uno, pad, mode, com, compare, top=0)
                    run(uno, 3)
                    wanted = (compare > 0) ^ (com == SET)
                    assert levels(uno, pad, 20) == [wanted] * 20, (
                        pad.label, mode, compare, com)


def test_fast_pwm_that_missed_its_top_wraps_without_a_turn(uno):
    """Nothing loads OCR1x there or starts the pad high."""
    for pad in PADS:
        start(uno, pad, 14, CLEAR, 50)
        run(uno, TOP + 1 + 100)
        write16(uno, board.TCNT1, 0xFFFE)
        # A step for the write, two to the wrap and a period to the turn.
        assert levels(uno, pad, 3 + TOP + 2) == [0] * (3 + TOP + 1) + [1]


def test_leaving_the_pwm_modes_ends_the_buffering(uno):
    """A compare written in fast PWM and not yet loaded is the one that counts
    as soon as the mode is not PWM."""
    for pad in PADS:
        start(uno, pad, 14, SET, 200)
        run(uno, 5)
        write16(uno, pad.compare, 9)
        connect(uno, pad, SET, 0)
        assert levels(uno, pad, 10) == [0] * 5 + [1] * 5


def test_the_first_period_after_a_reset_starts_low(uno):
    """OC1x is zero at reset, and the turn that starts a period is one the count
    has to come round to, so a pad that is not inverted waits for it."""
    for pad in PADS:
        for mode, com, wanted in (
                (5, CLEAR, [0] * 256 + [1] * 51),
                (5, SET, [0] * 51 + [1] * 205 + [0] * 51),
                (1, CLEAR, [0] * 461 + [1] * 100),
                (1, SET, [0] * 51 + [1] * 410 + [0] * 100)):
            start(uno, pad, mode, com, 50, port=1)
            assert levels(uno, pad, len(wanted)) == wanted, (pad.label, mode, com)


def test_a_reset_puts_the_pads_low(uno):
    for pad in PADS:
        held_at(uno, pad, 1, 0, SET, 128)
        start(uno, pad, 0, SET, 128, clock=0, port=1)
        assert read_pad(uno, pad.label) == 0


def test_configure_takes_the_pads_from_the_timer(uno):
    uno.configure(uno.program_words, uno.data_bytes)
    uno.map_port(pin=board.PINB, direction=board.DDRB, output=board.PORTB)
    uno.write_data(board.TCCR1A, CLEAR << PIN_9.com_shift | CLEAR << PIN_10.com_shift)
    for register in (board.DDRB, board.PORTB):
        uno.write_data(register, 0b110)
    assert uno.read_data(board.PINB) == 0b110, "plain bytes and a plain port again"
