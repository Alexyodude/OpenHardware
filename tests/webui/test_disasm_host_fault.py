# OpenHardware - a host fault inside a disassembler's read is the listing's.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""A fault on the host while a disassembler reads the image (OH-303).

`disassemble_range` in `core/cortexm0/disasm.py` and `core/riscv32/disasm.py`
reads halfword by halfword and stops at the first read that fails, because a
read off the end of a region means "nothing more to show". The binding says
that with `MemoryFault`. Both wrap the read in `except Exception`, which also
takes the `OSError` ctypes raises for a fault inside the core's own read -- so
a core that broke while being read shows a short listing, no fault, and a
board still `running`. Neither binding's `read_block` raises `HostFault`
today (only a step builds one); it is held here too, defensively, because
`state` answers it alongside `OSError`.

OH-230 made `BoardSession.state` answer `(OSError, HostFault)` from the
listing with `present: false`, a `listing` entry in `faults`, and the board
stopped as faulted. `test_a_listing_that_faults_says_so_where_the_listing_is`
in `test_board_state_fault.py` reaches that path only by replacing
`disassemble_range` whole; these reach it through the read.

**Marked `xfail(strict=True)` until the fix**, as OH-165's statement of a
defect was: the two `disasm.py` files are claimed by OH-285 and OH-161, which
were open when this was written. Strict, so the fix turns each into a failure
that removes its own marker.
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

#: Each core's disassembler and the binding whose refusals it reads.
CORES = ((m0_disasm, m0_abi), (rv_disasm, rv_abi))

#: movs r0, #1 / addi a0, x0, 1 -- one two-byte instruction on each core
#: (`c.li a0, 1`), so every read the listing makes is one halfword.
HALFWORDS = (0x2001, 0x4505)

#: Until the two `disasm.py` files are this ticket's to edit.
UNFIXED = pytest.mark.xfail(
    strict=True,
    reason="OH-303: both disassemblers still catch every exception from "
           "read_block; core/cortexm0/disasm.py is OH-285's and "
           "core/riscv32/disasm.py is OH-161's")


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


def test_a_read_off_the_end_of_a_region_still_ends_the_listing():
    """The behaviour the fix must keep: the binding's `MemoryFault` is the end
    of a region, and the listing is what came before it."""
    for (disasm, abi), halfword in zip(CORES, HALFWORDS):
        memory = Memory(halfword, 6, abi.MemoryFault("leaves the memory"))
        lines = disasm.disassemble_range(memory, 0, 8)
        assert [line.address for line in lines] == [0, 2, 4], disasm.__name__


@UNFIXED
def test_a_fault_on_the_host_is_not_the_end_of_a_region():
    """The same place in the listing, faulted on the host instead: it raises,
    rather than answering three lines as though the region had ended."""
    for (disasm, abi), halfword in zip(CORES, HALFWORDS):
        for fault in host_faults(abi):
            memory = Memory(halfword, 6, fault)
            with pytest.raises(type(fault)):
                disasm.disassemble_range(memory, 0, 8)


#: Each core's second read, alone at the end: a Thumb instruction's pair
#: halfword (three `movs` fill six bytes, so only the read at 6 for the third's
#: pair faults), and a 32-bit RISC-V instruction's whole word (the low half of
#: `addi a0, x0, 1` is readable on its own, its four bytes are not).
SECOND_READS = ((m0_disasm, m0_abi, 0x2001, 6, 3),
                (rv_disasm, rv_abi, 0x0513, 2, 1))


@UNFIXED
def test_a_fault_on_the_host_in_a_second_read_is_not_the_end_either():
    """Each disassembler reads twice for some instructions, and each read has
    its own `except`; narrowing only the first would pass the test above."""
    for disasm, abi, halfword, size, count in SECOND_READS:
        for fault in host_faults(abi):
            memory = Memory(halfword, size, fault)
            with pytest.raises(type(fault)):
                disasm.disassemble_range(memory, 0, count)


@UNFIXED
def test_a_read_that_faults_inside_the_disassembler_is_the_listing_s_fault(
        live_server, monkeypatch):
    """The core's `read_block` faults for the listing's first read, at the pc:
    `GET /api/board/state` answers the listing `present: false` with the
    fault, a `listing` entry in `faults`, the board faulted, and every other
    section as it was."""
    for board, path, base, core, step in BOARDS:
        before = loaded(live_server, board, path, base)
        pc = before["pc"]
        # The window is read through `read_block` too; it must not be the
        # read faulted here.
        assert (before["memory"]["at"], len(before["memory"]["bytes"])) != (
            pc, 2), board
        fault_read(core, f"{name_of(step)}_read_block", monkeypatch,
                   lambda address, buffer, length: (address, length) == (pc, 2))
        state = faulted_state(live_server, board)
        assert state["listing"]["present"] is False, (board, state["listing"])
        assert state["listing"]["note"].endswith(FAULTED), state["listing"]
        assert f"0x{pc:08x}" in state["listing"]["note"], board
        assert sections(state) == {"listing"}, (board, state["faults"])
        for kept in ("registers", "memory", "uart"):
            assert state[kept] == before[kept], (board, kept)
        monkeypatch.undo()
        status, after = call(live_server, "/api/board/state")
        assert (status, after["status"]) == (200, "faulted"), board
