# OpenHardware - a host fault while a board's state is read is answered.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""A fault in a core's own code during `GET /api/board/state` (OH-230).

OH-225 answered a host fault in a *step*. Reading the state makes foreign
calls of its own -- the registers, the memory window and the checks before
it, the watched words, the UART's stream, the pins -- and on Windows a fault
in any of them is the `OSError` ctypes raises around the call. Nothing caught
it, so the server dropped the connection without a reply.

**The fault is faked, and only the fault**, as OH-225's tests fake it: the
cached foreign function is wrapped, and for the one read named it raises the
`OSError` ctypes would. Everything above it is the real code.
"""

from __future__ import annotations

from core.cortexm0 import disasm as m0_disasm
from core.riscv32 import disasm as rv_disasm
from webui import api

from tests.webui.test_board_session_fault import (
    BOARDS, READING, call, image_of, library, live_server, load_over_http,
    name_of)

__all__ = ["live_server"]

#: What the faked read raises: ctypes' text for an access violation.
FAULTED = f"faulted on the host: {READING}"


def fault_read(core, name: str, monkeypatch, fires=lambda *args: True):
    """Make the foreign function `name` raise `OSError(READING)` for each call
    whose arguments after the handle `fires` accepts; every other is real."""
    lib = library(core)
    real = getattr(lib, name)

    def read(handle, *args):
        if fires(*args):
            raise OSError(READING)
        return real(handle, *args)

    monkeypatch.setattr(lib, name, read)


def loaded(server: str, board: str, path, base: int) -> dict:
    """Load `board` over HTTP and return its state before anything faults."""
    load_over_http(server, board, image_of(path), base)
    status, state = call(server, "/api/board/state")
    assert status == 200, (board, state)
    assert not state.get("faults"), (board, state["faults"])
    return state


def faulted_state(server: str, board: str) -> dict:
    """The state, twice: a fault must leave the next request answered too."""
    status, first = call(server, "/api/board/state")
    assert status == 200, (board, status, first)
    status, second = call(server, "/api/board/state")
    assert status == 200, (board, status, second)
    assert second["status"] == "faulted", (board, second["status"])
    return first


def sections(state: dict) -> set[str]:
    return {fault["section"] for fault in state["faults"]}


def test_a_memory_window_read_that_faults_is_answered(live_server, monkeypatch):
    """The window's `read_block` faults: the window is empty, the fault names
    it, and the registers, the console and the listing still arrive."""
    for board, path, base, core, step in BOARDS:
        before = loaded(live_server, board, path, base)
        window = before["memory"]["at"]
        fault_read(core, f"{name_of(step)}_read_block", monkeypatch,
                   lambda address, buffer, length: (address, length) == (
                       window, len(before["memory"]["bytes"])))
        state = faulted_state(live_server, board)
        assert state["memory"] == {"at": window, "bytes": []}, board
        assert sections(state) == {"memory"}, (board, state["faults"])
        why = state["faults"][0]["why"]
        assert f"at 0x{window:08x}" in why and why.endswith(FAULTED), why
        for kept in ("registers", "pc", "uart", "listing", "pins"):
            assert state[kept] == before[kept], (board, kept)
        assert (state["status"], state["detail"]) == ("faulted", why), board
        monkeypatch.undo()


def test_a_window_check_that_faults_is_the_memory_s_fault(
        live_server, monkeypatch):
    """`readable` is a foreign call too. When it faults the window is
    faulted -- never refused as a window outside the map, which would blame
    the caller's address for the simulator's bug."""
    for board, path, base, core, step in BOARDS:
        before = loaded(live_server, board, path, base)
        fault_read(core, f"{name_of(step)}_in_range", monkeypatch)
        state = faulted_state(live_server, board)
        assert state["memory"]["bytes"] == [], board
        assert sections(state) == {"memory"}, (board, state["faults"])
        assert state["faults"][0]["why"].startswith("checking"), state["faults"]
        assert state["registers"] == before["registers"], board
        monkeypatch.undo()


def test_a_uart_read_that_faults_says_so_where_the_console_is(
        live_server, monkeypatch):
    """The console's own `present: false` and `note`, which the page already
    prints, carry the fault -- not an empty console, which reads as a program
    that printed nothing."""
    for board, path, base, core, step in BOARDS:
        before = loaded(live_server, board, path, base)
        fault_read(core, f"{name_of(step)}_stream", monkeypatch)
        state = faulted_state(live_server, board)
        assert state["uart"]["present"] is False, board
        assert state["uart"]["note"].endswith(FAULTED), state["uart"]
        assert sections(state) == {"uart"}, (board, state["faults"])
        for kept in ("registers", "memory", "listing"):
            assert state[kept] == before[kept], (board, kept)
        monkeypatch.undo()


def test_a_register_read_that_faults_leaves_no_pc_to_list_from(
        live_server, monkeypatch):
    """Without registers there is no pc, so the listing says why it is
    missing instead of disassembling from an address nobody read."""
    for board, path, base, core, step in BOARDS:
        before = loaded(live_server, board, path, base)
        fault_read(core, f"{name_of(step)}_get_regs", monkeypatch)
        state = faulted_state(live_server, board)
        assert (state["registers"], state["flags"], state["pc"]) == (
            [], [], None), board
        assert state["listing"]["present"] is False, board
        assert "registers" in state["listing"]["note"], state["listing"]
        assert sections(state) == {"registers"}, (board, state["faults"])
        assert state["memory"] == before["memory"], board
        monkeypatch.undo()


def test_a_listing_that_faults_says_so_where_the_listing_is(
        live_server, monkeypatch):
    """Raised from `disassemble_range` itself, whatever in it faulted: the
    listing's own `present: false` carries it, and the rest of the state
    arrives. `test_disasm_host_fault.py` reaches this through the read."""
    for (board, path, base, _, _), disasm in zip(
            BOARDS, (m0_disasm, rv_disasm)):
        before = loaded(live_server, board, path, base)

        def disassemble_range(*args, **kwargs):
            raise OSError(READING)

        monkeypatch.setattr(disasm, "disassemble_range", disassemble_range)
        state = faulted_state(live_server, board)
        assert state["listing"]["present"] is False, board
        assert state["listing"]["note"].endswith(FAULTED), state["listing"]
        assert f"0x{before['pc']:08x}" in state["listing"]["note"], board
        assert sections(state) == {"listing"}, (board, state["faults"])
        for kept in ("registers", "memory", "uart"):
            assert state[kept] == before[kept], (board, kept)
        monkeypatch.undo()


def test_a_watched_word_that_faults_is_that_word_s_why(monkeypatch):
    """A word's read and its check each fault only that word: `value` null and
    `why` naming it, as a word the core refuses already is. Only the watched
    address faults, because the RP2040's pins are read a word at a time too."""
    reads = (("cortexm0_read_word", "cortexm0_is_mapped"),
             ("riscv32_peek_word", "riscv32_is_mapped"))
    for (board, path, base, core, _), functions in zip(BOARDS, reads):
        library(core)
        with api.load_firmware(board, image_of(path), base=base) as session:
            watch = session.state()["memory"]["at"]
            for function in functions:
                fault_read(core, function, monkeypatch,
                           lambda address, *rest: address == watch)
                state = session.state(words=[watch])
                word = state["words"][0]
                assert (word["address"], word["value"]) == (watch, None), board
                assert f"0x{watch:08x}" in word["why"], word
                assert word["why"].endswith(FAULTED), word
                assert sections(state) == {"words"}, (board, state["faults"])
                assert state["memory"]["bytes"], board
                monkeypatch.undo()


def test_a_state_read_that_faults_stops_the_board(monkeypatch):
    """The core broke while it was being read, so the board is faulted and
    runs no further, as after a step that faulted (OH-225). The first fault
    is the detail; a later poll faulting again does not replace it."""
    for board, path, base, core, step in BOARDS:
        library(core)
        with api.load_firmware(board, image_of(path), base=base) as session:
            fault_read(core, f"{name_of(step)}_stream", monkeypatch)
            first = session.state()
            assert (session.status, session.detail) == (
                "faulted", first["uart"]["note"]), board
            monkeypatch.undo()
            fault_read(core, f"{name_of(step)}_get_regs", monkeypatch)
            assert session.state()["detail"] == first["uart"]["note"], board
            monkeypatch.undo()
            assert session.run(10) == api.RunResult(
                0, "faulted", first["uart"]["note"]), board


def test_a_pin_read_that_faults_leaves_the_pins_unread(monkeypatch):
    """Both boards read their pin levels a word at a time, through the core's
    word read; that read faults, and only the pins say so."""
    reads = ("cortexm0_read_word", "riscv32_read_word")
    for (board, path, base, core, _), function in zip(BOARDS, reads):
        library(core)
        with api.load_firmware(board, image_of(path), base=base) as session:
            before = session.state()
            assert before["pins"] is not None, board
            fault_read(core, function, monkeypatch)
            state = session.state()
            assert state["pins"] is None, board
            assert sections(state) == {"pins"}, (board, state["faults"])
            assert state["faults"][0]["why"].endswith(FAULTED), state["faults"]
            for kept in ("registers", "memory", "uart", "listing"):
                assert state[kept] == before[kept], (board, kept)
            monkeypatch.undo()


def test_a_board_already_stopped_keeps_what_stopped_it(monkeypatch):
    """A refusal of the firmware is why a stopped board stopped; a read that
    faults afterwards is listed in `faults` and does not rewrite that."""
    for board, path, base, core, step in BOARDS:
        library(core)
        with api.load_firmware(board, image_of(path), base=base) as session:
            # Set directly: what a refused instruction leaves (see _stop).
            session.status, session.detail = "stopped", "refused"
            fault_read(core, f"{name_of(step)}_stream", monkeypatch)
            state = session.state()
            assert sections(state) == {"uart"}, (board, state["faults"])
            assert (state["status"], state["detail"]) == (
                "stopped", "refused"), board
            monkeypatch.undo()
