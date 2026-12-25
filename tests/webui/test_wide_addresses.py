# OpenHardware - an address past 32 bits is refused, not cut to its low half.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""An address a 32-bit core cannot have, to the page (OH-562).

ctypes passes only the low 32 bits of an int given for a `uint32_t`, and says
nothing. The Cortex-M and RISC-V bindings handed it whatever they were given,
so an image posted at 0x110000100 loaded at 0x10000100 and the board ran it.

Each address here is a real one with bits above the 32nd added, or taken away
to leave it below zero: the core would answer every one of them as the real
one, which each test first shows does answer.

**Each test names one core**, because the fix is in two files. The Cortex-M
half is in; the RISC-V tests are `xfail(strict=True)` while
`core/riscv32/abi.py` is OH-161's to edit. Strict, so that half's fix fails
here until it removes the marker.
"""

from __future__ import annotations

import base64

import pytest

from core.cortexm0 import abi as cortexm0
from core.riscv32 import abi as riscv32
from tests.webui.test_board_session_fault import (
    BOARDS,
    call,
    image_of,
    library,
    live_server,
)

__all__ = ["live_server"]

M0_BOARD, RV_BOARD = BOARDS

#: Until `core/riscv32/abi.py` is this ticket's to edit.
UNFIXED = pytest.mark.xfail(
    strict=True,
    reason="OH-562: the riscv32 binding still lets ctypes cut an address to "
           "32 bits; core/riscv32/abi.py is OH-161's")

#: A region, and a register, a stream, an input and three devices outside it.
RAM, REGISTER, STREAM, INPUT, FIFO, SAMPLER, BELL = (
    0x20000000, 0x40000000, 0x40000010, 0x40000020, 0x40000030, 0x40000040,
    0x40000050)
WORD = 0x12345678


def cut_to(address: int) -> tuple[int, ...]:
    """Addresses no 32-bit core has, whose low 32 bits are `address`."""
    return (address + (1 << 32), address + (1 << 63), address - (1 << 32))


def machine(core):
    """A core with one word of `RAM` written, one byte sent to `STREAM`."""
    library(core)
    cpu = core.Cpu()
    cpu.add_region(RAM, 0x1000)
    cpu.write_word(RAM, WORD)
    cpu.map_register(REGISTER, 1)
    cpu.map_stream(STREAM, enable=REGISTER, enable_mask=1)
    cpu.write_word(STREAM, ord("A"))
    return cpu


def memory_calls(cpu) -> tuple:
    return (
        cpu.read_word,
        lambda at: cpu.write_word(at, WORD),
        lambda at: cpu.read_block(at, 4),
        lambda at: cpu.write_block(at, WORD.to_bytes(4, "little")),
    )


def refuses_what_ctypes_would_cut(calls, address: int, error) -> None:
    """Each call answers at `address`, and raises `error` naming each address
    that has only its low 32 bits in common with it."""
    for number, ask in enumerate(calls):
        ask(address)
        for wide in cut_to(address):
            with pytest.raises(error, match=f"0x{wide:08x}"):
                ask(wide)
                pytest.fail(f"call {number} answered {wide:#x}")


def questions_answer_no(cpu) -> None:
    """`in_range`, `is_mapped` and `stream` have an answer for an address
    that is not there, so they give it rather than raise."""
    assert cpu.in_range(RAM, 4) and cpu.is_mapped(REGISTER)
    assert cpu.stream(STREAM) == b"A"
    for wide in cut_to(RAM):
        assert not cpu.in_range(wide, 4), hex(wide)
    for size in cut_to(4):
        assert not cpu.in_range(RAM, size), hex(size)
    for wide in cut_to(REGISTER):
        assert not cpu.is_mapped(wide), hex(wide)
    for wide in cut_to(STREAM):
        assert cpu.stream(wide) == b"", hex(wide)


def test_the_cortexm0_binding_refuses_an_address_past_32_bits():
    with machine(cortexm0) as cpu:
        refuses_what_ctypes_would_cut(
            (*memory_calls(cpu),
             lambda at: cpu.write_halfword(at, WORD & 0xFFFF)),
            RAM, cortexm0.MemoryFault)
        questions_answer_no(cpu)
        cpu.map_input(INPUT, out=REGISTER, enable=REGISTER, pad_base=REGISTER,
                      pad_stride=4, pads=1, connect_mask=0, connect_value=0,
                      pull_mask=0, pull_up_value=0)
        refuses_what_ctypes_would_cut(
            (lambda at: cpu.drive_input(at, driven=1, levels=1),),
            INPUT, cortexm0.AbiError)


@UNFIXED
def test_the_riscv32_binding_refuses_an_address_past_32_bits():
    with machine(riscv32) as cpu:
        refuses_what_ctypes_would_cut(
            (*memory_calls(cpu), cpu.peek_word), RAM, riscv32.MemoryFault)
        questions_answer_no(cpu)
        cpu.map_input(INPUT, out=REGISTER, enable=REGISTER, pad_base=REGISTER,
                      pad_stride=4, pads=1, input_enable=1, pull_up=2,
                      pull_down=4)
        cpu.map_fifo(FIFO, enable=REGISTER, enable_mask=1)
        with pytest.raises(riscv32.MemoryFault, match="holds nothing to read"):
            cpu.read_word(FIFO)
        with pytest.raises(riscv32.MemoryFault, match="outside the modelled"):
            cpu.read_word(FIFO + (1 << 32))  # and not that refusal's reason
        cpu.map_sampler(SAMPLER, value=0, start_mask=1, key_mask=2,
                        result=REGISTER, status=REGISTER, done_mask=1,
                        enable=REGISTER, enable_mask=1)
        cpu.map_doorbell(BELL, value=0, ring_mask=1)
        for address, ask in (
                (INPUT, lambda at: cpu.drive_input(at, driven=1, levels=1)),
                (FIFO, lambda at: cpu.hold_readable(at, b"A")),
                (SAMPLER, lambda at: cpu.hold_samples(at, {0: 1})),
                (BELL, lambda at: cpu.on_ring(at, lambda *_: None))):
            refuses_what_ctypes_would_cut((ask,), address, riscv32.AbiError)
        cpu.write_word(FIFO, ord("B"))
        for wide in cut_to(FIFO):
            assert cpu.take_written(wide) == b"", hex(wide)
        assert cpu.take_written(FIFO) == b"B"


def refused_load(server: str, board, **addresses: int) -> str:
    """The detail of the 400 that `board`'s own image gets at `addresses`,
    once the same image has loaded at the board's own base."""
    name, path, base, core, _ = board
    library(core)
    body = {"board": name, "image": base64.b64encode(image_of(path)).decode()}
    status, report = call(server, "/api/board/load", {**body, "base": hex(base)})
    assert status == 200, report
    asked = {"base": base, **addresses}
    status, report = call(server, "/api/board/load", {
        **body, **{key: hex(value) for key, value in asked.items()}})
    assert status == 400, (status, report)
    return str(report)


def test_an_rp2040_board_refuses_an_image_past_32_bits(live_server):
    assert "0x110000100" in refused_load(live_server, M0_BOARD, base=0x110000100)


def test_an_rp2040_board_refuses_a_vector_table_past_32_bits(live_server):
    """Refused before the fix as well: the table is read out of the image,
    which has nothing at that address. Held so that it stays so."""
    assert "0x110000100" in refused_load(
        live_server, M0_BOARD, vector_table=0x110000100)


@UNFIXED
def test_an_esp32c3_board_refuses_an_image_past_32_bits(live_server):
    assert "0x142000000" in refused_load(live_server, RV_BOARD, base=0x142000000)


@UNFIXED
def test_an_esp32c3_board_refuses_a_vector_table_past_32_bits(live_server):
    """There is no table on this machine: `vector_table` is where to enter."""
    assert "0x142000000" in refused_load(
        live_server, RV_BOARD, vector_table=0x142000000)
