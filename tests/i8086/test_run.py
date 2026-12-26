# OpenHardware - many i8086 steps in one call leave what as many calls leave.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`core/i8086/run.cc` and `run.py`, per ticket OH-691.

The page's run crossed into the core once an instruction, and most of its time
was the crossing. `run` takes a whole budget in one call, and is only worth
having if nobody can tell: the same machine, the same count and the same answer
as `Cpu.step` called as often. So every program below is stepped once and run
in chunks, each on a processor of its own, and compared.
"""

import ctypes
import threading

import pytest

from core.i8086 import abi
from core.i8086.run import check, run

ORIGIN = 0x0500
STACK = 0xFFFE
MEMORY = 1 << 20

INC_AX, NOP, HLT = b"\x40", b"\x90", b"\xF4"
JMP_SELF = b"\xEB\xFE"
#: Group 5 has no /7.
GAP = b"\xFF\xF8"
READING = "exception: access violation reading 0x0000000000000010"

#: Each program, how many steps to give it, and what it leaves at 0000:0200,
#: which shows that it did what it is here for.
PROGRAMS = (
    # The sum of 10 down to 1, stored.
    ("a loop", "B90A00 31C0 01C8 E2FC A30002 F4", 1000, 55),
    # inc word [0200]; jmp back: stopped by the limit, 500 times round.
    ("no end", "FF060002 EBFA", 1000, 500),
    # rep stosb, one iteration or all of them to a step, whichever it is.
    ("a repeat", "B84141 BF0002 B92000 F3AA F4", 1000, 0x4141),
    # Vector 40h to 0000:0514, which adds one and returns; called three times.
    ("interrupts", "C70600011405 B90300 CD40 E2FC F4 909090909090 FF060002 CF",
     1000, 3),
    # A call and a push, for the stack.
    ("the stack", "B83412 E80100 F4 50 8F060002 C3", 1000, 0x1234),
)


def machine(code: bytes) -> abi.Cpu:
    cpu = abi.Cpu()
    cpu.write_block(ORIGIN, code)
    cpu.set_regs(cs=0, ds=0, es=0, ss=0, ip=ORIGIN, sp=STACK)
    return cpu


# --- both ways ---------------------------------------------------------------


def by_steps(cpu, limit: int):
    """What `run` answers, from `Cpu.step`."""
    for taken in range(limit):
        try:
            if not cpu.step():
                return taken + 1, False, None
        except abi.AbiError as error:
            return taken, True, error
    return limit, True, None


def by_runs(cpu, limit: int, chunk: int):
    total = 0
    while total < limit:
        size = min(chunk, limit - total)
        taken, running, error = run(cpu, size)
        total += taken
        if error is not None or not running:
            return total, running, error
        assert taken == size, "a run that stopped early said nothing"
    return total, True, None


def answer(result) -> tuple:
    taken, running, error = result
    return taken, running, type(error), str(error)


def state(cpu) -> tuple:
    """The registers, where the last step began, and the whole megabyte."""
    return (cpu.regs.as_dict(), cpu._lib.i8086_step_entry(cpu._handle),
            cpu.read_block(0, MEMORY))


def assert_the_same_both_ways(code: bytes, limit: int) -> tuple:
    """Steps and runs of `code` agree; returns their answer."""
    with machine(code) as cpu:
        expected = answer(by_steps(cpu, limit))
        left = state(cpu)
    for chunk in (1, 7, limit):
        with machine(code) as cpu:
            assert answer(by_runs(cpu, limit, chunk)) == expected, (
                code.hex(), chunk)
            # Not `==` in the assert: pytest would diff two megabytes.
            same = state(cpu) == left
            assert same, (code.hex(), chunk)
    return expected


def test_a_run_leaves_the_machine_as_many_steps_leave_it(library):
    for name, code, limit, stored in PROGRAMS:
        code = bytes.fromhex(code)
        taken, running, error, _ = assert_the_same_both_ways(code, limit)
        assert (running, error) == (name == "no end", type(None)), name
        assert (taken == limit) == running, name
        with machine(code) as cpu:
            run(cpu, limit)
            assert cpu.read_word(0x0200) == stored, name


def test_a_run_stops_at_the_halt_and_counts_it(library):
    """On the first step, some way in, and on the last one asked for."""
    for before in (0, 1, 10):
        code = INC_AX * before + HLT + INC_AX * 60
        for limit in (before + 1, before + 50):
            taken, running, error, _ = assert_the_same_both_ways(code, limit)
            assert (taken, running, error) == (before + 1, False, type(None))
        if before:
            taken, running, _, _ = assert_the_same_both_ways(code, before)
            assert (taken, running) == (before, True)


def test_a_run_stops_at_the_gap_a_step_would_have_raised_and_does_not_count_it(
        library):
    for before in (0, 1, 10):
        code = INC_AX * before + GAP
        for limit in (before + 1, before + 50):
            taken, _, error, text = assert_the_same_both_ways(code, limit)
            assert (taken, error) == (before, abi.Unimplemented)
            assert f"FFh at 0000:{ORIGIN + before:04X}" in text
        if before:
            taken, _, error, _ = assert_the_same_both_ways(code, before)
            assert (taken, error) == (before, type(None))


def test_a_run_after_a_halt_or_a_gap_goes_on_as_steps_do(library):
    """The core keeps no memory of having stopped: after an HLT it runs what
    follows, and at a gap it stays."""
    code = INC_AX + HLT + INC_AX + HLT + INC_AX + GAP
    with machine(code) as stepped, machine(code) as ran:
        for _ in range(4):
            assert answer(run(ran, 5)) == answer(by_steps(stepped, 5))
            same = state(ran) == state(stepped)
            assert same
        assert ran.regs.ax == 3


# --- the count ---------------------------------------------------------------


def test_a_run_takes_a_count_from_none_to_what_32_bits_hold(library):
    with machine(JMP_SELF) as cpu:
        before = state(cpu)
        assert run(cpu, 0) == (0, True, None)
        for limit in (-1, 1 << 32):
            with pytest.raises(abi.AbiError, match="not a count"):
                run(cpu, limit)
        same = state(cpu) == before
        assert same


def test_the_core_zeroes_the_count_itself(library):
    with machine(JMP_SELF) as cpu:
        run(cpu, 0)     # declares the function's types
        taken = ctypes.c_uint32(7)
        assert cpu._lib.i8086_run(cpu._handle, 0, ctypes.byref(taken)) == abi.STEP_OK
        assert taken.value == 0


def test_the_count_is_written_as_the_run_goes(library):
    """A fault on the host leaves the run without returning, so a count stored
    at the end would never be. Read from here while another thread runs."""
    with machine(JMP_SELF) as cpu:
        run(cpu, 0)     # declares the function's types
        limit = 4_000_000
        for _ in range(6):
            taken = ctypes.c_uint32()
            runner = threading.Thread(target=cpu._lib.i8086_run, args=(
                cpu._handle, limit, ctypes.byref(taken)))
            runner.start()
            seen = 0
            while runner.is_alive() and not 0 < seen < limit:
                seen = taken.value
            runner.join()
            assert taken.value == limit
            if 0 < seen < limit:
                return
            limit *= 2   # over before this thread had a turn
    raise AssertionError("the count was only ever none or all of them")


# --- what is refused, and a fault on the host --------------------------------


def test_a_closed_cpu_refuses_a_run_as_it_refuses_a_step(library):
    cpu = abi.Cpu()
    cpu.close()
    for limit in (0, 5):
        with pytest.raises(abi.AbiError, match="closed"):
            run(cpu, limit)


def test_a_library_older_than_run_cc_is_refused_and_says_to_rebuild(library):
    """`abi.load` takes one: run.cc is no part of the ABI it checks."""
    class Older:
        """The library, less the one name."""
        def __getattr__(self, name):
            if name == "i8086_run":
                raise AttributeError(name)
            return getattr(library, name)

    with machine(HLT) as cpu:
        cpu._lib = Older()
        for refused in (lambda: check(cpu), lambda: run(cpu, 5)):
            with pytest.raises(abi.AbiError, match="tools/build_core.py"):
                refused()


def test_a_host_fault_in_a_run_is_told_with_how_many_steps_came_before(
        library, monkeypatch):
    """The fault is faked as tests/webui/test_host_fault.py fakes it: the real
    core runs every step, and on the 1,000th the fake raises what ctypes
    would. The test of the count above is what says it is there to be read."""
    code = NOP + b"\xEB\xFD"
    with machine(code) as cpu:
        run(cpu, 0)     # declares the function's types
        real_run, real_step = library.i8086_run, library.i8086_step

        def step(handle):
            real_step(handle)
            raise OSError(READING)

        def faults(handle, limit, retired):
            assert real_run(handle, 999, retired) == abi.STEP_OK
            step(handle)

        monkeypatch.setattr(library, "i8086_run", faults)
        taken, running, error = run(cpu, 5000)
        assert (taken, running) == (999, True)
        assert isinstance(error, abi.HostFault)
        assert isinstance(error.__cause__, OSError)
        assert error.at == (0, ORIGIN + 1), "the 1,000th step is the 500th jmp"
        left = state(cpu)

    # And a step that faults there says the same.
    with machine(code) as cpu:
        for _ in range(999):
            cpu.step()
        monkeypatch.setattr(library, "i8086_step", step)
        with pytest.raises(abi.HostFault) as stepped:
            cpu.step()
        assert str(stepped.value) == str(error)
        assert (stepped.value.at, stepped.value.code, stepped.value.left) == (
            error.at, error.code, error.left)
        same = state(cpu) == left
        assert same


def test_a_host_fault_naming_the_gap_is_returned_as_one_running_is(
        library, monkeypatch):
    """What `Unimplemented` says comes from the core's own decoder, which can
    fault as well, and the step before the gap was still taken."""
    def decode(*_args):
        raise OSError(READING)

    monkeypatch.setattr(library, "i8086_decode", decode)
    taken, _, error, text = assert_the_same_both_ways(INC_AX + GAP, 50)
    assert (taken, error) == (1, abi.HostFault)
    assert "decoding" in text
