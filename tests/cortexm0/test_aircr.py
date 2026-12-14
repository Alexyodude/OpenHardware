# OpenHardware — AIRCR: priority grouping, the write key, and reset requests.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this is for (OH-312)
#
# FreeRTOS's Cortex-M4 port reads AIRCR under configASSERT to check PRIGROUP,
# and CMSIS's NVIC_SetPriorityGrouping and NVIC_SystemReset write it with
# VECTKEY 0x05FA. Unmapped, every one of those accesses faulted.
#
# ## Where the expectations come from
#
# **ARM DDI0403E B3.2.6** (AIRCR's fields, and that a write without VECTKEY
# is ignored), **B1.5.4** (PRIGROUP splits a priority into a group priority,
# bits [7:PRIGROUP+1], and a subpriority, and only the group pre-empts), and
# **DDI0419 B3.2.6** (Armv6-M's AIRCR, which has no PRIGROUP). Every value is
# derived by hand from those sections: no oracle here models PRIGROUP.
#
# Priorities are Armv7E-M's three implemented bits, 0x00..0xE0. PRIGROUP 5
# makes bits [7:6] the group and bit 5 the subpriority, so 0x40 and 0x60 are
# one group and 0x20 is a higher one.
#
# No `@pytest.mark.parametrize`: `tools/inventory.py` counts tests with `ast`.

import pytest

from core.cortexm0.abi import (PROFILE_V6M, PROFILE_V7EM, MEMORY_FAULT,
                                RESET_REQUESTED, MemoryFault, ResetRequested)

SCB_ICSR = 0xE000ED04
SCB_VTOR = 0xE000ED08
SCB_AIRCR = 0xE000ED0C
NVIC_ISER = 0xE000E100
NVIC_ISPR = 0xE000E200
NVIC_IPR = 0xE000E400

VECTKEY = 0x05FA << 16
#: What AIRCR reads with PRIGROUP 0: VECTKEYSTAT, and ENDIANNESS 0 (little).
AIRCR_RESET = 0xFA050000
SYSRESETREQ = 1 << 2
VECTCLRACTIVE = 1 << 1
VECTRESET = 1 << 0

EXC_IRQ0 = 16
EXC_RETURN_HANDLER = 0xFFFFFFF1
EXC_RETURN_THREAD = 0xFFFFFFF9

VECTORS = 0x20000000
PROGRAM = 0x20001000
HANDLERS = 0x20004000
STACK_TOP = 0x2000C000

B_SELF = 0xE7FE
BX_LR = 0x4770
STR_R1_R0 = 0x6001  # str r1, [r0]
STRB_R1_R0 = 0x7001  # strb r1, [r0]


@pytest.fixture(autouse=True)
def _back_to_armv6m(cpu):
    yield
    cpu.set_profile(PROFILE_V6M)


def prigroup(cpu, value: int) -> None:
    """NVIC_SetPriorityGrouping: a keyed word write."""
    cpu.write_word(SCB_AIRCR, VECTKEY | (value << 8))


def handler_at(number: int) -> int:
    return HANDLERS + 0x40 * number


def lay_out(cpu, handlers: dict[int, list[int]], program: list[int]) -> None:
    cpu.write_word(SCB_VTOR, VECTORS)
    for number, body in handlers.items():
        cpu.write_word(VECTORS + 4 * number, handler_at(number) | 1)
        for index, halfword in enumerate(body):
            cpu.write_halfword(handler_at(number) + 2 * index, halfword)
    for index, halfword in enumerate(program):
        cpu.write_halfword(PROGRAM + 2 * index, halfword)
    regs = [0] * 16
    regs[13] = STACK_TOP
    regs[14] = 0xFFFFFFFF
    regs[15] = PROGRAM
    cpu.set_regs(regs, apsr=0)


def irq_priorities(cpu, *priorities: int) -> None:
    """IRQ n's IPR byte, for n from 0, all enabled."""
    word = 0
    for line, priority in enumerate(priorities):
        word |= priority << (8 * line)
    cpu.write_word(NVIC_IPR, word)
    cpu.write_word(NVIC_ISER, (1 << len(priorities)) - 1)


def ipsr(cpu) -> int:
    return cpu.read_word(SCB_ICSR) & 0x1FF


def running_irq0_with(cpu, group: int, handlers: dict[int, list[int]],
                      *priorities: int) -> None:
    """Armv7E-M, PRIGROUP `group`, IRQ0's handler entered from Thread mode."""
    cpu.set_profile(PROFILE_V7EM)
    lay_out(cpu, handlers, [B_SELF])
    prigroup(cpu, group)
    irq_priorities(cpu, *priorities)
    cpu.write_word(NVIC_ISPR, 1)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0


# --- the register -----------------------------------------------------------


def test_aircr_reads_its_key_status_little_endian_and_prigroup_zero(cpu):
    """B3.2.6: VECTKEYSTAT reads 0xFA05, ENDIANNESS 0 is little-endian, and
    PRIGROUP resets to 0. Armv6-M has the same register without PRIGROUP."""
    for profile in (PROFILE_V6M, PROFILE_V7EM):
        cpu.clear_registers()
        cpu.set_profile(profile)
        assert cpu.is_mapped(SCB_AIRCR)
        assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET


def test_only_a_keyed_word_write_sets_prigroup(cpu):
    cpu.set_profile(PROFILE_V7EM)
    prigroup(cpu, 5)
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET | (5 << 8)
    # Without VECTKEY the write is ignored, B3.2.6. A halfword cannot carry
    # the key at all, so it is ignored too.
    cpu.write_word(SCB_AIRCR, 3 << 8)
    cpu.write_halfword(SCB_AIRCR, 3 << 8)
    cpu.write_word(SCB_AIRCR, 0xFA05_0000 | (3 << 8))
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET | (5 << 8)
    # Nor does a narrow write that does put the key where it belongs: the
    # top halfword alone, or a byte of it, is not a keyed write of PRIGROUP.
    cpu.write_halfword(SCB_AIRCR + 2, 0x05FA)
    lay_out(cpu, {}, [STRB_R1_R0, B_SELF])
    regs = cpu.get_regs().as_list()
    regs[0], regs[1] = SCB_AIRCR + 3, 0x05
    cpu.set_regs(regs, apsr=0)
    cpu.step()
    assert cpu.get_regs().r[15] == PROGRAM + 2
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET | (5 << 8)
    # ENDIANNESS and the reserved bits are not writable; PRIGROUP is.
    cpu.write_word(SCB_AIRCR, VECTKEY | 0xF8F8)
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET


def test_armv6m_has_no_prigroup(cpu):
    """DDI0419 B3.2.6: bits 10:8 are reserved on Armv6-M."""
    cpu.set_profile(PROFILE_V6M)
    prigroup(cpu, 5)
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET
    # Nor does one set under Armv7E-M survive a switch to Armv6-M.
    cpu.set_profile(PROFILE_V7EM)
    prigroup(cpu, 5)
    cpu.set_profile(PROFILE_V6M)
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET


def test_armv6m_ignores_vectreset(cpu):
    """Bit 0 is reserved on Armv6-M, so a keyed write setting it is an
    ordinary keyed write there, not a reset request."""
    cpu.set_profile(PROFILE_V6M)
    cpu.write_word(SCB_AIRCR, VECTKEY | VECTRESET)
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET
    with pytest.raises(MemoryFault, match="0xe000ed0c"):
        cpu.write_word(SCB_AIRCR, VECTKEY | SYSRESETREQ)


# --- grouping ---------------------------------------------------------------


def test_a_lower_subpriority_in_the_same_group_does_not_pre_empt(cpu):
    """IRQ0 at 0x60 runs; IRQ1 at 0x40 is lower in value but in the same
    group under PRIGROUP 5, so it waits and is tail-chained when IRQ0
    returns. Without grouping 0x40 < 0x60 would pre-empt."""
    running_irq0_with(
        cpu, 5, {EXC_IRQ0: [BX_LR], EXC_IRQ0 + 1: [B_SELF]}, 0x60, 0x40)
    cpu.write_word(NVIC_ISPR, 0b10)
    cpu.step()  # IRQ0's bx lr: not pre-empted, so it runs and returns.
    assert ipsr(cpu) == 0
    assert cpu.read_word(NVIC_ISPR) == 0b10
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    assert cpu.get_regs().r[14] == EXC_RETURN_THREAD


def test_a_higher_group_pre_empts(cpu):
    """IRQ1 at 0x20 is group 0 under PRIGROUP 5, above IRQ0's group 0x40."""
    running_irq0_with(
        cpu, 5, {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [B_SELF]}, 0x60, 0x20)
    cpu.write_word(NVIC_ISPR, 0b10)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    assert cpu.get_regs().r[14] == EXC_RETURN_HANDLER


def test_with_every_bit_a_group_bit_the_lower_value_pre_empts(cpu):
    """PRIGROUP 4 leaves all three implemented bits group bits, so 0x40
    pre-empts 0x60: what PRIGROUP 5 stopped is the field's doing."""
    running_irq0_with(
        cpu, 4, {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [B_SELF]}, 0x60, 0x40)
    cpu.write_word(NVIC_ISPR, 0b10)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1


def test_prigroup_seven_means_nothing_pre_empts(cpu):
    """Every bit is subpriority, so every priority is group 0."""
    running_irq0_with(
        cpu, 7, {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [B_SELF]}, 0xE0, 0x00)
    cpu.write_word(NVIC_ISPR, 0b10)
    for _ in range(3):
        cpu.step()
    assert ipsr(cpu) == EXC_IRQ0
    assert cpu.read_word(NVIC_ISPR) == 0b10


# --- reset requests ---------------------------------------------------------


def test_a_keyed_reset_request_stops_rather_than_resets(cpu):
    """NVIC_SystemReset writes VECTKEY | PRIGROUP | SYSRESETREQ and spins.
    Resetting is a board's decision and no board here makes it; ignoring it
    would leave the program spinning silently. So the store stops, PC on it
    and AIRCR untouched -- PRIGROUP included. VECTRESET and VECTCLRACTIVE
    are debug-only, UNPREDICTABLE otherwise, and stop the same way.

    The stop is a reset request of its own, not a MemoryFault (OH-327): the
    message an unmapped peripheral gets told a caller nothing it could act
    on without parsing it."""
    cpu.set_profile(PROFILE_V7EM)
    for request in (SYSRESETREQ, VECTCLRACTIVE, VECTRESET):
        lay_out(cpu, {}, [STR_R1_R0, B_SELF])
        regs = cpu.get_regs().as_list()
        regs[0], regs[1] = SCB_AIRCR, VECTKEY | (3 << 8) | request
        cpu.set_regs(regs, apsr=0)
        with pytest.raises(ResetRequested, match="0x20001000"):
            cpu.step()
        assert cpu.get_regs().r[15] == PROGRAM
        assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET


def test_a_reset_request_and_a_missing_register_are_told_apart(cpu):
    """**The point of OH-327.** The same `str r1, [r0]`, once at an address
    nothing maps and once at AIRCR with SYSRESETREQ, stops with step results
    2 and 4 -- read raw off `cortexm0_step`, so no message is parsed -- and
    raises `MemoryFault` and `ResetRequested`, neither of which is the other.
    PC is on the store both times."""
    unmapped = 0x40000000
    raw = cpu._lib.cortexm0_step
    for address, value, code in ((unmapped, 1, MEMORY_FAULT),
                                 (SCB_AIRCR, VECTKEY | SYSRESETREQ, RESET_REQUESTED)):
        lay_out(cpu, {}, [STR_R1_R0, B_SELF])
        regs = cpu.get_regs().as_list()
        regs[0], regs[1] = address, value
        cpu.set_regs(regs, apsr=0)
        assert raw(cpu._handle) == code
        assert cpu.get_regs().r[15] == PROGRAM
    assert not issubclass(ResetRequested, MemoryFault)
    assert not issubclass(MemoryFault, ResetRequested)
    lay_out(cpu, {}, [STR_R1_R0, B_SELF])
    regs = cpu.get_regs().as_list()
    regs[0], regs[1] = unmapped, 1
    cpu.set_regs(regs, apsr=0)
    with pytest.raises(MemoryFault, match="0x40000000"):
        cpu.step()


def test_a_reset_request_does_not_colour_the_next_stop(cpu):
    """A refused return notes no fault address, so a reason left over from
    the previous step would have it reported as a reset. Each step starts
    with none: after a reset stop, a handler returning through an EXC_RETURN
    with a cleared bit (OH-293) stops as the MemoryFault it is."""
    BX_R1 = 0x4708
    lay_out(cpu, {EXC_IRQ0: [BX_R1]}, [STR_R1_R0, B_SELF])
    regs = cpu.get_regs().as_list()
    regs[0], regs[1] = SCB_AIRCR, VECTKEY | SYSRESETREQ
    cpu.set_regs(regs, apsr=0)
    with pytest.raises(ResetRequested):
        cpu.step()
    irq_priorities(cpu, 0x00)
    cpu.write_word(NVIC_ISPR, 1)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0
    regs = cpu.get_regs().as_list()
    regs[1] = 0xF0000009
    cpu.set_regs(regs, apsr=cpu.get_regs().apsr)
    with pytest.raises(MemoryFault):
        cpu.step()


def test_an_unkeyed_reset_request_is_ignored(cpu):
    lay_out(cpu, {}, [STR_R1_R0, B_SELF])
    regs = cpu.get_regs().as_list()
    regs[0], regs[1] = SCB_AIRCR, SYSRESETREQ
    cpu.set_regs(regs, apsr=0)
    cpu.step()
    assert cpu.get_regs().r[15] == PROGRAM + 2
    assert cpu.read_word(SCB_AIRCR) == AIRCR_RESET
