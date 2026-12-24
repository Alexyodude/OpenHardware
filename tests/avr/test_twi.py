# OpenHardware — the TWI, as a master on a bus with nothing on it.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-442. The sections and tables named below are the ATmega328P datasheet's.
# Where this drives the registers by hand, `test_arduino_sketch.py` runs
# Arduino's own `Wire` over them, and needs a toolchain to.

import pytest

from core.avr import abi

#: The registers as DATA addresses, and the vector as a WORD address. Written
#: out rather than taken from the board, so the core is tested without one.
TWSR, TWAR, TWDR, TWCR = 0xB9, 0xBA, 0xBB, 0xBC
TWI = {"status": TWSR, "address": TWAR, "data": TWDR, "control": TWCR,
       "vector": 48}

TWIE, TWEN, TWWC, TWSTO, TWSTA, TWEA, TWINT = (
    1 << bit for bit in (0, 2, 3, 4, 5, 6, 7))

#: Timer 0 of the same part, which shares the interrupt logic.
TIFR0, TIMSK0, TCNT0 = 0x35, 0x6E, 0x46
TCCR0A, TCCR0B, OCR0A, OCR0B = 0x44, 0x45, 0x47, 0x48
TIMER_VECTOR = 32

SREG, SMCR = 0x5F, 0x53
I_FLAG = 1 << 7
SLEEP_ENABLE = 1 << 0
NOP, SEI, SLEEP, RETI = 0x0000, 0x9478, 0x9588, 0x9518

#: 0x3C as it goes on the bus, with the read bit clear and set.
WRITE, READ = 0x3C << 1, 0x3C << 1 | 1


@pytest.fixture
def twi(cpu):
    """The `cpu` fixture with a TWI, and nops where a test may run."""
    cpu.map_twi(**TWI)
    for address in range(128):
        cpu.write_program(address, NOP)
    return cpu


def go(cpu, bits: int = 0) -> tuple[bool, int]:
    """Clear TWINT, which starts an operation. Whether TWINT is set again
    afterwards, and the status."""
    cpu.write_data(TWCR, TWINT | TWEN | bits)
    return bool(cpu.read_data(TWCR) & TWINT), cpu.read_data(TWSR)


def address(cpu, byte: int) -> tuple[bool, int]:
    """A START, then `byte` as the address."""
    go(cpu, TWSTA)
    cpu.write_data(TWDR, byte)
    return go(cpu)


def overflow_timer_0(cpu, vector: int) -> None:
    """Map timer 0 with its interrupt on, and run it until it overflows. In
    step with the counter: one instruction to a tick."""
    cpu.map_compare_timer(
        counter=TCNT0, control_a=TCCR0A, control_b=TCCR0B, compare_a=OCR0A,
        compare_b=OCR0B, flag=TIFR0, enable=TIMSK0, compare_a_vector=28,
        compare_b_vector=30, overflow_vector=vector,
        prescalers=(0, 1, 8, 64, 256, 1024, 0, 0))
    cpu.write_data(TCCR0B, 1)
    cpu.write_data(TIMSK0, 1)
    cpu.pc = 0
    for _ in range(256):
        if cpu.pc == 100:
            cpu.pc = 0
        cpu.step()
    cpu.pc = 0
    assert cpu.read_data(TIFR0) & 1


# --- what each operation answers ---------------------------------------------


def test_nothing_acknowledges_an_address_or_the_byte_after_it(twi):
    """Table 21-3, and Table 21-4 for the read."""
    assert go(twi, TWSTA) == (True, 0x08)
    twi.write_data(TWDR, WRITE)
    assert go(twi) == (True, 0x20)
    twi.write_data(TWDR, 0x55)
    assert go(twi) == (True, 0x30)
    assert go(twi) == (True, 0x30), "and another byte the same"

    go(twi, TWSTO)
    assert address(twi, READ) == (True, 0x48)


def test_a_start_while_holding_the_bus_is_a_repeated_one(twi):
    go(twi, TWSTA)
    assert go(twi, TWSTA) == (True, 0x10)
    for byte in (WRITE, READ):
        twi.write_data(TWDR, byte)
        go(twi)
        assert go(twi, TWSTA) == (True, 0x10)


def test_an_address_after_a_repeated_start_is_an_address(twi):
    """And not a data byte, which is what follows an address to write."""
    for byte, status in ((WRITE, 0x20), (READ, 0x48)):
        go(twi, TWSTA)
        go(twi, TWSTA)
        twi.write_data(TWDR, byte)
        assert go(twi) == (True, status)
        go(twi, TWSTO)


def test_a_stop_lets_the_bus_go_and_sets_no_twint(twi):
    """21.9.2: TWSTO clears itself, which `twi_stop` waits for."""
    address(twi, WRITE)
    assert go(twi, TWSTO) == (False, 0xF8)
    assert not twi.read_data(TWCR) & TWSTO
    assert go(twi) == (False, 0xF8), "nothing is under way to continue"
    assert go(twi, TWSTA) == (True, 0x08), "so this is not a repeated START"


def test_a_stop_and_a_start_together_are_a_stop_and_then_a_start(twi):
    address(twi, WRITE)
    assert go(twi, TWSTA | TWSTO) == (True, 0x08)
    assert not twi.read_data(TWCR) & TWSTO


def test_only_writing_a_one_to_twint_moves_it_on(twi):
    """21.9.2: the flag is cleared by a one, and clearing it is what starts
    the next operation. A START or a STOP asked for without it waits."""
    go(twi, TWSTA)
    twi.write_data(TWDR, WRITE)
    for bit in (TWIE, TWSTA, TWSTO):
        twi.write_data(TWCR, TWEN | bit)
        assert twi.read_data(TWCR) == TWINT | TWEN | bit
        assert twi.read_data(TWSR) == 0x08


def test_turning_it_off_ends_what_was_under_way(twi):
    """21.9.2, on TWEN, whether or not the write has TWINT in it."""
    for value in (0, TWINT):
        address(twi, WRITE)
        twi.write_data(TWCR, value)
        assert twi.read_data(TWCR) == 0
        assert twi.read_data(TWSR) == 0xF8
    twi.write_data(TWCR, TWINT | TWSTA)
    assert twi.read_data(TWSR) == 0xF8, "off, a START does nothing"
    assert go(twi, TWSTA) == (True, 0x08)


def test_a_byte_asked_for_after_a_refused_read_is_refused_by_name(twi):
    """Table 21-4 offers a START or a STOP after 0x48 and nothing else, so
    there is no answer to give. Nothing moves, and it can still stop."""
    address(twi, READ)
    before = [twi.read_data(at) for at in (TWCR, TWSR, TWDR)]
    with pytest.raises(abi.MemoryFault) as caught:
        go(twi)
    assert "0x00bc was refused: the TWI" in str(caught.value)
    assert "outside" not in str(caught.value)
    assert [twi.read_data(at) for at in (TWCR, TWSR, TWDR)] == before
    assert go(twi, TWSTO) == (False, 0xF8)


# --- the registers -----------------------------------------------------------


def test_the_registers_come_up_at_the_datasheets_initial_values(twi):
    """21.9.2 to 21.9.5, after mapping and after a reset in mid-transaction."""
    initial = {TWCR: 0x00, TWSR: 0xF8, TWDR: 0xFF, TWAR: 0xFE}
    assert {at: twi.read_data(at) for at in initial} == initial
    address(twi, WRITE)
    twi.write_data(TWAR, 0x10)
    twi.reset()
    assert {at: twi.read_data(at) for at in initial} == initial
    assert go(twi, TWSTA) == (True, 0x08), "and the bus is free"


def test_only_the_prescaler_of_twsr_is_the_programs_to_write(twi):
    twi.write_data(TWSR, 0xFF)
    assert twi.read_data(TWSR) == 0xF8 | 0x03
    assert go(twi, TWSTA) == (True, 0x08 | 0x03)
    twi.write_data(TWSR, 0x02)
    assert twi.read_data(TWSR) == 0x08 | 0x02


def test_a_byte_written_while_twint_is_low_is_lost_and_twwc_says_so(twi):
    """21.9.2, on TWWC: set by such a write, cleared by one in time."""
    twi.write_data(TWDR, 0x12)
    assert twi.read_data(TWDR) == 0xFF
    assert twi.read_data(TWCR) == TWWC
    go(twi, TWSTA)
    assert twi.read_data(TWCR) & TWWC, "not cleared by writing TWCR"
    twi.write_data(TWDR, 0x12)
    assert twi.read_data(TWDR) == 0x12
    assert not twi.read_data(TWCR) & TWWC


def test_a_program_cannot_set_twint_twwc_or_the_reserved_bit(twi):
    twi.write_data(TWCR, 0xFF & ~TWSTA & ~TWSTO)
    assert twi.read_data(TWCR) == TWEA | TWEN | TWIE


# --- the interrupt -----------------------------------------------------------


def test_the_vector_needs_twint_twie_and_i(twi):
    go(twi, TWSTA)
    for enable, sreg in ((0, I_FLAG), (TWIE, 0), (TWIE, I_FLAG)):
        twi.write_data(TWCR, TWEN | enable)
        twi.write_data(SREG, sreg)
        twi.pc = 0
        twi.step()
        assert twi.pc == (TWI["vector"] if enable and sreg else 1)
    assert not twi.sreg & I_FLAG


def test_taking_the_vector_leaves_twint_set(twi):
    """21.9.2: "not automatically cleared by hardware when executing the
    interrupt routine". A handler that ignores it is entered again, after the
    one instruction `reti` protects."""
    twi.write_program(TWI["vector"], RETI)
    go(twi, TWSTA | TWIE)
    twi.write_data(SREG, I_FLAG)
    twi.pc = 0
    seen = []
    for _ in range(5):
        twi.step()
        seen.append(twi.pc)
    vector = TWI["vector"]
    assert seen == [vector, 0, 1, vector, 1]
    assert twi.read_data(TWCR) & TWINT


def test_timer_0_goes_first_when_both_are_due(twi):
    """The lower vector is the higher priority, and the one passed over is
    still due."""
    overflow_timer_0(twi, TIMER_VECTOR)
    go(twi, TWSTA | TWIE)
    twi.write_data(SREG, I_FLAG)
    twi.step()
    assert twi.pc == TIMER_VECTOR
    assert not twi.read_data(TIFR0) & 1
    twi.write_data(SREG, I_FLAG)
    twi.step()
    assert twi.pc == TWI["vector"]


def test_a_source_with_a_higher_vector_waits_for_the_twi(twi):
    """It is the vector that decides, and the one passed over keeps its
    flag."""
    overflow_timer_0(twi, TWI["vector"] + 2)
    go(twi, TWSTA | TWIE)
    twi.write_data(SREG, I_FLAG)
    twi.step()
    assert twi.pc == TWI["vector"]
    assert twi.read_data(TIFR0) & 1


def test_a_twi_interrupt_already_due_ends_a_sleep(twi):
    """`sei; sleep`, with no timer on the machine to end it otherwise."""
    go(twi, TWSTA | TWIE)
    twi.write_data(SMCR, SLEEP_ENABLE)
    twi.write_program(0, SEI)
    twi.write_program(1, SLEEP)
    twi.pc = 0
    twi.step()
    twi.step()
    assert twi.pc == 2
    twi.step()
    assert twi.pc == TWI["vector"]


def test_twie_alone_does_not_make_a_sleep_one_that_ends(twi):
    """Nothing is under way, so nothing would set TWINT."""
    twi.write_data(TWCR, TWEN | TWIE)
    twi.write_data(SMCR, SLEEP_ENABLE)
    twi.write_data(SREG, I_FLAG)
    twi.write_program(0, SLEEP)
    twi.pc = 0
    with pytest.raises(abi.Unimplemented):
        twi.step()


# --- mapping one -------------------------------------------------------------


def test_a_twi_that_does_not_fit_is_refused_and_not_mapped(cpu):
    """0x100B9 and the like are what ctypes would cut to a good address."""
    wrong = [{name: value} for name in ("status", "address", "data", "control")
             for value in (-1, cpu.data_bytes, 0x10000 + TWI[name])]
    wrong += [{"status": TWCR}, {"address": TWDR}]
    wrong += [{"vector": value} for value in
              (-1, cpu.program_words, 0x1_0000_0000 + TWI["vector"])]
    for change in wrong:
        with pytest.raises(abi.AbiError):
            cpu.map_twi(**{**TWI, **change})
        assert cpu.read_data(TWSR) == 0, change


def test_resizing_drops_it(twi):
    """To a data space too small to hold its registers, which `reset` and the
    interrupt check index without looking."""
    go(twi, TWSTA | TWIE)
    twi.configure(64, 0x60)
    twi.reset()
    twi.write_program(0, NOP)
    twi.write_data(SREG, I_FLAG)
    twi.step()
    assert twi.pc == 1
    twi.configure(64, 0x100)
    twi.write_data(TWCR, 0xFF)
    assert twi.read_data(TWCR) == 0xFF, "a plain byte again"
