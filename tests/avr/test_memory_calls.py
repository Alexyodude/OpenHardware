# OpenHardware — the memory, register and PC calls of core/avr/abi.py, at the
# edges of what each reaches.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ctypes does not refuse an integer too wide for its argument: it keeps the low
# bits, so the core is asked about a different address and answers for that one.

import pytest

from core.avr import abi

#: The same location to ctypes, for an address it passes in this many bits.
DATA_CUTS = (0x10000, -0x10000, 1 << 32)
PROGRAM_CUTS = (1 << 32, -(1 << 32))


def test_a_data_address_outside_the_space_is_refused(cpu):
    cpu.write_data(0x100, 0x5A)
    outside = [0x100 + cut for cut in DATA_CUTS] + [cpu.data_bytes, 0xFFFF, -1]
    for address in outside:
        with pytest.raises(abi.MemoryFault, match="outside the 2304 bytes"):
            cpu.read_data(address)
        with pytest.raises(abi.MemoryFault, match="outside the 2304 bytes"):
            cpu.write_data(address, 7)
    assert cpu.read_data(0x100) == 0x5A


def test_an_io_address_outside_the_64_registers_is_refused(cpu):
    """A negative one reached the register file, just below them."""
    cpu.set_reg(31, 0xAB)
    for address in (-1, -0x20, 0x40, 0x10000):
        with pytest.raises(abi.MemoryFault, match="outside the 64 registers"):
            cpu.read_io(address)
        with pytest.raises(abi.MemoryFault, match="outside the 64 registers"):
            cpu.write_io(address, 7)
    assert cpu.reg(31) == 0xAB
    assert cpu.read_io(0x3F) == cpu.sreg


def test_a_program_address_outside_the_space_is_refused(cpu):
    cpu.write_program(3, 0x1234)
    outside = [3 + cut for cut in PROGRAM_CUTS] + [cpu.program_words, -1]
    for address in outside:
        with pytest.raises(abi.MemoryFault, match="outside the 16384 words"):
            cpu.read_program(address)
        with pytest.raises(abi.MemoryFault, match="outside the 16384 words"):
            cpu.write_program(address, 7)
        with pytest.raises(abi.MemoryFault, match="does not fit"):
            cpu.write_program_block(address, b"\x07\x00")
    assert cpu.read_program(3) == 0x1234


def test_a_value_too_wide_for_its_cell_is_refused_and_not_cut(cpu):
    cpu.write_data(0x100, 0xFF)
    cpu.write_program(3, 0xFFFF)
    for value in (0x100, 0x1FF, -1):
        with pytest.raises(abi.AbiError, match="does not fit in a byte"):
            cpu.write_data(0x100, value)
    for value in (0x10000, 0x1FFFF, -1):
        with pytest.raises(abi.AbiError, match="does not fit in a word"):
            cpu.write_program(3, value)
    assert cpu.read_data(0x100) == 0xFF
    assert cpu.read_program(3) == 0xFFFF


#: Register numbers there are none of. ctypes made the last four r0, r1, r0, r31.
NO_REGISTER = (-1, 32, 255, 256, 257, -256, -225)


def test_reading_a_register_there_is_none_of_is_refused(cpu):
    cpu.set_reg(0, 7)
    cpu.set_reg(31, 9)
    for index in NO_REGISTER:
        with pytest.raises(abi.AbiError, match="r0 to r31"):
            cpu.reg(index)
    assert (cpu.reg(0), cpu.reg(31)) == (7, 9)


def test_writing_a_register_there_is_none_of_is_refused(cpu):
    for index in NO_REGISTER:
        with pytest.raises(abi.AbiError, match="r0 to r31"):
            cpu.set_reg(index, 5)
    assert [cpu.reg(index) for index in range(32)] == [0] * 32


def test_a_register_value_wider_than_a_byte_is_refused(cpu):
    cpu.set_reg(2, 0x5A)
    for value in (0x100, 0x1FF, -1):
        with pytest.raises(abi.AbiError, match="does not fit in a register"):
            cpu.set_reg(2, value)
    assert cpu.reg(2) == 0x5A
    cpu.set_reg(2, 0xFF)
    assert cpu.reg(2) == 0xFF


def test_a_pc_wider_than_32_bits_is_refused(cpu):
    """Past the end of the program is allowed: the fetch is what refuses."""
    cpu.pc = 5
    for value in (1 << 32, (1 << 32) + 3, -1):
        with pytest.raises(abi.AbiError, match="does not fit in the PC"):
            cpu.pc = value
    assert cpu.pc == 5
    for value in (cpu.program_words, (1 << 32) - 1):
        cpu.pc = value
        assert cpu.pc == value


def test_configure_refuses_a_size_it_cannot_give(cpu):
    """Too small to hold SREG, past what a 16-bit address reaches, or cut."""
    cpu.write_data(0x100, 0x5A)
    refused = [(64, size) for size in (-1, 0, 0x5F, 0x10001, (1 << 32) + 0x900)]
    refused += [(size, 0x900) for size in (-1, (1 << 22) + 1, (1 << 32) + 64)]
    for program_words, data_bytes in refused:
        with pytest.raises(abi.AbiError, match="cannot size"):
            cpu.configure(program_words, data_bytes)
    assert (cpu.program_words, cpu.data_bytes) == (0x4000, 0x900)
    assert cpu.read_data(0x100) == 0x5A

    for size in (0x60, 0x10000):
        cpu.configure(64, size)
        assert cpu.data_bytes == size
        assert cpu.sp == size - 1
    cpu.configure(1 << 22, 0x900)
    assert cpu.program_words == 1 << 22


def test_the_core_itself_refuses_a_size_no_avr_has(cpu):
    """Asked past the binding, whose own check is the test above."""
    cpu.write_data(0x100, 0x5A)
    for sizes in ((64, 0), (64, 0x5F), (64, 0x10001), ((1 << 22) + 1, 0x900)):
        cpu._lib.avr_configure(cpu._handle, *sizes)
        assert (cpu.program_words, cpu.data_bytes) == (0x4000, 0x900)
    assert cpu.read_data(0x100) == 0x5A


def test_the_core_itself_refuses_an_index_past_r31(cpu):
    """Asked past the binding, whose own check keeps to 0 to 31."""
    cpu.set_reg(31, 0xAB)
    for index in range(32, 256):
        cpu.write_data(index, 0x77)
        assert cpu._lib.avr_reg(cpu._handle, index) == 0, index
        cpu._lib.avr_set_reg(cpu._handle, index, 0x12)
        assert cpu.read_data(index) == 0x77, index
    assert cpu.reg(31) == cpu._lib.avr_reg(cpu._handle, 31) == 0xAB


def test_a_machine_nobody_configured_has_an_sreg():
    """It had no data at all, and reading SREG ended the process."""
    with abi.Cpu() as cpu:
        assert cpu.data_bytes == 0x60
        cpu.reset()
        assert (cpu.sreg, cpu.sp) == (0, 0x5F)


def test_a_port_is_refused_before_configure_which_would_drop_it():
    with abi.Cpu() as cpu:
        with pytest.raises(abi.AbiError, match="after `configure`"):
            cpu.map_port(pin=0x23, direction=0x24, output=0x25)
