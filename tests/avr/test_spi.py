# OpenHardware — the SPI as a master, and what came back on MISO.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-443. SPDR and SPSR used to be stored bytes, so `SPI.transfer` stored its
# byte and waited forever for SPIF. All but the last test run instructions
# assembled below and need no toolchain; the last builds a real sketch.

import pathlib

import pytest

from core.avr import abi
from webui import api
from webui.boards import atmega328p as board

SPE, MSTR, DORD = 1 << board.SPE, 1 << board.MSTR, 1 << 5
MASTER = SPE | MSTR

#: `iom328p.h:298-300`: SPI2X 0, WCOL 6, SPIF 7.
SPI2X, WCOL, SPIF = 1 << 0, 1 << 6, 1 << 7

SPL, SPH = 0x5D, 0x5E

MISO = board.HEADER["12"]
MISO_BIT = 1 << MISO[1]
R16 = 16

SKETCH = pathlib.Path(__file__).parent / "arduino" / "spi.cpp"

#: Enough for `setup()` to finish: the sketch prints `done` well inside it.
BUDGET = 50_000


@pytest.fixture
def uno(cpu):
    """The `cpu` fixture as the board maps it, with the SPI a master."""
    board.install(cpu)
    cpu.write_data(board.SPCR, MASTER)
    return cpu


def run(cpu, *words: int) -> None:
    """Execute one instruction from word 0."""
    for address, word in enumerate(words):
        cpu.write_program(address, word)
    cpu.pc = 0
    cpu.step()


def store(cpu, address: int, value: int) -> None:
    cpu.set_reg(R16, value)
    run(cpu, 0x9200 | R16 << 4, address)  # sts


def load_by_lds(cpu, address: int) -> int:
    run(cpu, 0x9000 | R16 << 4, address)
    return cpu.reg(R16)


def load_by_in(cpu, address: int) -> int:
    io = address - abi.IO_BASE
    run(cpu, 0xB000 | (io & 0x30) << 5 | R16 << 4 | io & 0x0F)
    return cpu.reg(R16)


def load_by_ld(cpu, address: int) -> int:
    cpu.set_reg(26, address & 0xFF)
    cpu.set_reg(27, address >> 8)
    run(cpu, 0x900C | R16 << 4)  # ld r16, X
    return cpu.reg(R16)


def load_by_ldd(cpu, address: int) -> int:
    cpu.set_reg(28, (address - 1) & 0xFF)
    cpu.set_reg(29, (address - 1) >> 8)
    run(cpu, 0x8009 | R16 << 4)  # ldd r16, Y+1
    return cpu.reg(R16)


def load_by_pop(cpu, address: int) -> int:
    cpu.write_data(SPL, address - 1)
    cpu.write_data(SPH, 0)
    run(cpu, 0x900F | R16 << 4)
    return cpu.reg(R16)


LOADS = (load_by_lds, load_by_in, load_by_ld, load_by_ldd, load_by_pop)


def complete(cpu) -> bool:
    """SPIF, read the way a debugger does, which must not clear it."""
    return bool(cpu.read_data(board.SPSR) & SPIF)


def test_a_store_to_spdr_sends_the_byte_and_sets_spif(uno):
    assert not complete(uno)
    for value in (0xA5, 0x00, 0xA5):
        store(uno, board.SPDR, value)
        assert complete(uno)
    assert board.spi_output(uno) == bytes([0xA5, 0x00, 0xA5])


def test_nothing_is_sent_unless_the_spi_is_an_enabled_master(uno):
    uno.drive_port(board.PINB, driven=MISO_BIT, levels=MISO_BIT)
    store(uno, board.SPDR, 0x11)
    load_by_lds(uno, board.SPSR)
    load_by_lds(uno, board.SPDR)
    for control in (0, SPE, MSTR):
        uno.write_data(board.SPCR, control)
        store(uno, board.SPDR, 0xA5)
        assert not complete(uno), control
        assert uno.read_data(board.SPDR) == 0xFF, "the last byte received"
    assert board.spi_output(uno) == b"\x11"


def test_spif_clears_on_an_access_to_spdr_after_a_load_of_spsr(uno):
    """In that order, by every instruction that can load either."""
    for load in LOADS:
        store(uno, board.SPDR, 0xA5)
        load(uno, board.SPDR)
        assert complete(uno), f"{load.__name__}: SPSR had not been loaded"
        assert load(uno, board.SPSR) & SPIF, load.__name__
        assert complete(uno), f"{load.__name__}: SPDR had not been accessed"
        load(uno, board.SPDR)
        assert not complete(uno), load.__name__


def test_sbis_loads_spsr_where_it_can_reach_it(uno):
    """It cannot on this chip: SPSR is IO 0x2D and `sbis` stops at 0x1F."""
    status = abi.IO_BASE + 1
    uno.map_spi(control=board.SPCR, status=status, data=board.SPDR,
                miso_pin=board.PINB, miso_bit=MISO[1],
                vector=board.SPI_VECTOR)
    store(uno, board.SPDR, 0xA5)
    run(uno, 0x9B00 | 1 << 3 | 7)  # sbis 1, 7
    load_by_lds(uno, board.SPDR)
    assert not uno.read_data(status) & SPIF


def test_a_store_to_spdr_is_the_access_too(uno):
    """Seen with the SPI off, because on it the store sets SPIF again."""
    store(uno, board.SPDR, 0xA5)
    load_by_lds(uno, board.SPSR)
    uno.write_data(board.SPCR, 0)
    store(uno, board.SPDR, 0x5A)
    assert not complete(uno)


def test_a_load_of_spsr_before_the_transfer_does_not_count(uno):
    load_by_lds(uno, board.SPSR)
    store(uno, board.SPDR, 0xA5)
    load_by_lds(uno, board.SPDR)
    assert complete(uno)


def test_a_load_of_spsr_counts_for_one_transfer(uno):
    """The store that clears one SPIF starts the transfer that sets the next,
    and that one is unseen."""
    store(uno, board.SPDR, 1)
    load_by_lds(uno, board.SPSR)
    store(uno, board.SPDR, 2)
    load_by_lds(uno, board.SPDR)
    assert complete(uno)


def test_reading_through_the_abi_clears_nothing(uno):
    store(uno, board.SPDR, 0xA5)
    for _ in range(2):
        uno.read_data(board.SPSR)
        uno.read_data(board.SPDR)
    assert complete(uno)
    load_by_lds(uno, board.SPDR)
    assert complete(uno), "and does not stand in for the program's load"


def test_the_byte_received_is_the_level_on_miso(uno):
    """The four states of the pin, in either bit order, and DDRB4 changes
    none of them."""
    high, low = (MISO_BIT, MISO_BIT), (MISO_BIT, 0)
    undriven = (0, MISO_BIT)
    for order in (0, DORD):
        uno.write_data(board.SPCR, MASTER | order)
        for direction in (0, MISO_BIT):
            uno.write_data(board.DDRB, direction)
            for (driven, levels), pull_up, received in (
                (high, 0, 0xFF),
                (low, MISO_BIT, 0x00),
                (undriven, MISO_BIT, 0xFF),
                (undriven, 0, 0x00),
            ):
                uno.write_data(board.PORTB, pull_up)
                uno.drive_port(board.PINB, driven=driven, levels=levels)
                store(uno, board.SPDR, 0xA5)
                assert load_by_lds(uno, board.SPDR) == received, (
                    order, direction, driven, levels, pull_up)


def test_miso_is_one_pin_and_the_rest_of_the_port_is_not(uno):
    uno.drive_port(board.PINB, driven=0xFF, levels=0xFF & ~MISO_BIT)
    store(uno, board.SPDR, 0xA5)
    assert load_by_lds(uno, board.SPDR) == 0x00


def test_a_store_to_spsr_changes_spi2x_only(uno):
    store(uno, board.SPSR, 0xFF)
    assert uno.read_data(board.SPSR) == SPI2X
    store(uno, board.SPDR, 0xA5)
    store(uno, board.SPSR, 0)
    assert uno.read_data(board.SPSR) == SPIF
    store(uno, board.SPSR, WCOL | SPI2X)
    assert uno.read_data(board.SPSR) == SPIF | SPI2X


def test_reset_forgets_the_bytes_and_keeps_the_mapping(uno):
    store(uno, board.SPDR, 0xA5)
    uno.reset()
    assert board.spi_output(uno) == b""
    uno.write_data(board.SPCR, MASTER)
    store(uno, board.SPDR, 0x5A)
    assert board.spi_output(uno) == b"\x5a"


def test_a_watchdog_restart_clears_spif_and_keeps_the_bytes(uno):
    """The registers go back to zero; what was sent has been sent."""
    uno.map_watchdog(control=board.WDTCSR, status=board.MCUSR,
                     vector=board.WDT_VECTOR, instructions=100)
    store(uno, board.SPDR, 0xA5)
    load_by_lds(uno, board.SPSR)
    uno.write_program(0x100, 0xCFFF)  # rjmp .-2
    uno.pc = 0x100
    uno.write_data(board.WDTCSR, 0x18)  # WDCE and WDE, then WDE alone
    uno.write_data(board.WDTCSR, 0x08)
    for _ in range(200):
        uno.step()
        if uno.pc == 0:
            break
    assert uno.pc == 0, "the watchdog did not restart it"
    assert not complete(uno)
    assert board.spi_output(uno) == b"\xa5"
    uno.write_data(board.SPCR, MASTER)
    store(uno, board.SPDR, 0x5A)
    load_by_lds(uno, board.SPDR)
    assert complete(uno), "SPSR was loaded before the restart, not after it"
    assert board.spi_output(uno) == b"\xa5\x5a"


def test_a_mapping_that_cannot_work_is_refused(uno):
    good = {"control": board.SPCR, "status": board.SPSR, "data": board.SPDR,
            "miso_pin": board.PINB, "miso_bit": 4, "vector": board.SPI_VECTOR}
    outside = uno.data_bytes
    for bad in (
        {"control": outside}, {"status": outside}, {"data": outside},
        {"control": 0x1_0000 + board.SPCR}, {"control": -1},
        {"miso_pin": 0x1_0000 + board.PINB}, {"miso_pin": board.DDRB},
        {"miso_bit": 8}, {"miso_bit": 0x104}, {"miso_bit": -1},
        {"control": board.SPSR}, {"status": board.SPDR},
        {"data": board.SPCR},
        {"vector": uno.program_words}, {"vector": -1},
        {"vector": 0x1_0000_0000 + board.SPI_VECTOR},
    ):
        with pytest.raises(abi.AbiError):
            uno.map_spi(**good | bad)
    store(uno, board.SPDR, 0xA5)
    assert board.spi_output(uno) == b"\xa5", "the mapping there was is kept"


def test_mapping_it_again_starts_from_nothing(uno):
    store(uno, board.SPDR, 0xA5)
    uno.write_data(board.SPSR, WCOL | SPIF)
    uno.map_spi(control=board.SPCR, status=board.SPSR, data=board.SPDR,
                miso_pin=board.PINB, miso_bit=MISO[1],
                vector=board.SPI_VECTOR)
    assert uno.read_data(board.SPSR) == 0
    assert board.spi_output(uno) == b""


def test_configure_drops_the_spi_with_the_ports(uno):
    uno.configure(program_words=board.PROGRAM_WORDS,
                  data_bytes=board.DATA_BYTES)
    uno.write_data(board.SPCR, MASTER)
    store(uno, board.SPDR, 0xA5)
    assert uno.read_data(board.SPDR) == 0xA5, "a plain byte of data again"
    assert board.spi_output(uno) == b""
    with pytest.raises(abi.AbiError):
        uno.map_spi(control=board.SPCR, status=board.SPSR, data=board.SPDR,
                    miso_pin=board.PINB, miso_bit=MISO[1],
                    vector=board.SPI_VECTOR)


def test_the_header_says_which_pads_the_spi_holds(uno):
    """PB2 to PB5 all outputs and all high in PORTB, so `high` is a pad still
    the port's; then all inputs, where no peripheral drives anything."""
    pads = ("10", "11", "12", "13")
    for control, outputs in (
        (0, ("high", "high", "high", "high")),
        (MSTR, ("high", "high", "high", "high")),
        (MASTER, ("high", "unknown", "input", "unknown")),
        (SPE, ("input", "input", "unknown", "input")),
    ):
        uno.write_data(board.SPCR, control)
        for direction, expected in ((0xFF, outputs), (0, ("input",) * 4)):
            uno.write_data(board.DDRB, direction)
            uno.write_data(board.PORTB, 0xFF)
            states = board.pin_states(uno)
            assert tuple(states[pad] for pad in pads) == expected, (
                control, direction)
            assert states["9"] == ("high" if direction else "input")


def test_an_arduino_sketch_transfers_bytes_and_reads_miso():
    compiler = pytest.importorskip("webui.compile")
    try:
        built = compiler.build("Arduino Uno", SKETCH.read_text("utf-8"))
    except compiler.ToolchainMissing as exc:
        pytest.skip(str(exc))
    assert built.ok, built.diagnostics
    for wired, received in ((True, 255), (False, 0)):
        with api.load_firmware("Arduino Uno", built.image, base=0) as session:
            board.drive_gpio(session.cpu, {MISO: wired})
            for _ in range(BUDGET):
                session.step()
            printed = board.uart0_output(session.cpu)
            sent = board.spi_output(session.cpu)
        assert printed == b"%d\r\n" % received * 4 + b"done\r\n"
        assert sent == bytes([0xA5, 1, 2, 3])
