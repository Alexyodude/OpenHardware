# OpenHardware — a compiled sketch's `tone()`, heard on the simulated Uno.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-436's Done-when. Skips without the AVR toolchain and the Arduino core, for
# the reason `test_arduino_sketch.py` gives; `test_timer2.py` holds the rules
# underneath and never skips.
#
# ## The period is `Tone.cpp`'s arithmetic and not the request
#
# The library takes the first prescaler where
# `F_CPU / frequency / 2 / prescaler - 1` fits in OCR2A, and drops what the
# divisions leave over. So 440 Hz is 142 ticks of 128 clocks, 18,176 to the
# half period where 440 Hz exactly would be 18,181.8. The part is off by the
# same amount, so the test asks for that number, and separately that it is
# close to the note.
#
# ## The first interval is short
#
# `tone()` sets OCF2A's enable without clearing the flag, which has been up
# since Arduino's `init()` started the timer. The first toggle is therefore at
# once and the second at the next match, so timing starts at the second.

import pathlib

import pytest

from tests.avr.test_arduino_sketch import (
    BOARD, INSTRUCTIONS_PER_MICROSECOND, compile_sketch)
from webui import api
from webui.boards import atmega328p

TONE = pathlib.Path(__file__).resolve().parent / "arduino" / "tone.cpp"

#: `tone.cpp`'s table: frequency, milliseconds, and the prescaler and OCR2A
#: that `Tone.cpp` works out for it. None is above 32,767 Hz, where the
#: library's `2 * frequency` overflows sixteen bits and a note stops early.
NOTES = ((32000, 5, 1, 249), (1000, 10, 32, 249), (440, 50, 128, 141),
         (31, 50, 1024, 251))

F_CPU = INSTRUCTIONS_PER_MICROSECOND * 1_000_000
MILLISECOND = INSTRUCTIONS_PER_MICROSECOND * 1000

#: How often the pin is looked at.
SAMPLE_EVERY = 16

#: How far an edge may sit from its place: a sample, and the wait while timer
#: 0's handler or `micros()` has interrupts off.
JITTER = 150

#: Longer than any half period in the table and shorter than any rest.
REST = 19 * MILLISECOND


@pytest.fixture(scope="module")
def notes() -> list[list[int]]:
    """The time of every edge on pin 8, one list to a note, in instructions."""
    image, _ = compile_sketch(TONE, ("Tone.cpp",))
    letter, bit = atmega328p.HEADER["8"]
    pin = atmega328p.PORTS[letter][0]
    length = sum(ms + 20 for _, ms, _, _ in NOTES) + 10 + 30
    edges: list[tuple[int, int]] = []
    last = 0
    with api.load_firmware(BOARD, image, base=0) as session:
        for now in range(0, length * MILLISECOND, SAMPLE_EVERY):
            level = session.cpu.read_data(pin) >> bit & 1
            if level != last:
                edges.append((now, level))
                last = level
            for _ in range(SAMPLE_EVERY):
                session.step()
    assert edges, "tone() never moved the pin"
    assert last == 0, "the pin was left high after the last note"

    found = [[edges[0][0]]]
    for (before, level), (now, _) in zip(edges, edges[1:]):
        if now - before > REST:
            assert level == 0, "a note ended high"
            found.append([])
        found[-1].append(now)
    return found


def test_each_note_toggles_at_the_frequency_asked_for(notes):
    for (frequency, _, prescaler, ocr2a), edges in zip(NOTES, notes, strict=False):
        half = prescaler * (ocr2a + 1)
        assert abs(half - F_CPU / frequency / 2) < half / 100
        assert 0 < edges[1] - edges[0] <= half + JITTER
        for number, edge in enumerate(edges[1:]):
            assert abs(edge - edges[1] - number * half) <= JITTER, (
                f"{frequency} Hz, edge {number + 1}")


def test_each_note_stops_after_its_duration(notes):
    """31 Hz for 50 ms is three toggles, which leave the pin high. The library
    drives it low at the match after, one edge more."""
    assert len(notes) == len(NOTES) + 1
    for (frequency, ms, _, _), edges in zip(NOTES, notes, strict=False):
        toggles = 2 * frequency * ms // 1000
        assert len(edges) == toggles + toggles % 2, frequency


def test_a_note_with_no_duration_plays_until_notone(notes):
    """Ten milliseconds of 1000 Hz is twenty edges, one either way for where
    `noTone()` falls."""
    assert 19 <= len(notes[-1]) <= 22
    assert abs(notes[-1][-1] - notes[-1][0] - 10 * MILLISECOND) < MILLISECOND


def test_delay_keeps_its_time_while_a_note_plays(notes):
    """`delay()` counts timer 0's interrupts, so a note that starved them would
    put the next one late: a single lost interrupt is 1.024 ms. The half
    millisecond allowed is `tone()`'s own divisions before a note starts."""
    for (frequency, ms, _, _), edges, after in zip(
            NOTES, notes, notes[1:], strict=False):
        asked = (ms + 20) * MILLISECOND
        assert abs(after[0] - edges[0] - asked) < MILLISECOND // 2, frequency
