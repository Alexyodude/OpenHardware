# OpenHardware — a power-down sleep, which stops the timers until the watchdog.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-451. Every sleep mode but idle used to be refused, so the usual low-power
# sketch could not run. The last test compiles `arduino/power_down.cpp`; the
# rest run on the bare core with a short time-out and need no toolchain.

import pathlib
import re

import pytest

from core.avr import abi
from webui import api
from webui.boards import atmega328p as board

from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch

SKETCH = pathlib.Path(__file__).parent / "arduino" / "power_down.cpp"

WDIE, WDCE, WDE, WDRF = 0x40, 0x10, 0x08, 0x08
SREG, SREG_I = 0x5F, 0x80
SMCR, SLEEP_ENABLE = 0x53, 0x01
IDLE, POWER_DOWN = 0x00, 0x04

EEPE, EEMPE, EERIE = 0x02, 0x04, 0x08
ADEN, ADSC, ADIF, ADIE, AVCC = 0x80, 0x40, 0x10, 0x08, 0x40
INT0, PCINT2 = 1 * board.VECTOR_WORDS, 5 * board.VECTOR_WORDS
SEI, SLEEP, RETI, RJMP_SELF = 0x9478, 0x9588, 0x9518, 0xCFFF

#: The watchdog's time-out here: one overflow of timer 0 and some ticks more.
#: Not a whole number of ticks, so a prescaler that ran on through a power-down
#: is out of step after it.
TIMEOUT = 300 * board.INSTRUCTIONS_PER_TICK + 40


@pytest.fixture
def uno(cpu):
    """The Uno, about to run a `sleep` at 0x100, some way into a count."""
    board.install(cpu)
    cpu.map_watchdog(control=board.WDTCSR, status=board.MCUSR,
                     vector=board.WDT_VECTOR, instructions=TIMEOUT)
    for address in (0, 0x100, board.WDT_VECTOR):
        cpu.write_program(address, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.TCCR0B, 0x03)   # clk/64, as the Arduino core sets it
    step(cpu, 10 * board.INSTRUCTIONS_PER_TICK)
    cpu.write_program(0x100, SLEEP)
    cpu.write_program(0x101, RJMP_SELF)
    return cpu


def step(cpu, count: int) -> None:
    for _ in range(count):
        cpu.step()


def arm(cpu, *, mode: int, control: int, sreg: int) -> None:
    """Ready to sleep in `mode`, with WDTCSR at `control` and its count at zero."""
    cpu.write_data(SMCR, mode | SLEEP_ENABLE)
    cpu.write_data(SREG, sreg)
    for value in (0, control):
        cpu.write_data(board.WDTCSR, WDCE | WDE)
        cpu.write_data(board.WDTCSR, value)


def count_1(cpu) -> int:
    low = cpu.read_data(board.TCNT1)   # first: it holds the high half still
    return low | cpu.read_data(board.TCNT1 + 1) << 8


def test_the_timers_stand_still_in_power_down_and_run_on_in_idle(uno):
    uno.write_data(board.TCCR1B, 0x03)   # clk/64, as timer 0 is set
    uno.write_data(board.TCCR2B, 0x04)   # clk/64 again
    every = 0x07   # both compares and the overflow
    for mode, ticks, flags in ((POWER_DOWN, 0, 0), (IDLE, 300, every)):
        uno.write_data(board.TIFR0, every)
        uno.pc = 0x100
        before = uno.read_data(board.TCNT0)
        before_1 = count_1(uno)
        before_2 = uno.read_data(board.TCNT2)
        arm(uno, mode=mode, control=WDIE, sreg=SREG_I)
        step(uno, TIMEOUT)
        assert uno.pc == 0x101, "asleep for the whole time-out"
        assert uno.read_data(board.TCNT0) == (before + ticks) & 0xFF, mode
        assert count_1(uno) == before_1 + ticks, mode
        assert uno.read_data(board.TCNT2) == (before_2 + ticks) & 0xFF, mode
        assert uno.read_data(board.TIFR0) == flags, mode
        uno.step()
        assert uno.pc == board.WDT_VECTOR
        step(uno, board.INSTRUCTIONS_PER_TICK)
        assert uno.read_data(board.TCNT0) == (before + ticks + 1) & 0xFF, "awake"


def test_a_bite_ends_a_power_down_with_the_clock_running(uno):
    uno.pc = 0   # spinning, to sleep part of the way into a tick
    step(uno, 40)
    uno.pc = 0x100
    arm(uno, mode=POWER_DOWN, control=WDE, sreg=0)
    step(uno, TIMEOUT)
    assert uno.pc == 0
    assert uno.read_data(board.MCUSR) == WDRF
    assert uno.read_data(board.TCNT0) == 0
    uno.write_data(board.TCCR0B, 0x03)   # the reset stopped the timer
    step(uno, board.INSTRUCTIONS_PER_TICK - 1)
    assert uno.read_data(board.TCNT0) == 0   # a whole tick, from the reset
    uno.step()
    assert uno.read_data(board.TCNT0) == 1


def test_wdie_with_wde_and_i_clear_ends_at_the_second_time_out(uno):
    """Nothing can answer the interrupt, so the watchdog bites instead."""
    arm(uno, mode=POWER_DOWN, control=WDE | WDIE, sreg=0)
    step(uno, 2 * TIMEOUT - 1)
    assert uno.pc == 0x101
    uno.step()
    assert uno.pc == 0


def test_an_overflow_already_waiting_ends_a_power_down_at_once(uno):
    """It is not refused, and the overflow is not left waiting. That the part
    halts at all is the first test's to show."""
    uno.pc = 0   # spinning
    step(uno, 256 * board.INSTRUCTIONS_PER_TICK)
    uno.write_program(0x100, SEI)
    uno.write_program(0x101, SLEEP)
    uno.write_data(board.TIMSK0, 1 << board.TOV0)
    uno.pc = 0x100
    arm(uno, mode=POWER_DOWN, control=WDIE, sreg=0)
    step(uno, 3)
    assert uno.pc == board.TIMER0_OVF_VECTOR


def test_eeprom_ready_does_not_end_a_power_down(uno):
    """Due already or due when a write ends, it waits for the watchdog's wake."""
    for address, word in ((board.WDT_VECTOR, RETI), (0x100, SEI),
                          (0x101, SLEEP), (0x102, RJMP_SELF)):
        uno.write_program(address, word)
    uno.map_eeprom(size=board.EEPROM_BYTES, control=board.EECR, data=board.EEDR,
                   address_low=board.EEARL, address_high=board.EEARH,
                   vector=board.EE_READY_VECTOR, write_steps=TIMEOUT // 2,
                   split_steps=TIMEOUT // 2)
    for writing in (True, False):
        uno.pc = 0x100
        arm(uno, mode=POWER_DOWN, control=WDIE, sreg=0)
        if writing:
            uno.write_data(board.EECR, EEMPE)
            uno.write_data(board.EECR, EEMPE | EEPE)
        uno.write_data(board.EECR, EERIE)
        step(uno, TIMEOUT)
        assert uno.pc == 0x102, "asleep for the whole time-out"
        assert not uno.read_data(board.EECR) & EEPE
        uno.step()
        assert uno.pc == board.WDT_VECTOR
        step(uno, 3)   # `reti`, the instruction it protects, and the vector
        assert uno.pc == board.EE_READY_VECTOR


def test_a_power_down_starts_no_conversion_and_holds_one_under_way(uno):
    """Its clock has stopped. An idle sleep starts one, which is test_adc's."""
    uno.write_data(board.ADMUX, AVCC)
    enabled = ADEN | ADIE | 0x07   # clk/128, so a first conversion is 25 * 128
    for control in (enabled, enabled | ADSC):
        uno.pc = 0x100
        arm(uno, mode=POWER_DOWN, control=WDIE, sreg=SREG_I)
        uno.write_data(board.ADCSRA, 0)
        uno.write_data(board.ADCSRA, control)
        step(uno, TIMEOUT)
        assert uno.pc == 0x101, "asleep for the whole time-out"
        assert uno.read_data(board.ADCSRA) == control
        uno.step()
        assert uno.pc == board.WDT_VECTOR
    step(uno, 25 * 128 - 2)
    assert uno.read_data(board.ADCSRA) == control
    uno.step()
    assert uno.read_data(board.ADCSRA) == enabled | ADIF


def test_a_pin_ends_a_power_down_before_the_watchdog(uno):
    d2 = board.HEADER["2"]
    uno.write_data(board.PCMSK2, 1 << d2[1])
    for enable, bit, sense, vector in (
        (board.EIMSK, 0, 2, INT0),    # a falling edge
        (board.EIMSK, 0, 0, INT0),    # a low level
        (board.PCICR, 2, 0, PCINT2),
    ):
        uno.write_program(vector, RJMP_SELF)
        board.drive_gpio(uno, {d2: True})
        uno.write_data(board.EICRA, sense)
        uno.write_data(board.PCIFR, 0b111)   # drops the change just made
        uno.write_data(enable, 1 << bit)
        uno.pc = 0x100
        arm(uno, mode=POWER_DOWN, control=WDIE, sreg=SREG_I)
        before = uno.read_data(board.TCNT0)
        step(uno, TIMEOUT // 2)
        assert uno.pc == 0x101, "asleep"
        board.drive_gpio(uno, {d2: False})
        uno.step()
        assert uno.pc == vector
        assert uno.read_data(board.TCNT0) in (before, before + 1)
        step(uno, board.INSTRUCTIONS_PER_TICK)
        assert uno.read_data(board.TCNT0) != before, "and the timers run again"
        uno.write_data(enable, 0)


def test_a_power_down_only_the_watchdog_could_end_is_refused_without_it(uno):
    """The timers would end an idle sleep, and in power-down they have stopped."""
    uno.write_data(board.TIMSK0, 1 << board.TOV0)
    uno.write_data(board.TCCR2B, 0x04)
    uno.write_data(board.TIMSK2, 0x01)
    for control, sreg in ((0, SREG_I), (WDIE, 0)):
        arm(uno, mode=POWER_DOWN, control=control, sreg=sreg)
        with pytest.raises(abi.Unimplemented):
            uno.step()
    arm(uno, mode=IDLE, control=0, sreg=SREG_I)
    uno.step()
    assert uno.pc == 0x101


def test_a_power_down_does_not_cut_serial_output_off_and_the_board_says_so(uno):
    """The part would garble the byte (OH-555). Should this core come to time a
    byte, this fails, and the board's text is to change with it."""
    arm(uno, mode=POWER_DOWN, control=WDIE, sreg=SREG_I)
    uno.write_data(board.UCSR0B, 1 << board.TXEN0)
    uno.write_data(board.UDR0, ord("x"))
    status = uno.read_data(board.UCSR0A)
    assert status & board.USART_READY == board.USART_READY, "sent already"
    uno.step()
    assert uno.pc == 0x101, "asleep"
    assert board.uart0_output(uno) == b"x"
    assert "power-down does not cut serial output off" in board.__doc__


def test_every_other_mode_is_refused_with_the_watchdog_armed(uno):
    for bits in range(8):
        if bits << 1 in (IDLE, POWER_DOWN):
            continue
        arm(uno, mode=bits << 1, control=WDIE, sreg=SREG_I)
        with pytest.raises(abi.Unimplemented):
            uno.step()


def test_a_compiled_sketch_prints_each_wake_and_millis_has_not_counted_them():
    """The ticket's done condition, through the path the browser takes."""
    image, _ = compile_sketch(SKETCH, SERIAL_SOURCES)
    printed = {}
    for idle in (False, True):
        with api.load_firmware(BOARD, image, base=0) as session:
            if idle:
                session.cpu.drive_port(board.PIND, driven=0x04, levels=0)
            step(session, board.WATCHDOG_INSTRUCTIONS * 7 // 2)
            text = session.state()["uart"]["text"]
        printed[idle] = [int(at) for at in re.findall(r"woke at (\d+)\r\n", text)]
    assert len(printed[False]) == len(printed[True]) == 3
    asleep, awake = printed[False], printed[True]
    assert asleep[-1] - asleep[0] <= 1, "two time-outs, not counted"
    assert 30 <= awake[-1] - awake[0] <= 34, "the same two, counted"
