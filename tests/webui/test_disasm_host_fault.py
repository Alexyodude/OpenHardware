# OpenHardware - a host fault inside a disassembler's read is the listing's.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""A fault on the host while a disassembler reads the image (OH-303).

`disassemble_range` in `core/cortexm0/disasm.py` and `core/riscv32/disasm.py`
reads an instruction at a time and stops at the first read off the end of a
region, which the binding says with `MemoryFault`. Both used to wrap the read
in `except Exception`, which also takes the `OSError` ctypes raises for a
fault inside the core's own read -- so a core that broke while being read
showed a short listing, no fault, and a board still `running`. Neither
binding's `read_block` raises `HostFault` today (only a step builds one); it
is held here too, defensively, because `state` answers it alongside `OSError`.

OH-230 made `BoardSession.state` answer `(OSError, HostFault)` from the
listing with `present: false`, a `listing` entry in `faults`, and the board
stopped as faulted. `test_a_listing_that_faults_says_so_where_the_listing_is`
in `test_board_state_fault.py` reaches that path only by replacing
`disassemble_range` whole; these reach it through the read.

**One test per core**, because the fix came in two halves. The Cortex-M one is
in; the RISC-V tests are `xfail(strict=True)` while `core/riscv32/disasm.py`
is OH-161's to edit. Strict, so that half's fix fails here until it removes
the marker.
"""

from __future__ import annotations

import pytest

from core.cortexm0 import abi as m0_abi
from core.cortexm0 import disasm as m0_disasm
from core.riscv32 import abi as rv_abi
from core.riscv32 import disasm as rv_disasm

from tests.webui.test_board_session_fault import BOARDS, READING, name_of
from tests.webui.test_board_state_fault import (
    FAULTED, call, faulted_state, fault_read, live_server, loaded, sections)

__all__ = ["live_server"]

#: A two-byte instruction on each core, and a four-byte one's low half.
MOVS, C_LI, ADDI_LOW = 0x2001, 0x4505, 0x0513

#: Until `core/riscv32/disasm.py` is this ticket's to edit.
UNFIXED = pytest.mark.xfail(
    strict=True,
    reason="OH-303: the riscv32 disassembler still catches every exception "
           "from read_block; core/riscv32/disasm.py is OH-161's")


class Memory:
    """A core's `read_block` over `size` bytes of one repeated halfword, and
    whatever `fault` is past them -- a region's end, or the host's fault."""

    def __init__(self, halfword: int, size: int, fault: Exception) -> None:
        self.data = halfword.to_bytes(2, "little") * (size // 2)
        self.fault = fault

    def read_block(self, address: int, length: int) -> bytes:
        if address + length > len(self.data):
            raise self.fault
        return self.data[address:address + length]


def host_faults(abi) -> tuple[Exception, ...]:
    """The bare `OSError` ctypes raises around a read that faulted on the
    host -- what reaches a disassembler today -- and the binding's own
    `HostFault`, which `state` answers too and a read could raise later."""
    return (OSError(READING),
            abi.HostFault(f"faulted on the host: {READING}", 0, (), None))


def raises_each_host_fault(disasm, abi, halfword: int, size: int) -> None:
    """One instruction over `size` readable bytes, faulted past them."""
    for fault in host_faults(abi):
        with pytest.raises(type(fault)):
            disasm.disassemble_range(Memory(halfword, size, fault), 0, 1)


def test_a_read_off_the_end_of_a_region_still_ends_the_listing():
    """The behaviour the fix must keep: the binding's `MemoryFault` is the end
    of a region, and the listing is what came before it."""
    for disasm, abi, halfword, size, listed in (
            (m0_disasm, m0_abi, MOVS, 6, [0, 2, 4]),
            (rv_disasm, rv_abi, C_LI, 6, [0, 2, 4]),
            # Cut off by the end: its low half reads and its whole word does not.
            (rv_disasm, rv_abi, ADDI_LOW, 2, [])):
        memory = Memory(halfword, size, abi.MemoryFault("leaves the memory"))
        lines = disasm.disassemble_range(memory, 0, 8)
        assert [line.address for line in lines] == listed, disasm.__name__


# Each disassembler reads twice for some instructions and each read has its
# own `except`, so each is faulted alone. First, an instruction's first read.


def test_a_host_fault_in_the_first_read_is_raised_on_cortexm0():
    """With no byte readable, the first read faults before any pair does."""
    raises_each_host_fault(m0_disasm, m0_abi, MOVS, 0)


@UNFIXED
def test_a_host_fault_in_the_first_read_is_raised_on_riscv32():
    raises_each_host_fault(rv_disasm, rv_abi, C_LI, 0)


def test_a_host_fault_in_the_second_read_is_raised_on_cortexm0():
    """The halfword after the one `movs` that is readable: the pair's read."""
    raises_each_host_fault(m0_disasm, m0_abi, MOVS, 2)


@UNFIXED
def test_a_host_fault_in_the_second_read_is_raised_on_riscv32():
    """`addi a0, x0, 1`: its low half is readable, its whole word is not."""
    raises_each_host_fault(rv_disasm, rv_abi, ADDI_LOW, 2)


def state_answers_the_listing_s_fault(row, live_server, monkeypatch) -> None:
    """The core's `read_block` faults for the listing's first read, at the pc:
    `GET /api/board/state` answers the listing `present: false` with the
    fault, a `listing` entry in `faults`, the board faulted, and every other
    section as it was."""
    board, path, base, binding, step = row
    before = loaded(live_server, board, path, base)
    pc = before["pc"]
    # The window is read through `read_block` too; it must not be the read
    # faulted here.
    assert (before["memory"]["at"], len(before["memory"]["bytes"])) != (pc, 2)
    fault_read(binding, f"{name_of(step)}_read_block", monkeypatch,
               lambda address, buffer, length: (address, length) == (pc, 2))
    state = faulted_state(live_server, board)
    assert state["listing"]["present"] is False, state["listing"]
    assert state["listing"]["note"].endswith(FAULTED), state["listing"]
    assert f"0x{pc:08x}" in state["listing"]["note"]
    assert sections(state) == {"listing"}, state["faults"]
    for kept in ("registers", "memory", "uart"):
        assert state[kept] == before[kept], kept
    monkeypatch.undo()
    status, after = call(live_server, "/api/board/state")
    assert (status, after["status"]) == (200, "faulted")


def test_a_cortexm0_read_that_faults_is_the_listing_s_fault(
        live_server, monkeypatch):
    state_answers_the_listing_s_fault(BOARDS[0], live_server, monkeypatch)


@UNFIXED
def test_a_riscv32_read_that_faults_is_the_listing_s_fault(
        live_server, monkeypatch):
    state_answers_the_listing_s_fault(BOARDS[1], live_server, monkeypatch)
