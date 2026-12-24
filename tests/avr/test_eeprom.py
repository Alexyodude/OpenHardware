# OpenHardware — the EEPROM, its write sequence and its interrupt.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-441. EECR, EEDR and EEAR used to be stored bytes, so a read answered
# whatever EEDR last held and a second write waited forever for EEPE to clear.
#
# Everything but the last test runs on the bare core with instructions
# assembled below, so it needs no toolchain. The rules are section 7.4 and 7.6
# of the ATmega328P datasheet, 7810D-AVR-01/15.

import pathlib

import pytest

from core.avr import abi, machine
from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch
from webui import api
from webui.boards import atmega328p as board

SKETCH = pathlib.Path(__file__).resolve().parent / "arduino" / "eeprom.cpp"

#: EECR's bits, from `iom328p.h:181-186`.
EERE, EEPE, EEMPE, EERIE = 1 << 0, 1 << 1, 1 << 2, 1 << 3
ERASE_ONLY, WRITE_ONLY, RESERVED = 1 << 4, 2 << 4, 3 << 4

#: Short, so that a test can walk to the end of a write.
WRITE_STEPS, SPLIT_STEPS = 50, 30

NOP, SLEEP, RETI = 0x0000, 0x9588, 0x9518
EECR_IO = board.EECR - abi.IO_BASE
SBI = 0x9A00 | EECR_IO << 3
SREG, SMCR = 0x5F, 0x53
TWIE, TWEN, TWSTA, TWINT = 1 << 0, 1 << 2, 1 << 5, 1 << 7

MAPPING = {
    "control": board.EECR, "data": board.EEDR, "address_low": board.EEARL,
    "address_high": board.EEARH, "vector": board.EE_READY_VECTOR,
    "write_steps": WRITE_STEPS, "split_steps": SPLIT_STEPS,
    "size": board.EEPROM_BYTES,
}


@pytest.fixture
def uno(cpu):
    """The Uno, with writes that take a few steps instead of thousands."""
    board.install(cpu)
    cpu.map_eeprom(**MAPPING)
    return cpu


def run(cpu, *words: int) -> None:
    """Execute one-word instructions, one step each, from word 0."""
    for address, word in enumerate(words):
        cpu.write_program(address, word)
    cpu.pc = 0
    for _ in words:
        cpu.step()


def sbi(value: int) -> int:
    """`sbi` on the one EECR bit in `value`."""
    return SBI | value.bit_length() - 1


def out_eecr(cpu, value: int) -> int:
    """An `out` that stores `value` to EECR, by way of r16."""
    cpu.set_reg(16, value)
    return 0xB800 | (EECR_IO & 0x30) << 5 | 16 << 4 | EECR_IO & 0x0F


def point_at(cpu, cell: int) -> None:
    cpu.write_data(board.EEARL, cell & 0xFF)
    cpu.write_data(board.EEARH, cell >> 8)


def busy(cpu) -> bool:
    return bool(cpu.read_data(board.EECR) & EEPE)


def start_write(cpu, cell: int, value: int, mode: int = 0) -> None:
    point_at(cpu, cell)
    cpu.write_data(board.EEDR, value)
    cpu.write_data(board.EECR, mode)
    run(cpu, sbi(EEMPE), sbi(EEPE))


def finish(cpu) -> None:
    """Step to the end of the write under way."""
    for _ in range(WRITE_STEPS):
        if not busy(cpu):
            return
        run(cpu, NOP)
    assert not busy(cpu), "EEPE never cleared"


def write(cpu, cell: int, value: int, mode: int = 0) -> None:
    start_write(cpu, cell, value, mode)
    assert busy(cpu), "the write did not start"
    finish(cpu)


def read(cpu, cell: int) -> int:
    """By the registers, with EEDR first holding what no test writes."""
    point_at(cpu, cell)
    cpu.write_data(board.EEDR, 0xA5)
    run(cpu, sbi(EERE))
    return cpu.read_data(board.EEDR)


# --- reading and writing ------------------------------------------------------


def test_every_cell_starts_erased(uno):
    assert {read(uno, cell) for cell in range(board.EEPROM_BYTES)} == {0xFF}


def test_a_written_cell_reads_back_and_no_other_changes(uno):
    written = {0: 0x11, 5: 0x22, 0x105: 0x33, 0x3FF: 0x44}
    for cell, value in written.items():
        write(uno, cell, value)
    for cell in range(board.EEPROM_BYTES):
        assert read(uno, cell) == written.get(cell, 0xFF), cell


def test_a_write_lasts_as_long_as_its_mode_says(uno):
    for mode, steps in ((0, WRITE_STEPS), (ERASE_ONLY, SPLIT_STEPS),
                        (WRITE_ONLY, SPLIT_STEPS)):
        start_write(uno, 0, 0, mode)
        taken = 1  # the `sbi` that started it
        while busy(uno):
            run(uno, NOP)
            taken += 1
            assert taken <= steps, mode
        assert taken == steps, mode


def test_the_split_modes_erase_or_clear_bits(uno):
    write(uno, 9, 0b1100_1100)
    write(uno, 9, 0b1010_1010, WRITE_ONLY)
    assert read(uno, 9) == 0b1000_1000, "a write alone never sets a bit"
    write(uno, 9, 0x00, ERASE_ONLY)
    assert read(uno, 9) == 0xFF


def test_the_reserved_mode_starts_nothing(uno):
    start_write(uno, 9, 0x12, RESERVED)
    assert not busy(uno)
    assert read(uno, 9) == 0xFF


def test_bits_that_are_not_there_read_zero(uno):
    uno.write_data(board.EEARL, 0xFF)
    uno.write_data(board.EEARH, 0xFF)
    assert uno.read_data(board.EEARL) == 0xFF
    assert uno.read_data(board.EEARH) == 0x03
    uno.write_data(board.EECR, 0b1100_0000 | RESERVED | EERIE | EERE)
    assert uno.read_data(board.EECR) == RESERVED | EERIE


# --- EEMPE, then EEPE ---------------------------------------------------------


def test_eepe_works_in_the_four_instructions_after_eempe_only(uno):
    for gap in range(6):
        point_at(uno, gap)
        uno.write_data(board.EEDR, gap)
        run(uno, sbi(EEMPE), *[NOP] * gap, sbi(EEPE))
        assert busy(uno) == (gap < 4), gap
        finish(uno)
        assert read(uno, gap) == (gap if gap < 4 else 0xFF), gap


def test_eempe_reads_set_until_its_time_is_up(uno):
    run(uno, sbi(EEMPE))
    seen = []
    for _ in range(6):
        seen.append(bool(uno.read_data(board.EECR) & EEMPE))
        run(uno, NOP)
    assert seen == [True] * 4 + [False] * 2


def test_starting_a_write_clears_eempe(uno):
    point_at(uno, 3)
    run(uno, sbi(EEMPE), sbi(EEPE))
    assert uno.read_data(board.EECR) == EEPE


def test_eepe_alone_starts_nothing(uno):
    """The first instruction out of reset, where nothing has yet run."""
    run(uno, sbi(EEPE))
    assert not busy(uno)
    assert read(uno, 0) == 0xFF


def test_eempe_and_eepe_in_one_store_neither_write_nor_arm(uno):
    run(uno, out_eecr(uno, EEMPE | EEPE), sbi(EEPE))
    assert not busy(uno)


def test_a_zero_in_eempe_disarms(uno):
    run(uno, sbi(EEMPE), out_eecr(uno, 0), sbi(EEPE))
    assert not busy(uno)


def test_setting_another_bit_does_not_move_the_window(uno):
    """`sbi` reads the whole of EECR and stores it, EEMPE's one included."""
    run(uno, sbi(EEMPE), sbi(EERIE), sbi(EEPE))
    assert busy(uno)
    finish(uno)
    run(uno, sbi(EEMPE), NOP, NOP, sbi(EERIE), NOP, sbi(EEPE))
    assert not busy(uno)


def test_eempe_can_be_set_while_a_write_is_ending(uno):
    start_write(uno, 1, 0x11)
    run(uno, *[NOP] * (WRITE_STEPS - 3))
    uno.write_data(board.EEDR, 0x22)
    run(uno, sbi(EEMPE), NOP)
    assert not busy(uno)
    run(uno, sbi(EEPE))
    assert busy(uno)
    finish(uno)
    assert read(uno, 1) == 0x22


def test_a_write_under_way_cannot_be_disturbed(uno):
    write(uno, 2, 0x22)
    start_write(uno, 1, 0x11)
    point_at(uno, 2)
    assert uno.read_data(board.EEARL) == 1
    uno.write_data(board.EECR, WRITE_ONLY)
    assert uno.read_data(board.EECR) == EEPE, "the mode is held"
    uno.write_data(board.EEDR, 0x33)
    run(uno, sbi(EERE))
    assert uno.read_data(board.EEDR) == 0x33, "a read waits for the write"
    run(uno, sbi(EEMPE), sbi(EEPE))
    finish(uno)
    assert (read(uno, 1), read(uno, 2)) == (0x11, 0x22)


# --- the interrupt ------------------------------------------------------------


def enable(cpu, *, eeprom: bool, timer: bool) -> None:
    """Interrupts on, and an overflow waiting whether it is enabled or not."""
    cpu.write_data(board.EECR, EERIE if eeprom else 0)
    cpu.write_data(board.TIMSK0, 1 << board.TOV0 if timer else 0)
    cpu.write_data(board.TCCR0B, 1)  # one count an instruction
    while not cpu.read_data(board.TIFR0) & 1 << board.TOV0:
        run(cpu, NOP)
    cpu.write_data(SREG, 0x80)


def test_eeprom_ready_interrupts_whenever_nothing_is_being_written(uno):
    enable(uno, eeprom=True, timer=False)
    uno.write_program(board.EE_READY_VECTOR, RETI)
    run(uno, NOP)
    assert uno.pc == board.EE_READY_VECTOR
    assert uno.read_data(board.TIFR0) & 1 << board.TOV0, "not the timer's to clear"
    uno.step()
    assert uno.pc == 0
    uno.step()  # the one instruction `reti` protects
    uno.step()
    assert uno.pc == board.EE_READY_VECTOR, "it has no flag to clear, so it repeats"


def test_eeprom_ready_waits_for_the_write_and_for_both_enables(uno):
    start_write(uno, 0, 0)
    uno.write_data(board.EECR, EERIE)
    uno.write_data(SREG, 0x80)
    steps = 1
    while uno.pc != board.EE_READY_VECTOR:
        run(uno, NOP)
        steps += 1
        assert steps <= WRITE_STEPS + 1
    assert steps == WRITE_STEPS + 1, "the step after the last busy one"

    for control, sreg in ((0, 0x80), (EERIE, 0)):
        uno.write_data(board.EECR, control)
        uno.write_data(SREG, sreg)
        run(uno, NOP)
        assert uno.pc == 1, (control, sreg)


def test_the_timer_goes_first_when_both_are_waiting(uno):
    enable(uno, eeprom=True, timer=True)
    uno.write_program(board.TIMER0_OVF_VECTOR, RETI)
    run(uno, NOP)
    assert uno.pc == board.TIMER0_OVF_VECTOR
    assert not uno.read_data(board.TIFR0) & 1 << board.TOV0
    for _ in range(3):
        uno.step()
    assert uno.pc == board.EE_READY_VECTOR


def test_a_write_under_way_does_not_hold_back_a_later_vector(uno):
    """TWI's vector comes after EEPROM ready's."""
    start_write(uno, 0, 0)
    uno.write_data(board.EECR, EERIE)
    uno.write_data(board.TWCR, TWINT | TWSTA | TWEN | TWIE)
    uno.write_data(SREG, 0x80)
    run(uno, NOP)
    assert busy(uno)
    assert uno.pc == board.TWI_VECTOR


def test_eeprom_ready_goes_before_the_twi_when_both_are_waiting(uno):
    """The TWI's vector, 24, comes after EEPROM ready's, 22."""
    uno.write_data(board.EECR, EERIE)
    uno.write_data(board.TWCR, TWINT | TWSTA | TWEN | TWIE)
    uno.write_data(SREG, 0x80)
    run(uno, NOP)
    assert uno.pc == board.EE_READY_VECTOR
    uno.write_data(board.EECR, 0)
    uno.write_data(SREG, 0x80)
    run(uno, NOP)
    assert uno.pc == board.TWI_VECTOR, "which was waiting all along"


def test_an_interrupt_after_eempe_loses_the_write(uno):
    """Section 7.6.3's caution, and why `eeprom_write_byte` clears I first."""
    enable(uno, eeprom=False, timer=True)
    uno.write_data(SREG, 0)
    run(uno, sbi(EEMPE))
    uno.write_data(SREG, 0x80)
    run(uno, NOP)
    assert uno.pc == board.TIMER0_OVF_VECTOR
    run(uno, sbi(EEPE))
    assert not busy(uno)


def test_the_end_of_a_write_wakes_an_idle_sleep(uno):
    start_write(uno, 0, 0)
    uno.write_data(board.EECR, EERIE)
    uno.write_data(SMCR, 1)
    uno.write_data(SREG, 0x80)
    run(uno, SLEEP)
    for _ in range(WRITE_STEPS):
        if uno.pc == board.EE_READY_VECTOR:
            break
        uno.step()
    assert uno.pc == board.EE_READY_VECTOR
    assert not busy(uno)


def test_a_sleep_during_a_write_is_refused_with_eerie_or_i_off(uno):
    """The write will end, and with either one off nothing wakes for it."""
    start_write(uno, 0, 0)
    uno.write_data(SMCR, 1)
    for control, sreg in ((0, 0x80), (EERIE, 0)):
        uno.write_data(board.EECR, control)
        uno.write_data(SREG, sreg)
        with pytest.raises(abi.Unimplemented, match="0x9588"):
            run(uno, SLEEP)
        assert busy(uno), (control, sreg)


# --- what outlives what -------------------------------------------------------


def test_the_cells_survive_a_reset_and_the_registers_do_not(uno):
    write(uno, 0x105, 0x5A)
    uno.write_data(board.EECR, EERIE)
    uno.reset()
    for register in (board.EECR, board.EEDR, board.EEARL, board.EEARH):
        assert uno.read_data(register) == 0
    assert read(uno, 0x105) == 0x5A


def test_a_reset_during_a_write_finishes_it(uno):
    """After a long run, so that a deadline left over from before the reset
    would still be ahead of the clock the reset zeroed."""
    run(uno, *[NOP] * 1000)
    start_write(uno, 3, 0x5A)
    uno.reset()
    assert not busy(uno)
    assert read(uno, 3) == 0x5A


def test_a_reset_closes_the_window(uno):
    run(uno, sbi(EEMPE))
    uno.reset()
    run(uno, sbi(EEPE))
    assert not busy(uno)


def test_another_program_in_the_same_machine_finds_the_cells(uno):
    write(uno, 7, 0x5A)
    machine.blank(uno)
    machine.write(uno, 0, bytes(4))
    assert read(uno, 7) == 0x5A


def test_configuring_the_machine_again_leaves_no_eeprom(uno):
    write(uno, 7, 0x5A)
    uno.configure(uno.program_words, uno.data_bytes)
    uno.write_data(board.EECR, 0xFF)
    assert uno.read_data(board.EECR) == 0xFF, "a plain byte again"
    uno.map_eeprom(**MAPPING)
    assert read(uno, 7) == 0xFF


def test_each_load_is_a_new_uno_with_an_erased_eeprom():
    """The decision `webui/boards/atmega328p.py` states, held where the page
    loads a program."""
    for _ in range(2):
        with api.load_firmware(BOARD, bytes(4), base=0) as session:
            assert read(session.cpu, 0) == 0xFF
            start_write(session.cpu, 0, 0x5A)
            session.cpu.reset()
            assert read(session.cpu, 0) == 0x5A


# --- what cannot be mapped ----------------------------------------------------


def test_mapping_again_makes_a_new_part(uno):
    """What the registers held before may name no cell of it."""
    write(uno, 0, 0x42)
    point_at(uno, 1023)
    uno.map_eeprom(**{**MAPPING, "size": 256})
    assert read(uno, 0) == 0xFF
    uno.map_eeprom(**MAPPING)
    point_at(uno, 1023)
    uno.map_eeprom(**{**MAPPING, "size": 256})
    assert uno.read_data(board.EEARH) == 0


def test_what_was_stored_before_mapping_does_not_hang_a_write(cpu):
    """EEPE was a plain byte until then, and nothing would have cleared it."""
    cpu.configure(program_words=board.PROGRAM_WORDS, data_bytes=board.DATA_BYTES)
    cpu.write_data(board.EECR, EEPE)
    cpu.write_data(board.EEARH, 0xFF)
    cpu.map_eeprom(**MAPPING)
    assert not busy(cpu)
    assert cpu.read_data(board.EEARH) == 0


def test_an_address_the_core_stores_to_directly_stays_inside(cpu):
    """SPH is one, and a reset puts the top of data memory in it."""
    cpu.configure(program_words=board.PROGRAM_WORDS, data_bytes=board.DATA_BYTES)
    cpu.map_eeprom(**{**MAPPING, "address_high": 0x5E, "size": 256})
    cpu.reset()  # leaves SP at the top of memory, so SPH is not zero
    assert cpu.read_data(0x5E) != 0
    cpu.write_data(board.EECR, EERE)
    assert cpu.read_data(board.EEDR) == 0xFF


def test_an_eeprom_that_cannot_be_mapped_is_refused(cpu):
    registers = ("control", "data", "address_low", "address_high")
    wrong = [{name: address} for name in registers
             # The last two are the right address once cut to 16 bits, which
             # is what ctypes does to them.
             for address in (cpu.data_bytes, MAPPING[name] + 0x10000,
                             MAPPING[name] - 0x10000)]
    wrong += [{one: MAPPING[other]}
              for one in registers for other in registers if one != other]
    wrong += [{"vector": vector} for vector in (-1, cpu.program_words, 1 << 32)]
    wrong += [{name: count} for name in ("write_steps", "split_steps", "size")
              for count in (-1, 0, 1 << 32)]
    wrong += [{"size": size} for size in (1000, 0x20000)]
    for change in wrong:
        with pytest.raises(abi.AbiError):
            cpu.map_eeprom(**{**MAPPING, **change})
    cpu.write_data(board.EECR, EEPE)
    assert cpu.read_data(board.EECR) == EEPE, "nothing was mapped"


# --- on the board -------------------------------------------------------------


def test_a_write_on_the_uno_takes_3_4_ms(cpu):
    board.install(cpu)
    start_write(cpu, 0, 0)
    before = cpu.executed() - 1  # the `sbi` that started it
    for _ in range(board.F_CPU_HZ // 100):
        if not busy(cpu):
            break
        run(cpu, NOP)
    assert (cpu.executed() - before) / board.F_CPU_HZ == pytest.approx(3.4e-3)


def test_a_compiled_sketch_writes_twice_reads_both_and_carries_on():
    """OH-441's Done-when. The second write is the one that never returned."""
    image, _ = compile_sketch(SKETCH, SERIAL_SOURCES, ("EEPROM",))
    with api.load_firmware(BOARD, image, base=0) as session:
        for _ in range(3 * board.EEPROM_WRITE_STEPS):
            session.step()
        assert session.cpu.usart_output() == b"255\r\n42\r\n7\r\n"
        assert api.pin_levels(session.runtime, session.cpu)["13"] == "high"
