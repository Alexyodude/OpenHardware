# OpenHardware — many AVR steps in one call leave what as many calls leave.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-681. `BoardSession.run` crossed into the core once an instruction, and
# most of a tick was the crossing. `Cpu.run` takes a whole budget in one call,
# and is only worth having if nobody can tell: the same machine, the same count
# and the same refusal as `Cpu.step` called as often. So every machine below is
# built twice or more, stepped once and run in chunks, and compared.

import ctypes
import pathlib
import threading

import pytest

from core.avr import abi
from webui.boards import atmega328p as board

from tests.avr.conftest import DATA_BYTES, PROGRAM_WORDS

BLINK = pathlib.Path(__file__).parent / "blink" / "blink.bin"

SREG, SREG_I = 0x5F, 0x80
SMCR, SLEEP_ENABLE, POWER_DOWN = 0x53, 0x01, 0x04
WDIE, WDCE, WDE, WDRF = 0x40, 0x10, 0x08, 0x08

NOP, SLEEP, RETI = 0x0000, 0x9588, 0x9518
RJMP_SELF, RJMP_BACK_1 = 0xCFFF, 0xCFFE
INC_R16, INC_R17 = 0x9503, 0x9513
#: `lds r16, 0x0fff`, past the end of data memory, and a word that is nothing.
LDS_OUTSIDE = (0x9100, 0x0FFF)
RESERVED = 0xFF08

START = 0x100
READING = "exception: access violation reading 0x0000000000000010"


def place(cpu, address: int, *words: int) -> None:
    for offset, word in enumerate(words):
        cpu.write_program(address + offset, word)


# --- the machines -----------------------------------------------------------


def blink(cpu) -> None:
    board.install(cpu)
    cpu.write_program_block(0, BLINK.read_bytes())


def timer_interrupt(cpu) -> None:
    """Counting in r16, and in r17 each time timer 0 runs over."""
    board.install(cpu)
    place(cpu, START, INC_R16, RJMP_BACK_1)
    place(cpu, board.TIMER0_OVF_VECTOR, INC_R17, RETI)
    cpu.write_data(board.TCCR0B, 0x01)
    cpu.write_data(board.TIMSK0, 0x01)
    cpu.write_data(SREG, SREG_I)
    cpu.pc = START


def watchdog(cpu, control: int) -> None:
    board.install(cpu)
    cpu.map_watchdog(control=board.WDTCSR, status=board.MCUSR,
                     vector=board.WDT_VECTOR, instructions=300)
    place(cpu, 0, INC_R16, RJMP_SELF)
    place(cpu, board.WDT_VECTOR, INC_R17, RETI)
    for value in (WDCE | WDE, control):
        cpu.write_data(board.WDTCSR, value)
    cpu.pc = START


def asleep(cpu) -> None:
    """In power-down until the watchdog's interrupt, over and over."""
    watchdog(cpu, WDIE)
    place(cpu, START, SLEEP, INC_R16, 0xCFFD)   # rjmp back to the sleep
    cpu.write_data(SMCR, POWER_DOWN | SLEEP_ENABLE)
    cpu.write_data(SREG, SREG_I)


def restarted(cpu) -> None:
    """Bitten by the watchdog, and at the reset vector after it."""
    watchdog(cpu, WDE)
    place(cpu, START, RJMP_SELF)


#: Each machine, how many steps, and what shows it did what it is here for.
MACHINES = (
    (blink, 20_000, lambda cpu: cpu.read_data(board.DDRB)),
    (timer_interrupt, 60_000, lambda cpu: cpu.reg(17) > 1),
    (asleep, 1_000, lambda cpu: cpu.reg(17) > 1 and cpu.reg(16) > 1),
    (restarted, 1_000,
     lambda cpu: cpu.reg(16) and cpu.read_data(board.MCUSR) & WDRF),
)


# --- both ways --------------------------------------------------------------


def by_steps(cpu, limit: int):
    """What `Cpu.run` answers, from `Cpu.step`."""
    for taken in range(limit):
        try:
            cpu.step()
        except abi.AbiError as error:
            return taken, error
    return limit, None


def by_runs(cpu, limit: int, chunk: int):
    total = 0
    while total < limit:
        size = min(chunk, limit - total)
        taken, error = cpu.run(size)
        total += taken
        if error is not None:
            return total, error
        assert taken == size, "a run that stopped early said nothing"
    return total, None


def answer(result) -> tuple:
    taken, error = result
    return taken, type(error), str(error)


def state(cpu) -> tuple:
    """Where the machine is, how far it has come, and its data space, which
    holds the registers, SREG, SP and every peripheral as well as the RAM."""
    return (cpu.pc, cpu.executed(), cpu.interrupt_inhibited,
            cpu._lib.avr_step_entry(cpu._handle),
            bytes(cpu.read_data(at) for at in range(DATA_BYTES)))


def machine(prepare):
    cpu = abi.Cpu()
    cpu.configure(PROGRAM_WORDS, DATA_BYTES)
    prepare(cpu)
    return cpu


def assert_the_same_both_ways(prepare, limit: int) -> tuple:
    """Steps and runs of `prepare`'s machine agree; returns their answer."""
    with machine(prepare) as cpu:
        expected = answer(by_steps(cpu, limit))
        left = state(cpu)
    for chunk in (1, 7, limit):
        with machine(prepare) as cpu:
            assert answer(by_runs(cpu, limit, chunk)) == expected, (
                prepare.__name__, chunk)
            assert state(cpu) == left, (prepare.__name__, chunk)
    return expected


def test_a_run_leaves_the_machine_as_many_steps_leave_it():
    for prepare, limit, happened in MACHINES:
        taken, _, _ = assert_the_same_both_ways(prepare, limit)
        assert taken == limit
        with machine(prepare) as ran:
            ran.run(limit)
            assert happened(ran), prepare.__name__


def test_a_run_stops_at_the_refusal_a_step_would_have_raised():
    """On the first step, some way in, and on the last one asked for."""
    for refused, kind in ((LDS_OUTSIDE, abi.MemoryFault),
                          ((RESERVED,), abi.Unimplemented)):
        for before in (0, 1, 10):

            def refuses(cpu):
                place(cpu, START, *[INC_R16] * before, *refused)
                cpu.pc = START

            for limit in (before + 1, before + 50):
                taken, found, _ = assert_the_same_both_ways(refuses, limit)
                assert (taken, found) == (before, kind)
            if before:
                taken, found, _ = assert_the_same_both_ways(refuses, before)
                assert (taken, found) == (before, type(None))


def test_a_run_after_a_refusal_goes_on_as_steps_do():
    def refuses(cpu):
        place(cpu, START, INC_R16, *LDS_OUTSIDE, INC_R16, RESERVED)
        cpu.pc = START

    with machine(refuses) as stepped, machine(refuses) as ran:
        for _ in range(3):
            assert answer(ran.run(5)) == answer(by_steps(stepped, 5))
            assert state(ran) == state(stepped)


def test_a_run_takes_a_count_from_none_to_what_32_bits_hold(cpu):
    place(cpu, 0, RJMP_SELF)
    assert cpu.run(0) == (0, None)
    assert cpu.executed() == 0
    for limit in (-1, 1 << 32):
        with pytest.raises(abi.AbiError, match="not a count"):
            cpu.run(limit)
    assert cpu.executed() == 0


def test_the_core_zeroes_the_count_itself(cpu):
    taken = ctypes.c_uint32(7)
    assert cpu._lib.avr_run(cpu._handle, 0, ctypes.byref(taken)) == abi.OK
    assert taken.value == 0


def test_a_closed_cpu_refuses_a_run_as_it_refuses_a_step():
    cpu = abi.Cpu()
    cpu.close()
    with pytest.raises(abi.AbiError) as stepped:
        cpu.step()
    assert answer(cpu.run(5)) == (0, abi.AbiError, str(stepped.value))
    assert cpu.run(0) == (0, None)


# --- a fault on the host ----------------------------------------------------


def test_a_host_fault_in_a_run_is_told_with_how_many_steps_came_before(
        cpu, monkeypatch):
    """The fault is faked as tests/avr/test_host_fault.py fakes it: the real
    core runs every step, and on the 1,000th the fake raises what ctypes
    would. The next test is what says the count is there to be read."""
    run, step = cpu._lib.avr_run, cpu._lib.avr_step

    def faults(handle, limit, retired):
        assert run(handle, 999, retired) == abi.OK
        step(handle)
        raise OSError(READING)

    place(cpu, 0, INC_R16, RJMP_BACK_1)
    monkeypatch.setattr(cpu._lib, "avr_run", faults)
    taken, error = cpu.run(5000)
    assert taken == 999
    assert isinstance(error, abi.HostFault)
    assert isinstance(error.__cause__, OSError)
    assert error.at == 1, "the 1,000th step is the 500th `rjmp`"


def test_the_count_is_written_as_the_run_goes(cpu):
    """A fault on the host leaves the run without returning, so a count stored
    at the end would never be. Read from here while another thread runs."""
    place(cpu, 0, RJMP_SELF)
    limit = 4_000_000
    for _ in range(6):
        taken = ctypes.c_uint32()
        runner = threading.Thread(target=cpu._lib.avr_run, args=(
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
