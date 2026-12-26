# OpenHardware — many Cortex-M steps in one call leave what as many calls leave.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-681, as tests/avr/test_run.py has it for the AVR: `Cpu.run` takes a whole
# budget in one call into the core, and has to leave the same machine, count
# and refusal as `Cpu.step` called as often. So every machine below is built
# twice or more, stepped once and run in chunks, and compared.

import ctypes
import pathlib
import threading

import pytest

from core.cortexm0 import abi
from webui.boards import rp2040

HERE = pathlib.Path(__file__).parent

#: Where the images' linker scripts put them, and the bare machines' memory.
LOAD = 0x10000100
SRAM, SRAM_SIZE = 0x20000000, 0x4000
HANDLER, PROGRAM = SRAM + 0x1000, SRAM + 0x2000
STACK_TOP, NOWHERE = SRAM + 0x3000, 0x40000000

SYST_CSR, SYST_RVR, SYST_CVR = 0xE000E010, 0xE000E014, 0xE000E018
SCB_ICSR, SCB_VTOR, SCB_AIRCR = 0xE000ED04, 0xE000ED08, 0xE000ED0C
SYST_ENABLE_AND_TICKINT, EXC_SYSTICK = 0b11, 15
VECTKEY, SYSRESETREQ = 0x05FA << 16, 1 << 2

#: adds r2, #1; adds r3, #1; b . and b .-2; bx lr; str r1, [r0]
ADDS_R2_1, ADDS_R3_1, B_SELF, B_BACK_1 = 0x3201, 0x3301, 0xE7FE, 0xE7FD
BX_LR, STR_R1_R0 = 0x4770, 0x6001
#: vadd.f32 s0, s1, s2, which faults while CPACR keeps the FPU off, and an
#: encoding Armv6-M leaves undefined.
VADD_S0_S1_S2, UDF = (0xEE30, 0x0A81), 0xDE00

READING = "exception: access violation reading 0x0000000000000010"


def place(cpu, address: int, *halfwords: int) -> None:
    for index, halfword in enumerate(halfwords):
        cpu.write_halfword(address + 2 * index, halfword)


# --- the machines -----------------------------------------------------------


def image(name: str):
    """An RP2040 at the reset vector of one of the committed images."""

    def prepare(cpu) -> None:
        rp2040.install(cpu)
        cpu.write_block(LOAD, (HERE / name).read_bytes())
        sp, entry = cpu.read_word(LOAD), cpu.read_word(LOAD + 4)
        cpu.set_regs([0] * 13 + [sp, 0, entry & ~1], apsr=0)

    prepare.__name__ = name
    return prepare


def bare(cpu, *program: int, r0: int = 0, r1: int = 0) -> None:
    """A machine that is all SRAM, about to run `program`."""
    cpu.add_region(SRAM, SRAM_SIZE)
    place(cpu, PROGRAM, *program)
    cpu.set_regs([r0, r1] + [0] * 11 + [STACK_TOP, 0, PROGRAM], apsr=0)


def systick(cpu) -> None:
    """Counting in r2, and in memory each time SysTick runs over."""
    bare(cpu, ADDS_R2_1, B_BACK_1, r0=SRAM + 0x800)
    cpu.write_word(SCB_VTOR, SRAM)
    cpu.write_word(SRAM + 4 * EXC_SYSTICK, HANDLER | 1)
    # ldr r3, [r0]; adds r3, #1; str r3, [r0]; bx lr
    place(cpu, HANDLER, 0x6803, ADDS_R3_1, 0x6003, BX_LR)
    cpu.write_word(SYST_RVR, 50)
    cpu.write_word(SYST_CVR, 0)
    cpu.write_word(SYST_CSR, SYST_ENABLE_AND_TICKINT)


def led_is_driven(cpu) -> bool:
    return bool(cpu.read_word(rp2040.SIO + rp2040.SIO_GPIO_OE) & 1 << 25)


#: Each machine, how many steps, and what shows it did what it is here for.
MACHINES = (
    (image("blink/blink.bin"), 20_000, led_is_driven),
    (image("timer/delay.bin"), 60_000, led_is_driven),
    (image("uart/hello.bin"), 20_000, rp2040.uart0_output),
    (systick, 5_000, lambda cpu: cpu.read_word(SRAM + 0x800) > 1),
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
    regs, fp, system = cpu.get_regs(), cpu.get_fp(), cpu.get_system()
    board = cpu.in_range(LOAD)
    return (
        regs.as_list(), regs.apsr, list(fp.s), fp.fpscr, fp.control,
        [getattr(system, name) for name, *_ in system._fields_],
        cpu.itstate(), cpu.executed(),
        cpu._lib.cortexm0_step_entry(cpu._handle),
        [cpu.read_word(at) for at in (
            SCB_ICSR, SCB_AIRCR, SYST_CVR, SYST_CSR)],
        cpu.read_block(SRAM, 264 * 1024 if board else SRAM_SIZE),
        board and (rp2040.uart0_output(cpu),
                   cpu.read_word(rp2040.SIO + rp2040.SIO_GPIO_OUT),
                   cpu.read_word(rp2040.TIMER + rp2040.TIMER_TIMERAWL)),
    )


def machine(prepare):
    cpu = abi.Cpu()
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
    for kind, refused, pointer, value in (
            (abi.Unimplemented, (UDF,), 0, 0),
            (abi.MemoryFault, (STR_R1_R0,), NOWHERE, 1),
            (abi.ResetRequested, (STR_R1_R0,), SCB_AIRCR,
             VECTKEY | SYSRESETREQ),
            (abi.UsageFault, VADD_S0_S1_S2, 0, 0)):
        for before in (0, 1, 10):

            def refuses(cpu):
                cpu.set_profile(abi.PROFILE_V7EM)
                bare(cpu, *[ADDS_R2_1] * before, *refused, r0=pointer, r1=value)

            for limit in (before + 1, before + 50):
                taken, found, _ = assert_the_same_both_ways(refuses, limit)
                assert (taken, found) == (before, kind)
            if before:
                taken, found, _ = assert_the_same_both_ways(refuses, before)
                assert (taken, found) == (before, type(None))


def test_a_run_after_a_refusal_goes_on_as_steps_do():
    def refuses(cpu):
        bare(cpu, ADDS_R2_1, STR_R1_R0, r0=NOWHERE)

    with machine(refuses) as stepped, machine(refuses) as ran:
        for _ in range(3):
            assert answer(ran.run(5)) == answer(by_steps(stepped, 5))
            assert state(ran) == state(stepped)


def test_a_run_takes_a_count_from_none_to_what_32_bits_hold():
    with machine(systick) as cpu:
        assert cpu.run(0) == (0, None)
        for limit in (-1, 1 << 32):
            with pytest.raises(abi.AbiError, match="not a count"):
                cpu.run(limit)
        assert cpu.executed() == 0


def test_the_core_zeroes_the_count_itself(cpu):
    taken = ctypes.c_uint32(7)
    assert cpu._lib.cortexm0_run(
        cpu._handle, 0, ctypes.byref(taken)) == abi.OK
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
        monkeypatch):
    """The fault is faked as tests/webui/test_board_session_fault.py fakes it:
    the real core runs every step, and on the 1,000th the fake raises what
    ctypes would. The next test is what says the count is there to be read."""
    with machine(lambda cpu: bare(cpu, ADDS_R2_1, B_BACK_1)) as cpu:
        run, step = cpu._lib.cortexm0_run, cpu._lib.cortexm0_step

        def faults(handle, limit, retired):
            assert run(handle, 999, retired) == abi.OK
            step(handle)
            raise OSError(READING)

        monkeypatch.setattr(cpu._lib, "cortexm0_run", faults)
        taken, error = cpu.run(5000)
        assert taken == 999
        assert isinstance(error, abi.HostFault)
        assert isinstance(error.__cause__, OSError)
        assert error.at == PROGRAM + 2, "the 1,000th step is the 500th `b`"


def test_the_count_is_written_as_the_run_goes():
    """A fault on the host leaves the run without returning, so a count stored
    at the end would never be. Read from here while another thread runs."""
    with machine(lambda cpu: bare(cpu, B_SELF)) as cpu:
        limit = 4_000_000
        for _ in range(6):
            taken = ctypes.c_uint32()
            runner = threading.Thread(target=cpu._lib.cortexm0_run, args=(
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
