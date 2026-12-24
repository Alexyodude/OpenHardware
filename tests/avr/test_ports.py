# OpenHardware — PINx, which answers the level on the pins.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-435. PINx used to be a stored byte that nothing wrote, so every pin read
# low. These run on the bare core with instructions assembled below, so they
# need no toolchain; `test_arduino_sketch.py` reads pins from a real sketch.

import pytest

from core.avr import abi

#: PORTB of the ATmega328P, as DATA addresses, and PINB as `in` spells it.
PINB, DDRB, PORTB = 0x23, 0x24, 0x25
PINB_IO = PINB - abi.IO_BASE

R16 = 16


@pytest.fixture
def port(cpu):
    """The `cpu` fixture with port B mapped."""
    cpu.map_port(pin=PINB, direction=DDRB, output=PORTB)
    return cpu


def run(cpu, *words: int) -> None:
    """Execute one instruction from word 0."""
    for address, word in enumerate(words):
        cpu.write_program(address, word)
    cpu.pc = 0
    cpu.step()


def bit_op(opcode: int, bit: int) -> int:
    """`sbi`, `cbi`, `sbis` or `sbic` on PINB."""
    return opcode | PINB_IO << 3 | bit


SBI, CBI, SBIS, SBIC = 0x9A00, 0x9800, 0x9B00, 0x9900


def read_by_in(cpu) -> int:
    run(cpu, 0xB000 | (PINB_IO & 0x30) << 5 | R16 << 4 | PINB_IO & 0x0F)
    return cpu.reg(R16)


def read_by_lds(cpu) -> int:
    run(cpu, 0x9000 | R16 << 4, PINB)
    return cpu.reg(R16)


def read_by_ld(cpu) -> int:
    cpu.set_reg(26, PINB)
    cpu.set_reg(27, 0)
    run(cpu, 0x900C | R16 << 4)  # ld r16, X
    return cpu.reg(R16)


def skipped(cpu, opcode: int, bit: int) -> bool:
    """Whether a skip over a one-word instruction was taken."""
    run(cpu, bit_op(opcode, bit), 0x0000)
    return cpu.pc == 2


def read_by_sbis(cpu) -> int:
    return sum(skipped(cpu, SBIS, bit) << bit for bit in range(8))


def read_by_sbic(cpu) -> int:
    return sum((not skipped(cpu, SBIC, bit)) << bit for bit in range(8))


READS = (read_by_in, read_by_lds, read_by_ld, read_by_sbis, read_by_sbic)


def test_every_instruction_that_reads_a_pin_sees_its_level(port):
    """Every state a pin can be in, one to a bit, so no rule can stand in for
    another."""
    #                 bit: 7654 3210
    port.write_data(DDRB, 0b1111_0000)
    port.write_data(PORTB, 0b1100_1010)
    port.drive_port(PINB, driven=0b0101_0011, levels=0b0001_0001)
    # 7 output high; 6 output high though driven low; 5 output low; 4 output
    # low though driven high; 3 pulled up; 2 floating; 1 pulled up but driven
    # low; 0 driven high.
    for read in READS:
        assert read(port) == 0b1100_1001, read.__name__


def test_a_store_to_pinx_toggles_every_bit_written_and_no_other(port):
    port.write_data(DDRB, 0xFF)
    port.write_data(PORTB, 0b1010_1010)
    port.set_reg(R16, 0b0000_1111)
    run(port, 0xB800 | (PINB_IO & 0x30) << 5 | R16 << 4 | PINB_IO & 0x0F)  # out
    assert port.read_data(PORTB) == 0b1010_0101
    assert port.read_data(PINB) == 0b1010_0101, "PINB still reads the pins"


def test_sbi_on_pinx_toggles_one_bit_and_cbi_none(port):
    """With other pins high, which is what tells one bit from a read, an OR
    and a write back."""
    port.write_data(DDRB, 0xFF)
    port.write_data(PORTB, 0b1000_0011)
    run(port, bit_op(SBI, 5))
    assert port.read_data(PORTB) == 0b1010_0011
    run(port, bit_op(SBI, 5))
    assert port.read_data(PORTB) == 0b1000_0011
    for bit in range(8):
        run(port, bit_op(CBI, bit))
        assert port.read_data(PORTB) == 0b1000_0011, bit


def test_a_port_that_cannot_be_mapped_is_refused(port):
    good = {"pin": PINB, "direction": DDRB, "output": PORTB}
    for name, address in good.items():
        # The last two are the right address once cut to 16 bits, which is
        # what ctypes does to them.
        for wrong in (port.data_bytes, address + 0x10000, address - 0x10000):
            with pytest.raises(abi.AbiError):
                port.map_port(**{**good, name: wrong})
    for one, other in (("pin", "direction"), ("pin", "output"),
                       ("direction", "output")):
        with pytest.raises(abi.AbiError):
            port.map_port(**{**good, one: good[other]})


def test_driving_a_port_nobody_mapped_is_refused(port):
    for address in (DDRB, 0x26, PINB + 0x10000, PINB - 0x10000):
        with pytest.raises(abi.AbiError):
            port.drive_port(address, driven=1, levels=1)


def test_a_ninth_pin_is_refused(port):
    """Cut to a byte, 0x100 would say that nothing is wired."""
    for driven, levels in ((0x100, 0), (0, 0x100), (-1, 0), (0, -1)):
        with pytest.raises(abi.AbiError):
            port.drive_port(PINB, driven=driven, levels=levels)


def test_what_is_wired_survives_a_reset(port):
    """Resetting the chip does not unplug the button."""
    port.drive_port(PINB, driven=1, levels=1)
    port.write_data(PORTB, 0x80)
    port.reset()
    assert port.read_data(PINB) == 1, "the wire is there and the pull-up is not"


def test_mapping_again_or_resizing_forgets_what_was_wired(port):
    port.drive_port(PINB, driven=1, levels=1)
    port.map_port(pin=PINB, direction=DDRB, output=PORTB)
    assert port.read_data(PINB) == 0

    port.configure(port.program_words, port.data_bytes)
    with pytest.raises(abi.AbiError):
        port.drive_port(PINB, driven=1, levels=1)


def test_the_binding_and_the_library_agree_on_the_version(cpu):
    assert abi.ABI_VERSION == 11
    assert cpu._lib.avr_abi_version() == 11
