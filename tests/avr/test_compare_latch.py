# OpenHardware — the compare outputs that hold their level (OH-470).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# Each compare unit of timers 0 and 2 keeps its pad's level in a bit the
# datasheet calls OCnx. A match, a turn of a PWM mode or a FOCnx strobe moves
# it, and a program's other writes do not. `test_compare_output.py` has the
# steady waveforms; this file has what a level worked out from the count cannot
# show.

import importlib.util
import pathlib

import pytest

from webui.boards import atmega328p as board

_spec = importlib.util.spec_from_file_location(
    "compare_output_helpers",
    pathlib.Path(__file__).resolve().parent / "test_compare_output.py")
pwm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pwm)

from_a = [pad for pad in pwm.PADS if pad.compare == pad.compare_a]
from_b = [pad for pad in pwm.PADS if pad.compare != pad.compare_a]
TOGGLE, CLEAR, SET = 1, pwm.CLEAR, pwm.SET
FLAGS = {board.TCNT0: board.TIFR0, board.TCNT2: board.TIFR2}


@pytest.fixture
def uno(cpu):
    board.install(cpu)
    return cpu


def connect(cpu, pad, com, mode) -> None:
    cpu.write_data(pad.control_a, com << pad.com_shift | mode[0])


def strobe(cpu, pad, mode, clock=pwm.EVERY_INSTRUCTION) -> None:
    """FOCnA is bit 7 of TCCRnB and FOCnB bit 6."""
    force = 1 << 7 if pad.compare == pad.compare_a else 1 << 6
    cpu.write_data(pad.control_b, force | mode[1] | clock)


def held_at(cpu, pad, level, mode, **setup) -> None:
    """`start` with the pad put at `level` by a strobe, its port the other way,
    and nothing connected yet."""
    pwm.start(cpu, pad, pwm.NORMAL, SET if level else CLEAR,
              port=1 - level, clock=0, **setup)
    strobe(cpu, pad, pwm.NORMAL, clock=0)
    assert pwm.read_pad(cpu, pad.label) == level
    connect(cpu, pad, 0, mode)
    cpu.write_data(pad.control_b, mode[1] | pwm.EVERY_INSTRUCTION)


def test_a_toggled_pad_is_a_square_wave_in_clear_on_compare(uno):
    """Half a period is OCRnA + 1 counts, and a B pad's edges fall where OCRnB
    puts them."""
    for pad in pwm.PADS:
        for top in (0, 1, 9, 255):
            for compare in {top} if pad in from_a else {0, top // 2, top}:
                for port in (0, 1):
                    pwm.start(uno, pad, pwm.CTC, TOGGLE, compare, top=top,
                              port=port)
                    wanted = [(step + top - compare) // (top + 1) & 1
                              for step in range(4 * (top + 1))]
                    assert pwm.levels(uno, pad, len(wanted)) == wanted, (
                        pad.label, top, compare, port)


def test_a_compare_past_the_top_toggles_nothing(uno):
    for pad in from_b:
        pwm.start(uno, pad, pwm.CTC, TOGGLE, 10, top=9, port=1)
        assert pwm.levels(uno, pad, 60) == [0] * 60


def test_outside_pwm_a_pad_is_cleared_or_set_at_the_first_match(uno):
    """And stays there: neither the next match nor the wrap moves it."""
    for pad in pwm.PADS:
        for mode in (pwm.NORMAL, pwm.CTC):
            for com, level in ((CLEAR, 0), (SET, 1)):
                held_at(uno, pad, 1 - level, mode, compare=9, top=9)
                connect(uno, pad, com, mode)
                wanted = [1 - level] * 10 + [level] * 600
                assert pwm.levels(uno, pad, 610) == wanted, (pad.label, mode, com)


def test_the_a_pads_toggle_in_the_pwm_modes_that_turn_at_the_a_register(uno):
    """Fast PWM to OCRnA matches every OCRnA + 1 counts, and phase correct
    every 2 * OCRnA, at the top."""
    for pad in from_a:
        for top in (1, 9, 255):
            for port in (0, 1):
                for mode, half in ((pwm.FAST_TO_OCRA, top + 1),
                                   (pwm.PHASE_CORRECT_TO_OCRA, 2 * top)):
                    pwm.start(uno, pad, mode, TOGGLE, top, port=port)
                    wanted = [(step + half - top - 1) // half & 1
                              for step in range(4 * half)]
                    assert pwm.levels(uno, pad, len(wanted)) == wanted, (
                        pad.label, mode, top)


def test_a_strobe_is_a_match_on_the_pad_and_on_nothing_else(uno):
    for pad in pwm.PADS:
        for mode in (pwm.NORMAL, pwm.CTC):
            for com, after in ((TOGGLE, [1, 0]), (SET, [1, 1]), (CLEAR, [0, 0])):
                pwm.start(uno, pad, mode, com, 0, port=0, clock=0)
                uno.write_data(pad.counter, 7)
                for level in after:
                    strobe(uno, pad, mode, clock=0)
                    assert pwm.read_pad(uno, pad.label) == level, (pad.label, com)
                assert uno.read_data(pad.counter) == 7
                assert uno.read_data(FLAGS[pad.counter]) == 0
                assert uno.read_data(pad.control_b) == mode[1]


def test_a_strobe_moves_its_own_unit_only(uno):
    for pad, other in (pwm.PADS[:2], pwm.PADS[1::-1], pwm.PADS[2:],
                       pwm.PADS[:1:-1]):
        pwm.start(uno, pad, pwm.NORMAL, SET, clock=0)
        port, bit = board.HEADER[other.label]
        uno.write_data(board.PORTS[port][1],
                       uno.read_data(board.PORTS[port][1]) | 1 << bit)
        uno.write_data(pad.control_a, SET << 6 | SET << 4)
        strobe(uno, pad, pwm.NORMAL, clock=0)
        assert pwm.read_pad(uno, pad.label) == 1
        assert pwm.read_pad(uno, other.label) == 0


def test_a_strobe_in_a_pwm_mode_does_nothing(uno):
    for pad in pwm.PADS:
        for mode in (pwm.FAST, pwm.PHASE_CORRECT, pwm.FAST_TO_OCRA,
                     pwm.PHASE_CORRECT_TO_OCRA):
            pwm.start(uno, pad, mode, SET, 100, top=200, clock=0)
            strobe(uno, pad, mode, clock=0)
            assert pwm.read_pad(uno, pad.label) == 0, (pad.label, mode)


def test_a_write_between_matches_leaves_the_pad_alone(uno):
    """A pad set at count 9 of a period in clear-on-compare, then each write
    that would have moved a level worked out from the count."""
    for pad in pwm.PADS:
        for address, value in ((pad.compare, 200), (pad.compare, 3), (pad.compare, 1),
                               (pad.counter, 0), (pad.counter, 100),
                               (pad.control_b, pwm.EVERY_INSTRUCTION | 1 << 3)):
            pwm.start(uno, pad, pwm.CTC, TOGGLE, 9, top=9)
            pwm.run(uno, 12)
            assert pwm.read_pad(uno, pad.label) == 1
            uno.write_data(address, value)
            assert pwm.read_pad(uno, pad.label) == 1, (pad.label, address, value)
        for mode in (pwm.NORMAL, pwm.FAST, pwm.PHASE_CORRECT):
            pwm.start(uno, pad, pwm.CTC, TOGGLE, 9, top=9)
            pwm.run(uno, 12)
            connect(uno, pad, CLEAR, mode)
            assert pwm.read_pad(uno, pad.label) == 1, (pad.label, mode)


def test_a_match_that_a_write_of_the_count_hides_does_not_move_the_pad(uno):
    for pad in pwm.PADS:
        pwm.start(uno, pad, pwm.NORMAL, SET, 9)
        uno.write_data(pad.counter, 9)
        assert pwm.levels(uno, pad, 20) == [0] * 20
        uno.write_data(pad.counter, 8)
        assert pwm.levels(uno, pad, 4) == [0, 0, 1, 1]


def test_a_new_duty_cycle_starts_with_a_fast_pwm_period(uno):
    """Lowered past the count, where a compare that took effect at once would
    be missed and leave the pad high for the rest of the period, and raised
    after the match."""
    for pad in pwm.PADS:
        for old, new, when in ((200, 50, 100), (50, 200, 100), (255, 0, 7)):
            pwm.start(uno, pad, pwm.FAST, CLEAR, old)
            pwm.run(uno, 256 + when)
            uno.write_data(pad.compare, new)
            wanted = [int(count <= old) for count in range(when, 256)]
            wanted += [int(count <= new) for count in range(256)]
            assert pwm.levels(uno, pad, len(wanted)) == wanted, (
                pad.label, old, new)


def test_a_new_duty_cycle_starts_at_the_top_of_a_phase_correct_period(uno):
    """The way up is the old compare's and the way down the new one's. From
    255 to less the pad falls at the top with no match, as the datasheet's
    note on symmetry about the bottom says."""
    for pad in pwm.PADS:
        for old, new, when in ((200, 50, 100), (50, 200, 100), (255, 50, 7),
                               (50, 255, 7), (50, 0, 7)):
            pwm.start(uno, pad, pwm.PHASE_CORRECT, CLEAR, old)
            pwm.run(uno, 510 + when)
            uno.write_data(pad.compare, new)
            wanted = [int(count <= old) for count in range(when, 256)]
            wanted += [int(count < new) for count in range(254, 0, -1)]
            wanted += [int(0 < new and count <= new) for count in range(256)]
            assert pwm.levels(uno, pad, len(wanted)) == wanted, (
                pad.label, old, new)


def test_phase_correct_started_past_its_compare_comes_right_at_the_top(uno):
    """The match on the way up is missed, so the pad is high until the top
    puts it low."""
    for pad in pwm.PADS:
        held_at(uno, pad, 1, pwm.PHASE_CORRECT, compare=50)
        connect(uno, pad, CLEAR, pwm.PHASE_CORRECT)
        uno.write_data(pad.counter, 250)
        assert pwm.levels(uno, pad, 10) == [1] * 6 + [0] * 4


def test_a_top_of_zero_holds_a_phase_correct_pad(uno):
    """The count stands at 0. A compare of 0 is low and any other is high."""
    for pad in pwm.PADS:
        for compare in {0} if pad in from_a else {0, 5}:
            pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, CLEAR, compare, top=0)
            pwm.run(uno, 2)
            assert pwm.levels(uno, pad, 20) == [int(compare > 0)] * 20


def test_leaving_the_pwm_modes_ends_the_buffering(uno):
    """A compare written in fast PWM and not yet loaded is the one that counts
    as soon as the mode is not PWM."""
    for pad in pwm.PADS:
        pwm.start(uno, pad, pwm.FAST, SET, 200)
        pwm.run(uno, 5)
        uno.write_data(pad.compare, 9)
        connect(uno, pad, SET, pwm.NORMAL)
        assert pwm.levels(uno, pad, 10) == [0] * 5 + [1] * 5


def test_the_first_period_after_a_reset_starts_low(uno):
    """OCnx is zero at reset and the bottom of fast PWM is a turn the count has
    to come round to, so a pad that is not inverted waits a period."""
    for pad in pwm.PADS:
        for mode, com, wanted in (
                (pwm.FAST, CLEAR, [0] * 256 + [1] * 51),
                (pwm.FAST, SET, [0] * 51 + [1] * 205 + [0] * 51),
                (pwm.PHASE_CORRECT, CLEAR, [0] * 461 + [1] * 100),
                (pwm.PHASE_CORRECT, SET, [0] * 51 + [1] * 410 + [0] * 100)):
            pwm.start(uno, pad, mode, com, 50, port=1)
            assert pwm.levels(uno, pad, len(wanted)) == wanted, (
                pad.label, mode, com)


def test_a_buffered_register_reads_back_what_was_written(uno):
    for pad in pwm.PADS:
        pwm.start(uno, pad, pwm.FAST, CLEAR, 200)
        pwm.run(uno, 100)
        uno.write_data(pad.compare, 50)
        assert uno.read_data(pad.compare) == 50


def test_a_new_top_starts_with_a_period_and_a_zero_one_can_be_left(uno):
    """The active OCRnA is the TOP that counts, and not the one written."""
    for pad in from_a:
        pwm.start(uno, pad, pwm.FAST_TO_OCRA, 0, 100)
        pwm.run(uno, 10)
        uno.write_data(pad.compare_a, 5)
        pwm.run(uno, 90)
        assert uno.read_data(pad.counter) == 100
        pwm.run(uno, 1 + 6)
        assert uno.read_data(pad.counter) == 0

        pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, 0, 0)
        pwm.run(uno, 5)
        assert uno.read_data(pad.counter) == 0
        uno.write_data(pad.compare_a, 3)
        pwm.run(uno, 1 + 3)
        assert uno.read_data(pad.counter) == 3


def test_a_top_that_shrinks_puts_the_pad_low_until_the_new_match(uno):
    """Phase correct to 100, then to 50. The turn at 100 is above the new
    compare, so the pad falls there and rises on the way down at 50."""
    for pad in from_a:
        pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, CLEAR, 100)
        pwm.run(uno, 200)
        uno.write_data(pad.compare_a, 50)
        wanted = [1] * 101 + [0] * 50 + [1] * 200
        assert pwm.levels(uno, pad, len(wanted)) == wanted


def test_a_write_while_the_count_falls_to_a_smaller_top_waits_for_it(uno):
    """The count turned at 100, and OCRnB written at 80 is not loaded until
    the new top, 50. Nor does the pad move when the pair is inverted there."""
    for pad in from_b:
        for com, held in ((CLEAR, 0), (SET, 1)):
            pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, com, 20, top=100)
            pwm.run(uno, 200)
            uno.write_data(pad.compare_a, 50)
            pwm.run(uno, 100 + 20)
            assert uno.read_data(pad.counter) == 80
            uno.write_data(pad.compare, 90)
            assert pwm.levels(uno, pad, 31) == [held] * 31
            assert pwm.levels(uno, pad, 100) == [1 - held] * 100

            pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, com, 20, top=100)
            pwm.run(uno, 200)
            uno.write_data(pad.compare_a, 50)
            pwm.run(uno, 100 + 20)
            connect(uno, pad, CLEAR + SET - com, pwm.PHASE_CORRECT_TO_OCRA)
            assert pwm.levels(uno, pad, 30) == [held] * 30


def test_a_write_of_the_count_does_not_hide_a_turn(uno):
    """Only a match is hidden. A count written to 0xFF still ends the period,
    and one written to zero does not start it."""
    for pad in pwm.PADS:
        pwm.start(uno, pad, pwm.FAST, CLEAR, 50)
        pwm.run(uno, 256 + 100)
        uno.write_data(pad.counter, 0)
        assert pwm.levels(uno, pad, 20) == [0] * 20
        uno.write_data(pad.counter, 255)
        assert pwm.levels(uno, pad, 3) == [0, 1, 1]


def test_a_strobe_sets_up_a_pad_that_is_still_an_input(uno):
    """How the datasheet says to give a pad its first level. COM 0 ignores the
    strobe, and one write can strobe both units."""
    for pad, other in (pwm.PADS[:2], pwm.PADS[2:]):
        pwm.start(uno, pad, pwm.NORMAL, SET, clock=0, output=False)
        uno.write_data(pad.control_a, 0)
        uno.write_data(pad.control_b, 0b11 << 6)
        uno.write_data(pad.control_a, SET << 6 | SET << 4)
        for unit in (pad, other):
            port, bit = board.HEADER[unit.label]
            uno.write_data(board.PORTS[port][1], 1 << bit)
            assert pwm.read_pad(uno, unit.label) == 0, "strobed at COM 0"
            uno.write_data(board.PORTS[port][1], 0)
        uno.write_data(pad.control_b, 0b11 << 6)
        for unit in (pad, other):
            port, bit = board.HEADER[unit.label]
            uno.write_data(board.PORTS[port][1], 1 << bit)
            assert pwm.read_pad(uno, unit.label) == 1


def test_a_reset_puts_the_pads_low(uno):
    for pad in pwm.PADS:
        held_at(uno, pad, 1, pwm.NORMAL)
        pwm.start(uno, pad, pwm.NORMAL, SET, clock=0, port=1)
        assert pwm.read_pad(uno, pad.label) == 0


def test_a_timer_mapped_while_it_runs_takes_the_compares_it_finds(cpu, monkeypatch):
    maps = {}
    map_compare_timer = cpu.map_compare_timer

    def record(**registers):
        maps[registers["counter"]] = registers
        map_compare_timer(**registers)

    monkeypatch.setattr(cpu, "map_compare_timer", record)
    board.install(cpu)
    for pad in pwm.PADS:
        pwm.start(cpu, pad, pwm.NORMAL, SET, 9)
        map_compare_timer(**maps[pad.counter])
        assert pwm.levels(cpu, pad, 12) == [0] * 10 + [1] * 2
