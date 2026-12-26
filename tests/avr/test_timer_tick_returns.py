# OpenHardware - a step that ticks timer 0 comes back.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""256 ticks of timer 0, in a process that can be given up on (OH-641).

MSVC's optimiser once compiled `Cpu::tick_compare_timer` so that it wrote over
a register its caller had in use, and the step that made timer 0's first tick
never returned. A test that steps in pytest's own process cannot fail on that:
it stops there, and so does the suite. So the stepping is done by a child, and
the parent fails when the child is not back in time.
"""

import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]

#: The child needs about a second. A loaded machine once took 78 just to start
#: Python and import the core. This is also what a hang costs the suite.
DEADLINE_SECONDS = 300

#: Unos with their counters at clock / 64, each spinning on 31 nops and a
#: branch back. Eight, all alive at once: the fault replaced the low byte of
#: an address with 0, which does nothing where that byte is 0 already, and
#: eight timers do not all lie at such an address.
_CHILD = """
import sys
sys.path.insert(0, sys.argv[1])
from core.avr import abi
from webui.boards import atmega328p as board

TICK = board.INSTRUCTIONS_PER_TICK
unos = [abi.Cpu() for _ in range(8)]
for cpu in unos:
    cpu.configure(16 * 1024, 0x0900)
    board.install(cpu)
    cpu.write_data(board.TCCR0B, 0b011)
    for address in range(31):
        cpu.write_program(address, 0x0000)
    cpu.write_program(31, 0xC000 | (-32 & 0x0FFF))
    cpu.pc = 0
    for _ in range(TICK - 1):
        cpu.step()
    assert cpu.executed() == TICK - 1, cpu.executed()
    assert cpu.read_data(board.TCNT0) == 0, "ticked early"
print("one step short of a tick", flush=True)
for cpu in unos:
    cpu.step()
    for tick in range(1, 257):
        overflowed = bool(cpu.read_data(board.TIFR0) & (1 << board.TOV0))
        shown = (cpu.read_data(board.TCNT0), overflowed)
        assert shown == (tick % 256, tick == 256), (tick, shown)
        if tick < 256:
            for _ in range(TICK):
                cpu.step()
print("256 ticks", flush=True)
"""


def test_the_steps_that_tick_timer_0_return():
    # Loading builds a missing core, which can take longer than the child gets.
    pytest.importorskip("core.avr.abi").load()
    try:
        child = subprocess.run(
            # -E, because PYTHONOPTIMIZE would strip the child's asserts.
            [sys.executable, "-E", "-c", _CHILD, str(REPO)],
            capture_output=True, timeout=DEADLINE_SECONDS)
        end, out, err = f"exit {child.returncode}", child.stdout, child.stderr
    except subprocess.TimeoutExpired as late:
        end = f"killed after {DEADLINE_SECONDS} s"
        out, err = late.stdout or b"", late.stderr or b""
    said = f"{end}, stdout {out!r}\n{err[-2000:].decode(errors='replace')}"
    assert b"one step short of a tick" in out, (
        f"the child never came to timer 0's first tick: {said}")
    assert end == "exit 0" and b"256 ticks" in out, (
        f"timer 0's ticks went wrong; `Cpu::tick_compare_timer` in "
        f"core/avr/cpu.cc says how a compiler can do that: {said}")
