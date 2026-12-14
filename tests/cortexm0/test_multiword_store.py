# OpenHardware — a multi-word store is all of its words or none of them.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this is for (OH-292)
#
# `StepResult`'s contract in `cpu.h` is that a step which does not return Ok
# leaves the processor as it found it. A store of one word keeps that by
# construction: it either lands or faults. A store of several -- STM, PUSH,
# STRD, VSTM, VPUSH, and the lazy preservation of S0-S15 and FPSCR at FPCAR
# that any floating-point instruction can trigger -- wrote its words one at a
# time and faulted on the first that refused, so every word before it had
# already been written.
#
# A word can refuse in two ways, and the second is why checking `is_mapped` or
# `in_range` first was not enough: it can be outside the map, or it can be a
# mapped register that turns the write down. `Cpu::mmio_write` does that for a
# stream whose gate register was never mapped -- a board-description mistake it
# faults on deliberately -- and the System Control Space does it for a keyed
# AIRCR write asking for a reset (OH-312). And a mapped word's write is not
# always a store that a retry could overwrite: a stream's is a byte appended to
# a UART.
#
# ## Where the expectations come from
#
# The contract is this repository's, not the architecture's: on silicon a
# BusFault partway through an STM leaves the words before it written (ARM
# DDI0403E B1.5, the exception model, restarts a faulting multiple from its
# first word, which only works because rewriting them is harmless to memory).
# This core takes no BusFault; it stops, and a caller that stops is promised
# the state it can restart from. Each test below therefore asserts the earlier
# word unchanged, the base register unchanged, and PC on the store.
#
# No `@pytest.mark.parametrize`: `tools/inventory.py` counts tests with `ast`.

import pytest

from core.cortexm0.abi import PROFILE_V6M, PROFILE_V7EM, MemoryFault, ResetRequested
from tests.cortexm0.conftest import PC, SRAM, SRAM_SIZE

#: The first word past the conftest's SRAM. The refusing word is mapped here,
#: so the word below it is RAM and one instruction covers both.
EDGE = SRAM + SRAM_SIZE
#: The last word of RAM, which every store below reaches before `EDGE`.
LAST = EDGE - 4

#: A gate register nothing maps, so a stream gated on it refuses its writes.
NO_GATE = 0x40000F00
#: A gate that is mapped and enabled, for a stream that accepts.
GATE = 0x40000F04
#: A stream that accepts: every write is a byte appended, the side effect a
#: refusal further down the store must not leave behind.
UART = 0x40001000

SCB_VTOR = 0xE000ED08
SCB_AIRCR = 0xE000ED0C
VECTKEY = 0x05FA << 16
SYSRESETREQ = 1 << 2

CPACR = 0xE000ED88
FPCCR = 0xE000EF34
FPCAR = 0xE000EF38
CP10_CP11_FULL = 0xF << 20
FPCCR_ASPEN = 1 << 31
FPCCR_LSPEN = 1 << 30
FPCCR_LSPACT = 1 << 0

#: Sentinels: what RAM holds before, and what each register would store.
UNTOUCHED = 0xA5A5A5A5
R1 = 0x11111111
R2 = 0x22222222

STMIA_R0_R1_R2 = 0xC006       # stmia r0!, {r1, r2}
PUSH_R1_R2 = 0xB406           # push {r1, r2}
PUSH_R1_LR = 0xB502           # push {r1, lr}
STMIA_W_R0_R1_R2 = (0xE880, 0x0006)  # stmia.w r0, {r1, r2}
PUSH_W_R1_R2 = (0xE92D, 0x0006)      # stmdb sp!, {r1, r2}
STRD_R1_R2_R0 = (0xE9C0, 0x1200)     # strd r1, r2, [r0]
VSTMIA_R0_S0_S1 = (0xEC80, 0x0A02)   # vstmia r0, {s0, s1}
VPUSH_S0_S1 = (0xED2D, 0x0A02)       # vpush {s0, s1}
VLDR_S2_R3 = (0xED93, 0x1A00)        # vldr s2, [r3]


@pytest.fixture(autouse=True)
def _back_to_armv6m(cpu):
    yield
    cpu.set_profile(PROFILE_V6M)


def place(cpu, *halfwords: int) -> None:
    for index, halfword in enumerate(halfwords):
        cpu.write_halfword(PC + 2 * index, halfword)


def registers(cpu, **named: int) -> list[int]:
    regs = [0] * 16
    regs[1], regs[2] = R1, R2
    regs[13] = SRAM + 0x8000
    regs[14] = 0x0BADC0DF
    regs[15] = PC
    for name, value in named.items():
        regs[{"r0": 0, "r3": 3, "sp": 13}[name]] = value
    cpu.set_regs(regs, apsr=0)
    return regs


def refuse_at(cpu, address: int) -> None:
    """A mapped word that turns every write down: a stream on no gate."""
    cpu.map_stream(address, enable=NO_GATE, enable_mask=1)


def assert_stopped_untouched(cpu, before: list[int], where: int) -> None:
    """Stopped on the store, naming the refusing word, and nothing changed."""
    with pytest.raises(MemoryFault, match=f"0x{where:08x}"):
        cpu.step()
    assert cpu.get_regs().as_list() == before
    assert cpu.read_word(LAST) == UNTOUCHED


# --- Armv6-M ------------------------------------------------------------------


def test_stmia_that_reaches_a_refusing_word_writes_none(cpu):
    """The ticket's case: RAM, then a stream whose gate is unmapped."""
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, STMIA_R0_R1_R2)
    before = registers(cpu, r0=LAST)
    assert_stopped_untouched(cpu, before, EDGE)


def test_push_that_reaches_a_refusing_word_writes_none(cpu):
    """PUSH writes upward from SP minus the list, so r1 lands in RAM first
    and r2 is the word that refuses. SP is not moved either."""
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, PUSH_R1_R2)
    before = registers(cpu, sp=EDGE + 4)
    assert_stopped_untouched(cpu, before, EDGE)


def test_push_whose_lr_word_refuses_writes_none(cpu):
    """LR is the last word of a PUSH and was written by its own call."""
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, PUSH_R1_LR)
    before = registers(cpu, sp=EDGE + 4)
    assert_stopped_untouched(cpu, before, EDGE)


def test_a_refused_store_appends_nothing_to_an_earlier_stream(cpu):
    """The side effect that is not a store: a byte sent down a UART cannot be
    taken back by restarting the instruction."""
    cpu.map_register(GATE, 1)
    cpu.map_stream(UART, enable=GATE, enable_mask=1)
    refuse_at(cpu, UART + 4)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, STMIA_R0_R1_R2)
    before = registers(cpu, r0=UART)
    with pytest.raises(MemoryFault, match=f"0x{UART + 4:08x}"):
        cpu.step()
    assert cpu.get_regs().as_list() == before
    assert cpu.stream(UART) == b""


def test_a_refused_reset_request_leaves_the_word_before_it(cpu):
    """The System Control Space refuses too: VTOR then a keyed AIRCR write
    asking for SYSRESETREQ, which OH-312 stops on and OH-327 reports as a
    reset request rather than a fault. VTOR keeps its value."""
    cpu.write_word(SCB_VTOR, 0x00000000)
    place(cpu, STMIA_R0_R1_R2)
    before = registers(cpu, r0=SCB_VTOR)
    regs = list(before)
    regs[1], regs[2] = 0x20004000, VECTKEY | SYSRESETREQ
    cpu.set_regs(regs, apsr=0)
    with pytest.raises(ResetRequested):
        cpu.step()
    assert cpu.get_regs().as_list() == regs
    assert cpu.read_word(SCB_VTOR) == 0


def test_a_store_every_word_of_which_accepts_still_lands(cpu):
    """The negative control: the same STMIA into a stream that accepts."""
    cpu.map_register(GATE, 1)
    cpu.map_stream(EDGE, enable=GATE, enable_mask=1)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, STMIA_R0_R1_R2)
    registers(cpu, r0=LAST)
    cpu.step()
    assert cpu.read_word(LAST) == R1
    assert cpu.stream(EDGE) == bytes([R2 & 0xFF])
    assert cpu.get_regs().r[0] == LAST + 8


# --- Armv7E-M -----------------------------------------------------------------


def test_wide_stm_that_reaches_a_refusing_word_writes_none(cpu):
    cpu.set_profile(PROFILE_V7EM)
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, *STMIA_W_R0_R1_R2)
    before = registers(cpu, r0=LAST)
    assert_stopped_untouched(cpu, before, EDGE)


def test_wide_push_that_reaches_a_refusing_word_writes_none(cpu):
    cpu.set_profile(PROFILE_V7EM)
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, *PUSH_W_R1_R2)
    before = registers(cpu, sp=EDGE + 4)
    assert_stopped_untouched(cpu, before, EDGE)


def test_strd_whose_second_word_refuses_writes_neither(cpu):
    """STRD is two words and two calls, the shape of the others."""
    cpu.set_profile(PROFILE_V7EM)
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, *STRD_R1_R2_R0)
    before = registers(cpu, r0=LAST)
    assert_stopped_untouched(cpu, before, EDGE)


def enable_fpu(cpu) -> None:
    cpu.set_profile(PROFILE_V7EM)
    cpu.write_word(CPACR, CP10_CP11_FULL)
    cpu.set_fp([R1, R2] + [0] * 30, fpscr=0)


def test_vstm_that_reaches_a_refusing_word_writes_none(cpu):
    enable_fpu(cpu)
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, *VSTMIA_R0_S0_S1)
    before = registers(cpu, r0=LAST)
    assert_stopped_untouched(cpu, before, EDGE)


def test_vpush_that_reaches_a_refusing_word_writes_none(cpu):
    enable_fpu(cpu)
    refuse_at(cpu, EDGE)
    cpu.write_word(LAST, UNTOUCHED)
    place(cpu, *VPUSH_S0_S1)
    before = registers(cpu, sp=EDGE + 4)
    assert_stopped_untouched(cpu, before, EDGE)


def test_lazy_preservation_that_reaches_a_refusing_word_writes_none(cpu):
    """PreserveFPState writes seventeen words at FPCAR -- S0-S15, then FPSCR
    -- before the instruction that triggered it (B1.5.7, `begin` in vfp.cc).
    Here the FPSCR slot refuses, so S0-S15's sixteen words must not land and
    LSPACT must stay set for the next attempt."""
    enable_fpu(cpu)
    frame = EDGE - 0x40   # eight-byte aligned, as FPCAR requires
    cpu.write_word(FPCAR, frame)
    cpu.write_word(FPCCR, FPCCR_ASPEN | FPCCR_LSPEN | FPCCR_LSPACT)
    refuse_at(cpu, EDGE)
    for offset in range(0, 0x40, 4):
        cpu.write_word(frame + offset, UNTOUCHED)
    place(cpu, *VLDR_S2_R3)
    before = registers(cpu, r3=SRAM + 0x4000)
    with pytest.raises(MemoryFault, match=f"0x{EDGE:08x}"):
        cpu.step()
    assert cpu.get_regs().as_list() == before
    assert cpu.read_block(frame, 0x40) == UNTOUCHED.to_bytes(4, "little") * 16
    assert cpu.read_word(FPCCR) & FPCCR_LSPACT
