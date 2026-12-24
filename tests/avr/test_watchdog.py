# OpenHardware — the watchdog, which restarts a program that stops feeding it.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-439. WDTCSR used to be a stored byte, so a sketch waiting for the watchdog
# hung. All but the last test run on the bare core with instructions assembled
# below and a short time-out, so they need no toolchain. The last compiles
# `arduino/watchdog.cpp` against avr-libc's own `wdt.h`.

import pathlib

import pytest

from core.avr import abi
from webui import api
from webui.boards import atmega328p as board

from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch

SKETCH = pathlib.Path(__file__).parent / "arduino" / "watchdog.cpp"

WDIF, WDIE, WDP3, WDCE, WDE = 0x80, 0x40, 0x20, 0x10, 0x08
WDRF = 0x08
SREG, SREG_I = 0x5F, 0x80
SMCR, SLEEP_ENABLE = 0x53, 0x01
TWINT, TWSTA, TWIE = 0x80, 0x20, 0x01

#: TCCR0B's clock select for one count each `INSTRUCTIONS_PER_TICK`.
CLK_64 = 0b011

NOP, WDR, SLEEP, RETI, RJMP_SELF = 0x0000, 0x95A8, 0x9588, 0x9518, 0xCFFF

#: The time-out with WDP 0 on the `dog` fixture. Not the Uno's 256,000.
TIMEOUT = 100


def map_dog(cpu, **changed) -> None:
    cpu.map_watchdog(**{"control": board.WDTCSR, "status": board.MCUSR,
                        "vector": board.WDT_VECTOR, "instructions": TIMEOUT,
                        **changed})


@pytest.fixture
def dog(cpu):
    """A `cpu` with a watchdog, spinning at word 0x100 on `rjmp .-2`."""
    map_dog(cpu)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.pc = 0x100
    return cpu


def step(cpu, count: int) -> None:
    for _ in range(count):
        cpu.step()


def arm(cpu, value: int) -> None:
    """The timed sequence, with nothing between its two writes."""
    cpu.write_data(board.WDTCSR, WDCE | WDE)
    cpu.write_data(board.WDTCSR, value)


def steps_to_restart(cpu, limit: int) -> int:
    """How many steps until the PC is back at the reset vector."""
    for count in range(1, limit + 1):
        cpu.step()
        if cpu.pc == 0:
            return count
    raise AssertionError(f"no restart in {limit} steps")


# --- the time-out -----------------------------------------------------------


def test_the_time_out_doubles_with_each_prescaler_step(dog):
    for wdp in range(10):
        dog.write_data(board.MCUSR, 0)
        dog.pc = 0x100
        dog.write_program(0x100, WDR)
        arm(dog, WDE | (WDP3 if wdp & 8 else 0) | wdp & 7)
        dog.step()
        dog.write_program(0x101, RJMP_SELF)
        expected = TIMEOUT << wdp
        assert steps_to_restart(dog, expected + 1) == expected, f"WDP {wdp}"


def test_the_uno_bites_at_sixteen_milliseconds(cpu):
    board.install(cpu)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.pc = 0x100
    arm(cpu, WDE)
    assert steps_to_restart(cpu, 256_001) == 256_000


def test_wdr_puts_the_time_out_off(dog):
    arm(dog, WDE)
    for _ in range(5):
        dog.pc = 0x100
        step(dog, TIMEOUT - 2)
        dog.write_program(0x102, WDR)
        dog.write_program(0x103, RJMP_SELF)
        dog.pc = 0x102
        dog.step()
        assert dog.pc == 0x103, "fed in time, so it did not restart"
    assert steps_to_restart(dog, TIMEOUT) == TIMEOUT


def test_a_stopped_watchdog_never_bites_and_starts_from_zero(dog):
    step(dog, 5 * TIMEOUT)
    assert dog.pc == 0x100
    assert dog.read_data(board.MCUSR) == 0
    arm(dog, WDE)
    assert steps_to_restart(dog, TIMEOUT) == TIMEOUT


def test_a_write_to_wdtcsr_does_not_feed_a_running_watchdog(dog):
    arm(dog, WDE)
    step(dog, 60)
    arm(dog, WDE)
    assert steps_to_restart(dog, TIMEOUT) == TIMEOUT - 60


# --- writing WDTCSR ---------------------------------------------------------


def test_only_the_timed_sequence_clears_wde_or_moves_the_time_out(dog):
    dog.write_data(board.WDTCSR, WDE | 5)
    assert dog.read_data(board.WDTCSR) == WDE, "WDE may be set at any time"
    arm(dog, WDE | 5)
    dog.write_data(board.WDTCSR, 0)
    assert dog.read_data(board.WDTCSR) == WDE | 5, "a bare write of zero"
    dog.write_data(board.WDTCSR, WDCE)
    dog.write_data(board.WDTCSR, 0)
    assert dog.read_data(board.WDTCSR) == WDE | 5, "WDCE without WDE"
    arm(dog, 0)
    assert dog.read_data(board.WDTCSR) == 0, "the whole sequence"


def test_the_change_window_is_four_instructions(dog):
    """The second write is the Nth instruction after the first."""
    sts_r16 = 0x9300 | 16 << 4
    for nth, lands in ((1, True), (4, True), (5, False)):
        arm(dog, WDE)
        dog.set_reg(16, WDCE | WDE)
        dog.set_reg(17, 0)
        program = [sts_r16, board.WDTCSR, *[NOP] * (nth - 1),
                   sts_r16 | 1 << 4, board.WDTCSR, RJMP_SELF]
        for offset, word in enumerate(program):
            dog.write_program(0x200 + offset, word)
        dog.pc = 0x200
        step(dog, nth + 1)
        now = dog.read_data(board.WDTCSR)
        assert now == (0 if lands else WDE), f"instruction {nth}: {now:#04x}"


def test_an_interrupt_waiting_for_i_does_not_split_wdt_enable(cpu):
    """`wdt_enable` restores SREG between its two writes to WDTCSR. A handler
    run there would outlast the window and leave the shortest time-out."""
    board.install(cpu)
    out_sreg_r18, sts_r16, sts_r17 = 0xBF2F, 0x9300, 0x9310
    program = (sts_r16, board.WDTCSR, out_sreg_r18, sts_r17, board.WDTCSR)
    for offset, word in enumerate(program):
        cpu.write_program(0x100 + offset, word)
    cpu.write_program(0x200, RJMP_SELF)
    cpu.pc = 0x200
    cpu.write_data(board.TCCR0B, CLK_64)
    step(cpu, 256 * board.INSTRUCTIONS_PER_TICK)   # timer 0 overflows
    cpu.write_data(board.TIMSK0, 1 << board.TOV0)
    eight_seconds = WDE | WDP3 | 1
    for register, value in ((16, WDCE | WDE), (17, eight_seconds), (18, SREG_I)):
        cpu.set_reg(register, value)

    cpu.pc = 0x100
    step(cpu, 3)
    assert cpu.read_data(board.WDTCSR) == eight_seconds
    cpu.step()
    assert cpu.pc == board.TIMER0_OVF_VECTOR, "taken straight after"


def test_a_reserved_prescaler_is_refused(dog):
    for wdp in range(10, 16):
        dog.write_data(board.WDTCSR, WDCE | WDE)
        with pytest.raises(abi.MemoryFault) as caught:
            dog.write_data(board.WDTCSR, WDE | WDP3 | wdp & 7)
        assert f"0x0060 was refused: WDP3:0 at {wdp} is" in str(caught.value)


# --- the restart ------------------------------------------------------------


def test_a_bite_gives_the_twi_its_initial_values(cpu):
    """Which are not all zero, so clearing the I/O space is not enough."""
    board.install(cpu)
    map_dog(cpu)
    registers = (board.TWSR, board.TWAR, board.TWDR, board.TWCR)
    initial = [cpu.read_data(register) for register in registers]
    assert initial == [0xF8, 0xFE, 0xFF, 0]
    cpu.write_program(0x100, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.TWAR, 0x10)
    cpu.write_data(board.TWCR, TWINT | TWSTA | 1 << board.TWEN)
    cpu.write_data(board.TWDR, 0x78)
    assert [cpu.read_data(r) for r in registers] != initial
    arm(cpu, WDE)
    steps_to_restart(cpu, TIMEOUT)
    assert [cpu.read_data(register) for register in registers] == initial


def test_a_bite_keeps_memory_and_output_and_resets_the_registers(cpu):
    board.install(cpu)
    map_dog(cpu)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.UCSR0B, 1 << board.TXEN0)
    cpu.write_data(board.UDR0, ord("x"))
    cpu.write_data(board.UCSR0C, 0x2E)
    cpu.write_data(0x0100, 0xA5)
    cpu.write_data(0x08F0, 0x5A)
    cpu.write_data(board.DDRB, 0xFF)
    cpu.write_data(board.TIMSK0, 1)
    cpu.write_data(SREG, 0x01)
    cpu.set_reg(16, 0xC3)
    cpu.drive_port(board.PIND, driven=0x04, levels=0x04)
    arm(cpu, WDE)
    steps_to_restart(cpu, TIMEOUT)

    assert cpu.read_program(0x100) == RJMP_SELF
    assert cpu.reg(16) == 0xC3
    assert cpu.read_data(0x0100) == 0xA5
    assert cpu.read_data(0x08F0) == 0x5A
    assert cpu.usart_output() == b"x"
    assert cpu.read_data(board.PIND) & 0x04, "the wire outside is still high"
    for name in ("DDRB", "TIMSK0", "UCSR0B", "TCNT0"):
        assert cpu.read_data(getattr(board, name)) == 0, name
    assert cpu.read_data(board.UCSR0C) == 0x06
    assert cpu.read_data(SREG) == 0
    assert cpu.sp == cpu.data_bytes - 1


def test_the_watchdog_runs_on_after_a_bite_until_wdrf_is_cleared(dog):
    arm(dog, WDE | 3)
    steps_to_restart(dog, TIMEOUT << 3)
    assert dog.read_data(board.MCUSR) == WDRF
    assert dog.read_data(board.WDTCSR) == WDE, "on, at the shortest time-out"

    arm(dog, 0)
    assert dog.read_data(board.WDTCSR) == WDE, "WDRF holds WDE set"
    dog.write_data(board.MCUSR, 0)
    arm(dog, 0)
    assert dog.read_data(board.WDTCSR) == 0


def test_a_bite_starts_timer_0_again_without_an_overflow(cpu):
    board.install(cpu)
    overflow = 256 * board.INSTRUCTIONS_PER_TICK
    map_dog(cpu, instructions=overflow + 1000)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.write_program(0, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.TCCR0B, CLK_64)
    arm(cpu, WDE)
    steps_to_restart(cpu, overflow + 1000)
    assert cpu.read_data(board.TCCR0B) == 0, "stopped, as at power-on"
    cpu.write_data(board.TCCR0B, CLK_64)
    step(cpu, overflow - 1)
    assert not cpu.read_data(board.TIFR0) & 1 << board.TOV0
    cpu.step()
    assert cpu.read_data(board.TIFR0) & 1 << board.TOV0


def test_a_bite_starts_timer_2_from_nothing(cpu):
    """Its registers go to zero, and its prescaler starts over with the part."""
    board.install(cpu)
    map_dog(cpu, instructions=TIMEOUT + 3)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.write_program(0, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.TCCR2B, 2)   # one tick in 8 instructions
    arm(cpu, WDE)
    step(cpu, TIMEOUT)
    cpu.write_data(board.TCNT2, 9)    # which hides a match at the next tick
    steps_to_restart(cpu, 3)
    assert cpu.read_data(board.TCCR2B) == cpu.read_data(board.TCNT2) == 0
    cpu.write_data(board.TCCR2B, 2)
    step(cpu, 7)
    assert cpu.read_data(board.TCNT2) == 0
    cpu.step()
    assert cpu.read_data(board.TCNT2) == 1
    assert cpu.read_data(board.TIFR2) & 0x02, "OCF2A: OCR2A is 0"


def test_a_bite_starts_timer_1_from_nothing(cpu):
    """Its registers go to zero, its prescaler starts over, and TEMP is empty."""
    board.install(cpu)
    map_dog(cpu, instructions=TIMEOUT + 3)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.write_program(0, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.TCCR1B, 2)   # one count in 8 instructions
    arm(cpu, WDE)
    step(cpu, TIMEOUT)
    cpu.write_data(board.TCNT1 + 1, 1)   # through TEMP
    cpu.write_data(board.TCNT1, 9)       # which hides a match at the next count
    steps_to_restart(cpu, 3)
    for register in (board.TCCR1B, board.TCNT1, board.TCNT1 + 1):
        assert cpu.read_data(register) == 0
    cpu.write_data(board.OCR1B, 0)       # its high byte is what TEMP holds
    assert cpu.read_data(board.OCR1B + 1) == 0
    cpu.write_data(board.TCCR1B, 2)
    step(cpu, 7)
    assert cpu.read_data(board.TCNT1) == 0
    cpu.step()
    assert cpu.read_data(board.TCNT1) == 1
    assert cpu.read_data(board.TIFR1) & 1 << board.OCF1A, "OCR1A is 0"


def test_a_bite_leaves_an_eeprom_write_to_finish(cpu):
    """The cells are kept, and a write under way keeps its time and its mode.

    Sections 7.4 and 7.6.3 of the datasheet: a write in progress at a reset is
    completed, and EEPM goes to zero unless the EEPROM is busy.
    """
    board.install(cpu)
    map_dog(cpu)
    cpu.map_eeprom(
        control=board.EECR, data=board.EEDR, address_low=board.EEARL,
        address_high=board.EEARH, vector=board.EE_READY_VECTOR,
        write_steps=9, split_steps=TIMEOUT + 5, size=board.EEPROM_BYTES,
    )
    eempe, eepe, eerie, write_only = 1 << 2, 1 << 1, 1 << 3, 2 << 4
    cpu.write_program(0x100, RJMP_SELF)
    cpu.write_program(0, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.EEARL, 7)
    cpu.write_data(board.EEDR, 0x5A)
    arm(cpu, WDE)
    cpu.write_data(board.EECR, write_only | eempe)
    cpu.write_data(board.EECR, write_only | eerie | eepe)
    steps_to_restart(cpu, TIMEOUT)
    assert cpu.read_data(board.EEARL) == cpu.read_data(board.EEDR) == 0
    assert cpu.read_data(board.EECR) == write_only | eepe
    step(cpu, 4)
    assert cpu.read_data(board.EECR) & eepe
    cpu.step()
    assert cpu.read_data(board.EECR) == write_only
    cpu.write_data(board.EEARL, 7)
    cpu.write_data(board.EECR, write_only | 1)   # EERE
    assert cpu.read_data(board.EEDR) == 0x5A
    cpu.pc = 0x100
    step(cpu, TIMEOUT - 7)
    cpu.write_data(board.EECR, write_only | eempe)
    steps_to_restart(cpu, 2)
    assert cpu.read_data(board.EECR) == 0, "neither the mode nor EEMPE is kept"


def test_a_bite_ends_a_conversion_and_keeps_what_is_on_the_pads(cpu):
    board.install(cpu)
    map_dog(cpu)
    enable, start, taken = 0x80, 0x40, 0x3FF
    selection = 0x40   # A0 against AVCC
    board.hold_volts(cpu, {board.HEADER["A0"]: board.SUPPLY["volts"]})
    cpu.write_program(0x100, RJMP_SELF)
    cpu.write_program(0, RJMP_SELF)

    def clocks_to_convert() -> int:
        """At ADPS 0, where an ADC clock is two instructions."""
        cpu.write_data(board.ADMUX, selection)
        cpu.write_data(board.ADCSRA, enable | start)
        began = cpu.executed()
        while cpu.read_data(board.ADCSRA) & start:
            cpu.step()
        assert cpu.read_data(board.ADCL) == taken & 0xFF
        return (cpu.executed() - began) // 2

    cpu.pc = 0x100
    assert (clocks_to_convert(), clocks_to_convert()) == (25, 13)
    arm(cpu, WDE)
    step(cpu, TIMEOUT - 5)
    cpu.write_data(board.ADCSRA, enable | start)
    steps_to_restart(cpu, 5)
    registers = (board.ADCL, board.ADCL + 1, board.ADCSRA, board.ADMUX)
    assert [cpu.read_data(at) for at in registers] == [0] * 4
    step(cpu, 2 * 13)
    assert [cpu.read_data(at) for at in registers] == [0] * 4, "it was dropped"
    assert clocks_to_convert() == 25, "the ADC is off until it is enabled again"


def test_a_program_cannot_set_an_mcusr_flag(dog):
    dog.write_data(board.MCUSR, 0xFF)
    assert dog.read_data(board.MCUSR) == 0


# --- the interrupt ----------------------------------------------------------


def test_wdie_alone_interrupts_every_time_and_never_restarts(dog):
    dog.write_program(board.WDT_VECTOR, RETI)
    dog.write_data(SREG, SREG_I)
    dog.write_data(board.WDTCSR, WDIE)
    for _ in range(3):
        while dog.pc != board.WDT_VECTOR:
            assert dog.read_data(board.MCUSR) == 0
            assert dog.executed() <= 3 * TIMEOUT + 6
            dog.step()
        assert dog.read_data(board.WDTCSR) == WDIE, "WDIF cleared, WDIE kept"
        dog.step()   # the `reti`
    assert 3 * TIMEOUT <= dog.executed() <= 3 * TIMEOUT + 6


def test_wdie_with_wde_interrupts_once_and_then_restarts(dog):
    dog.write_program(board.WDT_VECTOR, RETI)
    dog.write_data(SREG, SREG_I)
    arm(dog, WDE | WDIE)
    step(dog, TIMEOUT + 1)
    assert dog.pc == board.WDT_VECTOR
    assert dog.read_data(board.WDTCSR) == WDE, "taking it cleared WDIE"
    assert steps_to_restart(dog, TIMEOUT) == TIMEOUT - 1
    assert dog.read_data(board.MCUSR) == WDRF


def test_taking_another_interrupt_keeps_wdie(cpu):
    board.install(cpu)
    arm(cpu, WDE | WDIE)
    cpu.write_data(board.TWCR, TWINT | TWSTA | 1 << board.TWEN | TWIE)
    cpu.write_data(SREG, SREG_I)
    while cpu.pc != board.TWI_VECTOR:
        assert cpu.executed() < 3
        cpu.step()
    assert cpu.read_data(board.WDTCSR) == WDE | WDIE


def test_an_unanswered_interrupt_restarts_at_the_next_time_out(dog):
    arm(dog, WDE | WDIE)   # and I is clear, so nothing can answer it
    step(dog, TIMEOUT)
    assert dog.read_data(board.WDTCSR) & WDIF
    assert steps_to_restart(dog, TIMEOUT) == TIMEOUT


def test_writing_a_one_to_wdif_clears_it(dog):
    dog.write_data(board.WDTCSR, WDIE)   # and I is clear, so it waits
    step(dog, TIMEOUT)
    assert dog.read_data(board.WDTCSR) == WDIF | WDIE
    dog.write_data(board.WDTCSR, WDIF | WDIE)
    assert dog.read_data(board.WDTCSR) == WDIE


def test_a_time_out_with_wdie_off_again_is_not_taken(dog):
    dog.write_data(board.WDTCSR, WDIE)
    step(dog, TIMEOUT)
    dog.write_data(board.WDTCSR, 0)
    assert dog.read_data(board.WDTCSR) == WDIF, "still set, and nothing asks"
    dog.write_data(SREG, SREG_I)
    step(dog, 2)
    assert dog.pc == 0x100


def test_the_watchdog_is_taken_before_timer_0(cpu):
    board.install(cpu)
    map_dog(cpu)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.TIMSK0, 1 << board.TOV0)
    cpu.write_data(board.TCCR0B, CLK_64)
    cpu.write_data(board.WDTCSR, WDIE)
    step(cpu, 256 * board.INSTRUCTIONS_PER_TICK)
    cpu.write_data(SREG, SREG_I)
    cpu.step()
    assert cpu.pc == board.WDT_VECTOR
    assert cpu.read_data(board.TIFR0) & 1 << board.TOV0, "still waiting"


def test_the_watchdog_then_timer_0_then_the_twi(cpu):
    """Lowest vector first with all three due, and `reti` between them. The
    TWI's flag is the one that taking the interrupt does not clear."""
    board.install(cpu)
    map_dog(cpu)
    vectors = (board.WDT_VECTOR, board.TIMER0_OVF_VECTOR, board.TWI_VECTOR)
    for vector in vectors:
        cpu.write_program(vector, RETI)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.pc = 0x100
    cpu.write_data(board.TIMSK0, 1 << board.TOV0)
    cpu.write_data(board.TCCR0B, CLK_64)
    cpu.write_data(board.WDTCSR, WDIE)
    cpu.write_data(board.TWCR, TWINT | TWSTA | 1 << board.TWEN | TWIE)
    step(cpu, 256 * board.INSTRUCTIONS_PER_TICK)
    assert cpu.pc == 0x100, "I is clear, so nothing is taken"
    cpu.write_data(SREG, SREG_I)
    taken = []
    while len(taken) < len(vectors):
        cpu.step()
        if cpu.pc in vectors:
            taken.append(cpu.pc)
        assert cpu.executed() < 1000 * board.INSTRUCTIONS_PER_TICK, taken
    assert tuple(taken) == vectors
    assert cpu.read_data(board.TWCR) & TWINT


def test_the_watchdog_ends_an_idle_sleep_either_way(dog):
    dog.write_program(0x100, SLEEP)
    dog.write_program(0x101, RJMP_SELF)
    for control, sreg, wakes_at in ((WDE, 0, 0),
                                    (WDIE, SREG_I, board.WDT_VECTOR)):
        dog.write_data(board.MCUSR, 0)
        arm(dog, 0)
        dog.pc = 0x100
        dog.write_data(SMCR, SLEEP_ENABLE)
        dog.write_data(SREG, sreg)
        arm(dog, control)
        step(dog, TIMEOUT - 1)
        assert dog.pc == 0x101, "asleep"
        step(dog, 2 if wakes_at else 1)
        assert dog.pc == wakes_at


def test_a_sleep_nothing_would_end_is_still_refused(dog):
    dog.write_program(0x100, SLEEP)
    dog.write_data(SMCR, SLEEP_ENABLE)
    for control in (0, WDIE):   # I is clear, so WDIE cannot wake it either
        dog.write_data(board.WDTCSR, control)
        with pytest.raises(abi.Unimplemented):
            dog.step()


# --- the mapping ------------------------------------------------------------


def test_a_bad_mapping_is_refused(cpu):
    for changed in ({"control": 0x0900}, {"control": 0x10060},
                    {"status": board.WDTCSR}, {"vector": 0x4000},
                    {"instructions": 0}, {"instructions": 1 << 32}):
        with pytest.raises(abi.AbiError):
            map_dog(cpu, **changed)


def test_configure_drops_the_watchdog(dog):
    dog.configure(dog.program_words, dog.data_bytes)
    dog.write_data(board.WDTCSR, WDCE)
    assert dog.read_data(board.WDTCSR) == WDCE, "a stored byte again"


# --- a real sketch ----------------------------------------------------------


def test_a_compiled_sketch_that_hangs_restarts_and_one_that_feeds_does_not():
    """Through the path the browser takes, and then on a bare chip.

    On the Uno, Optiboot has cleared WDRF before the sketch looks (OH-452). The
    same image on a chip without a bootloader finds it set.
    """
    image, _ = compile_sketch(SKETCH, SERIAL_SOURCES)
    clear, wdrf = "start, WDRF clear\r\n", "start, WDRF set\r\n"
    for bare, fed, expected in ((False, False, clear + clear),
                                (False, True, clear),
                                (True, False, clear + wdrf)):
        with api.load_firmware(BOARD, image, base=0) as session:
            if bare:
                map_dog(session.cpu, instructions=board.WATCHDOG_INSTRUCTIONS)
            if fed:
                session.cpu.drive_port(board.PIND, driven=0x04, levels=0)
            # A time-out and a half, and the printing before and after it.
            step(session, board.WATCHDOG_INSTRUCTIONS * 3 // 2)
            assert session.state()["uart"]["text"] == expected, (bare, fed)
