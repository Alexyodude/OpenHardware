# OpenHardware — the SPI's interrupt, taken and acknowledged.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-453. SPIE used to be a stored bit, so a sketch that sends its next byte
# from `ISR(SPI_STC_vect)` sent one and stopped. All but the last test drive the
# registers and need no toolchain; the last builds a real sketch.

import pathlib

import pytest

from core.avr import abi
from webui import api
from webui.boards import atmega328p as board

SPIE = 1 << 7
MASTER = 1 << board.SPE | 1 << board.MSTR
SPIF = 1 << 7
TWIE, TWEN, TWSTA, TWINT = 1 << 0, 1 << 2, 1 << 5, 1 << 7

SREG, SMCR = 0x5F, 0x53
I_FLAG = 1 << 7
SLEEP_ENABLE = 1 << 0
NOP, SLEEP = 0x0000, 0x9588
R16 = 16

SKETCH = pathlib.Path(__file__).parent / "arduino" / "spi_interrupt.cpp"

#: Enough for the sketch to print `done`, which it does well inside it.
BUDGET = 50_000


@pytest.fixture
def uno(cpu):
    """The board, with the SPI a master, its interrupt on, and I clear."""
    board.install(cpu)
    cpu.write_data(board.SPCR, MASTER | SPIE)
    return cpu


def step(cpu, *words: int, sreg: int = 0) -> int:
    """One step from word 0, where `words` are. The PC after it, which is the
    vector's if an interrupt was taken instead of them."""
    for address, word in enumerate(words or (NOP,)):
        cpu.write_program(address, word)
    cpu.write_data(SREG, sreg)
    cpu.pc = 0
    cpu.step()
    return cpu.pc


def load(cpu, address: int) -> int:
    """`lds`, because only the program's own load counts toward SPIF."""
    step(cpu, 0x9000 | R16 << 4, address)
    return cpu.reg(R16)


def complete(cpu) -> bool:
    return bool(cpu.read_data(board.SPSR) & SPIF)


def test_the_vector_needs_spif_spie_and_i(uno):
    for sent, enable, sreg in ((False, SPIE, I_FLAG), (True, 0, I_FLAG),
                               (True, SPIE, 0), (True, SPIE, I_FLAG)):
        if sent:
            uno.write_data(board.SPDR, 0xA5)
        uno.write_data(board.SPCR, MASTER | enable)
        due = bool(sent and enable and sreg)
        assert step(uno, sreg=sreg) == (board.SPI_VECTOR if due else 1), (
            sent, enable, sreg)
        assert complete(uno) == (sent and not due)
    assert not uno.sreg & I_FLAG


def test_timer_0_goes_before_it_and_the_twi_after(uno):
    """In the order of the vectors, each passed over still due."""
    uno.write_data(board.TWCR, TWINT | TWEN | TWSTA | TWIE)
    uno.write_data(board.SPDR, 0xA5)
    uno.write_data(board.TIMSK0, 1 << board.TOV0)
    uno.write_data(board.TCCR0B, 3)  # a count each INSTRUCTIONS_PER_TICK
    for _ in range(256 * board.INSTRUCTIONS_PER_TICK):
        step(uno)
    assert uno.read_data(board.TIFR0) & 1 << board.TOV0
    assert [step(uno, sreg=I_FLAG) for _ in range(3)] == [
        board.TIMER0_OVF_VECTOR, board.SPI_VECTOR, board.TWI_VECTOR]


def test_writing_a_one_to_spif_does_not_take_the_interrupt_back(uno):
    """SPIF is read-only, unlike the timers' flags, which that clears."""
    uno.write_data(board.SPDR, 0xA5)
    uno.write_data(board.SPSR, 0xFF)
    assert complete(uno)
    assert step(uno, sreg=I_FLAG) == board.SPI_VECTOR


def test_a_load_of_spsr_does_not_outlive_the_vector(uno):
    """A handler's store to SPDR starts a transfer whose SPIF is unseen, so
    the load of SPDR after it leaves that interrupt due."""
    uno.write_data(board.SPDR, 1)
    assert load(uno, board.SPSR) & SPIF
    assert step(uno, sreg=I_FLAG) == board.SPI_VECTOR
    uno.write_data(board.SPDR, 2)
    load(uno, board.SPDR)
    assert step(uno, sreg=I_FLAG) == board.SPI_VECTOR


def test_an_interrupt_already_due_ends_a_sleep(uno):
    uno.write_data(board.SPDR, 0xA5)
    uno.write_data(SMCR, SLEEP_ENABLE)
    uno.write_program(1, SLEEP)
    assert step(uno, 0x9478) == 1  # sei
    uno.step()
    assert uno.pc == 2, "the instruction after `sei` runs first"
    uno.write_program(board.SPI_VECTOR, NOP)
    uno.step()
    uno.step()
    assert uno.pc == board.SPI_VECTOR + 1, "awake, and in the handler"


def test_spie_alone_does_not_make_a_sleep_one_that_ends(uno):
    """No transfer is under way, so nothing would set SPIF."""
    uno.write_data(SMCR, SLEEP_ENABLE)
    with pytest.raises(abi.Unimplemented):
        step(uno, SLEEP, sreg=I_FLAG)


def test_configure_drops_the_interrupt(uno):
    """SPSR and SPCR are plain bytes again, so nothing in them asks for one."""
    uno.configure(program_words=board.PROGRAM_WORDS,
                  data_bytes=board.DATA_BYTES)
    uno.write_data(board.SPCR, MASTER | SPIE)
    uno.write_data(board.SPSR, SPIF)
    assert complete(uno)
    assert step(uno, sreg=I_FLAG) == 1


def test_an_arduino_sketch_sends_each_byte_from_its_handler():
    compiler = pytest.importorskip("webui.compile")
    try:
        built = compiler.build("Arduino Uno", SKETCH.read_text("utf-8"))
    except compiler.ToolchainMissing as exc:
        pytest.skip(str(exc))
    assert built.ok, built.diagnostics
    with api.load_firmware("Arduino Uno", built.image, base=0) as session:
        for _ in range(BUDGET):
            session.step()
        printed = board.uart0_output(session.cpu)
        sent = board.spi_output(session.cpu)
    assert sent == bytes([0x01, 0xA5, 0x5A, 0x3C]), "`setup`'s, then three"
    assert printed == b"done\r\n"
