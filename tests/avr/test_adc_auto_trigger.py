# OpenHardware — the ADC that starts itself, OH-456.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ADATE hands the start of a conversion to whatever ADTS2:0 picks: the end of
# the last one, which is free running, or the rise of a timer's flag or INT0's.
# The conversion itself is `test_adc.py`'s.
#
# Section and table numbers are the ATmega328P datasheet's, 7810D.

import pytest

from core.avr import abi
from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch
from tests.avr.test_arduino_sketch import HERE as SKETCHES
from webui import api
from webui.boards import atmega328p as board

ADCSRA, ADCSRB, ADMUX = board.ADCSRA, board.ADCSRB, board.ADMUX
ADEN, ADSC, ADATE, ADIF, ADIE = 0x80, 0x40, 0x20, 0x10, 0x08
ARMED = ADEN | ADATE
AVCC = 0x40
CODES = {AVCC | 3: 0x2A5, AVCC | 4: 0x3FF}

#: Table 23-6.
COMPARATOR, INT0, COMPARE_0A, OVERFLOW_0 = 1, 2, 3, 4
COMPARE_1B, OVERFLOW_1, CAPTURE_1 = 5, 6, 7

SPIN, SLEEP, RETI, OUT_TIFR1_R16 = 0xCFFF, 0x9588, 0x9518, 0xBB06
SBI_PORTD_2, SBI_DDRD_2 = 0x9A5A, 0x9A52
LOW_LEVEL, ANY_EDGE, FALLING, RISING = 0, 1, 2, 3
SMCR, SREG = 0x53, 0x5F
POWER_DOWN = 0b010 << 1
WDE, WDCE, WDIE = 0x08, 0x10, 0x40
HOME = 0x100

#: ADPS at 0 divides by two, so an ADC clock is two steps.
FIRST, NORMAL, TRIGGERED = 50, 26, 27


@pytest.fixture
def adc(cpu):
    """An ADC and no timer, spinning on one word."""
    cpu.map_adc(data=board.ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
    cpu.hold_adc(CODES)
    return spinning(cpu)


@pytest.fixture
def uno(cpu):
    """The board, with its timers still and the ADC past its first conversion."""
    board.install(cpu)
    return warmed_up(cpu)


def warmed_up(cpu):
    cpu.hold_adc(CODES)
    spinning(cpu)
    cpu.write_data(ADCSRA, ADEN | ADSC)
    run(cpu, FIRST)
    cpu.write_data(ADCSRA, ADEN | ADIF)
    return cpu


def spinning(cpu):
    cpu.write_program(HOME, SPIN)
    cpu.pc = HOME
    cpu.write_data(ADMUX, AVCC | 3)
    return cpu


def run(cpu, steps: int) -> None:
    for _ in range(steps):
        cpu.step()


def converting(cpu) -> bool:
    return bool(cpu.read_data(ADCSRA) & ADSC)


def result(cpu) -> int:
    return cpu.read_data(board.ADCL) | cpu.read_data(board.ADCL + 1) << 8


def ends(cpu, steps: int) -> list[int]:
    """The steps on which ADIF went up, clearing it each time."""
    seen = []
    for step in range(1, steps + 1):
        cpu.step()
        control = cpu.read_data(ADCSRA)
        if control & ADIF:
            seen.append(step)
            cpu.write_data(ADCSRA, control)
    return seen


def overflow_in(cpu, clocks: int) -> None:
    """Timer 1 in normal mode, TOV1 going up on the `clocks`th step from here."""
    cpu.write_data(board.TCCR1A, 0)
    cpu.write_data(board.TCCR1B, 0)
    # The clock a write to the count lands on is lost to it.
    count = 0x10000 - (clocks - 1)
    cpu.write_data(board.TCNT1 + 1, count >> 8 & 0xFF)
    cpu.write_data(board.TCNT1, count & 0xFF)
    cpu.write_data(board.TCCR1B, 1)


# --- free running -----------------------------------------------------------


def test_one_start_converts_every_13_adc_clocks_for_ever(adc):
    adc.write_data(ADCSRA, ARMED | ADSC)
    assert ends(adc, FIRST + 4 * NORMAL) == [FIRST + n * NORMAL for n in range(5)]
    assert converting(adc), "and ADSC stays high"


def test_free_running_goes_on_whether_or_not_adif_is_cleared(adc):
    """Section 23.3. ADIF is left up, and each result is the next channel's."""
    adc.write_data(ADCSRA, ARMED | ADSC)
    run(adc, FIRST)
    adc.write_data(ADMUX, AVCC | 4)
    run(adc, NORMAL)
    assert result(adc) == 0x2A5, "the one running when ADMUX changed"
    run(adc, NORMAL - 1)
    assert result(adc) == 0x2A5
    run(adc, 1)
    assert result(adc) == 0x3FF
    assert adc.read_data(ADCSRA) == ARMED | ADSC | ADIF


def test_free_running_needs_a_first_start(adc):
    adc.write_data(ADCSRA, ARMED)
    assert ends(adc, 200) == []
    assert not converting(adc)


def test_clearing_adate_lets_the_last_conversion_finish(adc):
    adc.write_data(ADCSRA, ARMED | ADSC)
    run(adc, FIRST + 5)
    adc.write_data(ADCSRA, ADEN | ADIF)
    assert ends(adc, 200) == [NORMAL - 5]
    assert not converting(adc)


def test_clearing_aden_stops_it_at_once(adc):
    adc.write_data(ADCSRA, ARMED | ADSC)
    run(adc, FIRST + 5)
    adc.write_data(ADCSRA, ADATE | ADIF)
    assert ends(adc, 200) == []
    assert adc.read_data(ADCSRA) == ADATE


def test_a_start_that_nobody_can_answer_stops_the_machine(adc):
    """No store asked for it, so the step after it is what is refused."""
    adc.write_data(ADCSRA, ARMED | ADSC)
    run(adc, 5)
    adc.write_data(ADMUX, AVCC | 5)
    run(adc, FIRST - 5)
    assert result(adc) == 0x2A5, "the one before it is not lost"
    for _ in range(2):
        before = adc.executed()
        with pytest.raises(abi.MemoryFault, match="channel 5"):
            adc.step()
        assert (adc.pc, adc.executed()) == (HOME, before)
    adc.write_data(ADMUX, AVCC | 4)
    run(adc, NORMAL)
    assert result(adc) == 0x3FF, "a selection with an answer ends the wait"
    adc.write_data(ADMUX, AVCC | 5)
    run(adc, NORMAL)
    with pytest.raises(abi.MemoryFault, match="channel 5"):
        adc.step()
    adc.hold_adc({**CODES, AVCC | 5: 0x111})
    run(adc, NORMAL)
    assert result(adc) == 0x111, "and so does an answer for this one"


def test_a_start_that_waits_is_refused_ahead_of_an_interrupt(adc):
    """The conversion that ended has ADIF up, and its handler does not run."""
    adc.write_data(SREG, 0x80)
    adc.write_data(ADCSRA, ARMED | ADIE | ADSC)
    adc.write_data(ADMUX, AVCC | 5)
    run(adc, FIRST)
    with pytest.raises(abi.MemoryFault, match="channel 5"):
        adc.step()
    assert adc.pc == HOME and adc.read_data(ADCSRA) & ADIF


def test_a_start_that_waits_is_forgotten_with_the_run_that_asked(adc):
    def wait():
        adc.write_data(ADMUX, AVCC | 3)
        adc.write_data(ADCSRA, ARMED | ADSC)
        adc.write_data(ADMUX, AVCC | 5)
        run(adc, FIRST)

    wait()
    adc.write_data(ADCSRA, 0)
    run(adc, 1)
    wait()
    adc.map_adc(data=board.ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
    run(adc, 1)
    adc.hold_adc(CODES)
    wait()
    adc.reset()
    spinning(adc)
    run(adc, 1)
    assert adc.read_data(ADCSRA) == 0


# --- the timers' flags ------------------------------------------------------


def test_each_timer_flag_starts_one_conversion_when_it_rises(uno):
    """Tables 23-1 and 23-6: 13.5 ADC clocks, whoever pulled the trigger."""
    # ICR1 takes a store, and raises its flag, only in a mode it is the top of.
    topped_by_icr1 = 3 << board.WGM12
    for source, flag, mode in ((COMPARE_1B, board.OCF1B, 0),
                               (OVERFLOW_1, board.TOV1, 0),
                               (CAPTURE_1, board.ICF1, topped_by_icr1)):
        uno.write_data(board.TCCR1B, mode)
        uno.write_data(ADCSRA, 0)
        uno.write_data(ADCSRA, ADEN | ADSC)
        run(uno, FIRST)
        uno.write_data(ADCSRB, source)
        uno.write_data(ADCSRA, ARMED | ADIF)
        for register, value in ((board.OCR1B, 20), (board.ICR1, 30),
                                (board.OCR1A, 0x8000),
                                (board.TCNT1, 0xFFF0 if source == OVERFLOW_1 else 0)):
            uno.write_data(register + 1, value >> 8)
            uno.write_data(register, value & 0xFF)
        uno.write_data(board.TIFR1, 0xFF)
        uno.write_data(board.TCCR1B, mode | 1)
        for _ in range(100):
            assert not converting(uno)
            uno.step()
            if uno.read_data(board.TIFR1) & 1 << flag:
                break
        else:
            raise AssertionError(f"source {source} never rose")
        assert converting(uno), source
        assert ends(uno, 200) == [TRIGGERED], (source, "and the flag stays up")


def test_timer_0_starts_one_on_compare_match_a_and_on_overflow(uno):
    """And not on compare match B, or on timer 2, whose flags are beside it."""
    for source, clocks in ((COMPARE_0A, 21), (OVERFLOW_0, 256)):
        uno.write_data(board.TCCR0B, 0)
        uno.write_data(board.TCCR2B, 0)
        for counter, compare_a, compare_b, flag in (
                (board.TCNT2, board.OCR2A, board.OCR2B, board.TIFR2),
                (board.TCNT0, board.OCR0A, board.OCR0B, board.TIFR0)):
            uno.write_data(compare_a, 20)
            uno.write_data(compare_b, 10)
            uno.write_data(counter, 0)
            uno.write_data(flag, 0xFF)
        # Timer 2 gets there first, by starting further on.
        uno.write_data(board.TCNT2, 15 if source == COMPARE_0A else 250)
        uno.write_data(ADCSRB, source)
        uno.write_data(ADCSRA, ARMED | ADIF)
        uno.write_data(board.TCCR2B, 1)
        uno.write_data(board.TCCR0B, 1)
        # The clock a write to the count lands on takes the match away, and
        # still counts.
        run(uno, clocks - 1)
        assert not converting(uno), source
        run(uno, 1)
        assert converting(uno), source
        assert ends(uno, 200) == [TRIGGERED], source


def test_a_flag_must_be_cleared_before_it_triggers_again(uno):
    uno.write_data(ADCSRB, OVERFLOW_1)
    uno.write_data(ADCSRA, ARMED)
    overflow_in(uno, 5)
    run(uno, 5)
    assert converting(uno)
    assert ends(uno, 100) == [TRIGGERED]
    overflow_in(uno, 5)
    assert ends(uno, 100) == []
    uno.write_data(board.TIFR1, 1 << board.TOV1)
    overflow_in(uno, 5)
    assert ends(uno, 100) == [5 + TRIGGERED]


def test_an_edge_during_a_conversion_is_ignored(uno):
    uno.write_data(ADCSRB, OVERFLOW_1)
    uno.write_data(ADCSRA, ARMED | ADSC)
    overflow_in(uno, 5)
    assert ends(uno, 100) == [NORMAL], "ADSC still starts one, of 13 clocks"
    assert uno.read_data(board.TIFR1) & 1 << board.TOV1


def test_only_the_flag_that_rose_counts(uno):
    """TOV1 is up already when OCF1B, beside it in TIFR1, goes up."""
    uno.write_data(board.OCR1B + 1, 0xFF)
    uno.write_data(board.OCR1B, 0xFF)
    uno.write_data(ADCSRB, OVERFLOW_1)
    overflow_in(uno, 5)
    run(uno, 5)
    uno.write_data(ADCSRA, ARMED)
    uno.write_data(board.TIFR1, 0xFF & ~(1 << board.TOV1))
    uno.write_data(board.TCNT1 + 1, 0xFF)
    uno.write_data(board.TCNT1, 0xFD)
    run(uno, 10)
    assert uno.read_data(board.TIFR1) & 1 << board.OCF1B
    assert not converting(uno)


def test_an_edge_on_the_clock_a_conversion_ends_starts_the_next(uno):
    """That conversion is over, so nothing ignores the edge."""
    uno.write_data(ADCSRB, OVERFLOW_1)
    overflow_in(uno, NORMAL)
    uno.write_data(ADCSRA, ARMED | ADSC)
    assert ends(uno, 100) == [NORMAL, NORMAL + TRIGGERED]


def test_an_edge_counts_only_while_adate_and_aden_are_set(uno):
    """Figure 23-2 puts ADATE after the edge detector, so an edge it did not
    pass is gone."""
    uno.write_data(ADCSRB, OVERFLOW_1)
    for control in (ADEN, ADATE):
        uno.write_data(ADCSRA, control)
        uno.write_data(board.TIFR1, 0xFF)
        overflow_in(uno, 5)
        run(uno, 10)
        assert uno.read_data(board.TIFR1) & 1 << board.TOV1
        uno.write_data(ADCSRA, ARMED)
        assert ends(uno, 100) == [], control


def test_the_first_conversion_after_aden_takes_25_clocks_here_too(uno):
    uno.write_data(ADCSRA, 0)
    uno.write_data(ADCSRB, OVERFLOW_1)
    uno.write_data(ADCSRA, ARMED)
    overflow_in(uno, 5)
    assert ends(uno, 100) == [5 + FIRST]


def test_moving_to_a_source_that_is_up_is_an_edge(uno):
    """Section 23.9.4, and into free running it is not one."""
    overflow_in(uno, 5)
    run(uno, 10)
    uno.write_data(ADCSRB, COMPARE_1B)
    uno.write_data(board.TIFR1, 1 << board.OCF1B)
    uno.write_data(ADCSRA, ARMED)
    uno.write_data(ADCSRB, OVERFLOW_1)
    assert ends(uno, 100) == [TRIGGERED]

    uno.write_data(ADCSRB, OVERFLOW_1)
    assert not converting(uno), "up already"

    uno.write_data(board.TCCR1B, 0)
    uno.write_data(board.TIFR1, 0xFF)
    uno.write_data(ADCSRA, ADEN | ADSC)
    run(uno, NORMAL)
    uno.write_data(ADCSRA, ARMED)
    assert uno.read_data(ADCSRA) & ADIF
    uno.write_data(ADCSRB, 0)
    run(uno, 5)
    assert not converting(uno)

    # ADIF is free running's flag, so a move out of it with ADIF up is none.
    overflow_in(uno, 5)
    run(uno, 10)
    assert uno.read_data(board.TIFR1) & 1 << board.TOV1
    uno.write_data(ADCSRB, OVERFLOW_1)
    assert not converting(uno)


def test_a_move_during_a_conversion_does_not_restart_it(uno):
    overflow_in(uno, 5)
    run(uno, 10)
    uno.write_data(ADCSRB, COMPARE_1B)
    uno.write_data(board.TIFR1, 1 << board.OCF1B)
    uno.write_data(ADCSRA, ARMED | ADSC)
    run(uno, 5)
    uno.write_data(ADCSRB, OVERFLOW_1)
    assert ends(uno, 100) == [NORMAL - 5]


def test_a_move_with_the_adc_off_starts_nothing(uno):
    overflow_in(uno, 5)
    run(uno, 10)
    uno.write_data(ADCSRA, ADATE)
    uno.write_data(ADCSRB, OVERFLOW_1)
    assert uno.read_data(ADCSRA) == ADATE


def test_a_flag_cleared_on_the_clock_it_rises_still_triggers(uno):
    """The store takes it down before that clock puts it back up."""
    overflow_in(uno, 5)
    run(uno, 10)
    uno.write_data(ADCSRB, OVERFLOW_1)
    uno.write_data(ADCSRA, ARMED)
    uno.write_program(HOME - 1, OUT_TIFR1_R16)
    uno.write_data(16, 1 << board.TOV1)
    overflow_in(uno, 5)
    run(uno, 4)
    assert not converting(uno)
    uno.pc = HOME - 1
    run(uno, 1)
    assert uno.read_data(board.TIFR1) & 1 << board.TOV1
    assert converting(uno)


def test_a_move_whose_conversion_has_no_answer_is_refused(uno):
    overflow_in(uno, 5)
    run(uno, 10)
    uno.write_data(ADCSRA, ARMED)
    uno.write_data(ADMUX, AVCC | 5)
    with pytest.raises(abi.MemoryFault, match="channel 5"):
        uno.write_data(ADCSRB, OVERFLOW_1)
    assert uno.read_data(ADCSRB) == 0


# --- external interrupt 0 ---------------------------------------------------


def edge(cpu, level: int, pin_3: int = 0) -> None:
    board.drive_gpio(cpu, {board.HEADER["2"]: level, board.HEADER["3"]: pin_3})


def test_an_edge_on_pin_2_starts_a_conversion(uno):
    """By the mode in EICRA, and INT0 need not be enabled. INT1 and the pin
    change interrupts see the same port and start none."""
    uno.write_data(board.EICRA, FALLING | ANY_EDGE << 2)
    uno.write_data(board.PCMSK2, 0xFF)
    uno.write_data(ADCSRB, INT0)
    edge(uno, 1)
    uno.write_data(ADCSRA, ARMED)
    edge(uno, 1, pin_3=1)
    run(uno, 5)
    assert uno.read_data(board.EIFR) & 2 and uno.read_data(board.PCIFR) & 4
    assert not converting(uno)
    edge(uno, 0)
    assert ends(uno, 200) == [TRIGGERED]
    edge(uno, 1)
    edge(uno, 0)
    assert ends(uno, 200) == [], "INTF0 was never cleared"
    uno.write_data(board.EIFR, 1)
    edge(uno, 1)
    edge(uno, 0)
    assert ends(uno, 200) == [TRIGGERED]


def test_a_program_that_moves_pin_2_itself_starts_one(uno):
    uno.write_data(board.EICRA, RISING)
    uno.write_data(ADCSRB, INT0)
    uno.write_data(ADCSRA, ARMED)
    uno.write_program(HOME - 2, SBI_DDRD_2)
    uno.write_program(HOME - 1, SBI_PORTD_2)
    uno.pc = HOME - 2
    run(uno, 1)
    assert not converting(uno)
    run(uno, 1)
    assert converting(uno)
    assert ends(uno, 200) == [TRIGGERED - 1], "the store counts, as ADSC's does"


def test_a_low_level_on_pin_2_starts_none(uno):
    """INTF0 reads zero in that mode, so there is no flag to rise."""
    uno.write_data(board.EICRA, LOW_LEVEL)
    uno.write_data(ADCSRB, INT0)
    edge(uno, 1)
    uno.write_data(ADCSRA, ARMED)
    edge(uno, 0)
    assert ends(uno, 200) == []


def test_an_edge_with_no_answer_for_the_channel_stops_the_next_step(uno):
    uno.write_data(board.EICRA, RISING)
    uno.write_data(ADCSRB, INT0)
    uno.write_data(ADMUX, AVCC | 5)
    uno.write_data(ADCSRA, ARMED)
    edge(uno, 1)
    with pytest.raises(abi.MemoryFault, match="channel 5"):
        uno.step()


def test_int0_and_timer_0_are_found_in_any_order(cpu, monkeypatch):
    """The board maps each ahead of the units like it. Here they come last."""
    calls = []
    with monkeypatch.context() as patch:
        for name in ("map_compare_timer", "map_external_interrupt", "map_pin_change"):
            patch.setattr(cpu, name, lambda name=name, **how: calls.append((name, how)))
        board.install(cpu)
    for name, how in reversed(calls):
        getattr(cpu, name)(**how)
    uno = warmed_up(cpu)
    uno.write_data(board.EICRA, RISING)
    uno.write_data(ADCSRB, INT0)
    uno.write_data(ADCSRA, ARMED)
    edge(uno, 1)
    assert ends(uno, 100) == [TRIGGERED]
    uno.write_data(ADCSRB, COMPARE_0A)
    uno.write_data(board.OCR0A, 5)
    uno.write_data(board.TCCR0B, 1)
    assert len(ends(uno, 100)) == 1


# --- asleep -----------------------------------------------------------------


def asleep_soon(cpu, control: int) -> None:
    """`sleep`, then the spin, with every interrupt the ADC's."""
    cpu.write_program(HOME - 1, SLEEP)
    cpu.write_program(board.ADC_VECTOR, RETI)
    cpu.pc = HOME - 1
    cpu.write_data(SMCR, 1)
    cpu.write_data(SREG, 0x80)
    cpu.write_data(ADCSRA, control)


def test_a_sleep_leaves_the_start_to_the_trigger(uno):
    """Section 23.6 has a sleep start one in single conversion mode only."""
    uno.write_data(ADCSRB, OVERFLOW_1)
    asleep_soon(uno, ARMED | ADIE)
    overflow_in(uno, 40)
    for _ in range(39):
        run(uno, 1)
        assert not converting(uno)
    run(uno, 1)
    assert converting(uno)
    run(uno, TRIGGERED)
    assert uno.pc == HOME, "asleep until it ends"
    run(uno, 1)
    assert uno.pc == board.ADC_VECTOR


def test_a_sleep_free_running_ends_with_each_conversion(adc):
    asleep_soon(adc, ARMED | ADIE | ADSC)
    run(adc, FIRST)
    assert adc.pc == HOME
    run(adc, 1)
    assert adc.pc == board.ADC_VECTOR


def test_a_sleep_lasts_until_pin_2_starts_a_conversion(uno):
    uno.write_data(board.EICRA, RISING)
    uno.write_data(ADCSRB, INT0)
    asleep_soon(uno, ARMED | ADIE)
    run(uno, 300)
    assert uno.pc == HOME and not converting(uno)
    edge(uno, 1)
    run(uno, TRIGGERED)
    assert uno.pc == HOME
    run(uno, 1)
    assert uno.pc == board.ADC_VECTOR


def test_a_power_down_puts_off_the_conversion_an_edge_asks_for(uno):
    """The converter's clock is stopped. The watchdog ends it here."""
    uno.write_program(board.WDT_VECTOR, SPIN)

    def powered_down(selection, watchdog):
        edge(uno, 0)
        uno.write_data(board.EIFR, 1)
        uno.write_data(board.EICRA, RISING)
        uno.write_data(ADCSRB, INT0)
        uno.write_data(ADMUX, selection)
        asleep_soon(uno, ARMED)
        uno.write_data(SMCR, POWER_DOWN | 1)
        uno.write_data(board.WDTCSR, WDCE | WDE)
        uno.write_data(board.WDTCSR, watchdog)
        run(uno, 5)
        edge(uno, 1)
        assert uno.read_data(board.EIFR) & 1
        for _ in range(board.WATCHDOG_INSTRUCTIONS):
            assert not converting(uno)
            uno.step()
            if uno.pc != HOME:
                return
        raise AssertionError("still asleep")

    powered_down(AVCC | 3, WDIE)
    assert uno.pc == board.WDT_VECTOR
    assert ends(uno, 100) == [TRIGGERED]
    powered_down(AVCC | 5, WDIE)
    with pytest.raises(abi.MemoryFault, match="channel 5"):
        uno.step()
    uno.write_data(ADCSRA, 0)
    powered_down(AVCC | 5, WDE)
    spinning(uno)
    assert ends(uno, 100) == [], "a watchdog reset forgets it"


def test_a_sleep_no_trigger_can_end_is_refused(uno):
    def refused(source, why):
        uno.write_data(ADCSRA, ADEN)
        uno.write_data(ADCSRB, source)
        asleep_soon(uno, ARMED | ADIE)
        with pytest.raises(abi.Unimplemented, match="0x9588"):
            uno.step()
        assert not converting(uno), why

    refused(0, "free running that nobody started")
    overflow_in(uno, 5)
    refused(CAPTURE_1, "ICR1 is not the top")
    uno.pc = HOME
    run(uno, 10)
    refused(OVERFLOW_1, "the flag is up, and nothing asleep clears it")
    uno.write_data(board.TCCR1B, 0)
    uno.write_data(board.TIFR1, 0xFF)
    refused(OVERFLOW_1, "timer 1 is stopped")
    refused(COMPARE_0A, "timer 0 is stopped")
    refused(INT0, "a low level sets no flag")


# --- what is refused --------------------------------------------------------


def test_the_analog_comparator_is_refused_by_name(uno):
    uno.write_data(ADCSRA, 0)
    uno.write_data(ADCSRB, COMPARATOR)
    with pytest.raises(abi.MemoryFault, match="analog comparator"):
        uno.write_data(ADCSRA, ARMED)
    assert uno.read_data(ADCSRA) == 0
    uno.write_data(ADCSRB, 0)
    uno.write_data(ADCSRA, ARMED)
    with pytest.raises(abi.MemoryFault, match="analog comparator"):
        uno.write_data(ADCSRB, COMPARATOR)
    assert uno.read_data(ADCSRB) == 0


def test_a_unit_that_is_not_there_is_no_source(adc):
    for source, name in ((INT0, "external interrupt 0"),
                         (COMPARE_0A, "timer 0's compare match A"),
                         (OVERFLOW_0, "timer 0's overflow"),
                         (COMPARE_1B, "timer 1's compare match B"),
                         (OVERFLOW_1, "timer 1's overflow"),
                         (CAPTURE_1, "timer 1's capture event")):
        adc.write_data(ADCSRB, source)
        with pytest.raises(abi.MemoryFault, match=name):
            adc.write_data(ADCSRA, ARMED)


def test_adcsrb_keeps_adts_and_acme_and_mapping_clears_it(adc):
    adc.write_data(ADCSRB, 0xFF)
    assert adc.read_data(ADCSRB) == 0x47
    adc.map_adc(data=board.ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
    assert adc.read_data(ADCSRB) == 0


# --- a sketch ---------------------------------------------------------------


def test_a_compiled_sketch_has_its_interrupt_run_every_13_adc_clocks():
    image, _ = compile_sketch(SKETCHES / "arduino" / "free_running.cpp", SERIAL_SOURCES)
    with api.load_firmware(BOARD, image, base=0) as session:
        cpu = session.cpu
        board.hold_volts(cpu, {board.HEADER["A0"]: 2.5})
        entries = []
        while len(entries) < 101:
            assert cpu.executed() < 400_000, f"{len(entries)} interrupts"
            session.step()
            if cpu.pc == board.ADC_VECTOR:
                entries.append(cpu.executed())
        period = 13 * 128
        # Timer 0's handler and the instruction under way hold an entry back a
        # little. Nothing makes one early, and the delays do not add up.
        for count, at in enumerate(entries):
            assert abs(at - entries[0] - count * period) < 100, count
        assert board.uart0_output(cpu) == b"512\r\n"
        assert cpu.read_data(board.PORTB) & 1 << 5, "pin 13"
