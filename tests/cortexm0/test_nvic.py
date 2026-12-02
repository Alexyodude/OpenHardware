# OpenHardware — the NVIC, PendSV, SVCall, and the priority that orders them.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this is for (OH-310)
#
# An RTOS cannot start without three things this core lacked: SVC taking
# SVCall, PendSV, and external interrupts pre-empting by priority. FreeRTOS's
# Cortex-M port issues `svc 0` to start its first task, pends PendSV to switch
# context, and needs a peripheral interrupt to pre-empt PendSV but not the
# other way round.
#
# ## Where the expectations come from
#
# **ARM DDI0403E B1.5.4** (execution priority, pre-emption, the tie-break),
# **B1.5.8** (exception return) and **B3.4** (the NVIC's registers), with
# DDI0419 B3.4 for the Armv6-M widths. rp2040js, this project's Armv6-M
# oracle for the frame, models no NVIC priorities -- it takes the
# lowest-numbered pending exception -- so it cannot answer the ordering
# question this file asks. Every expected value is derived by hand from those
# sections, and the image test is built so that priority order and
# exception-number order DISAGREE, which is the only way a test can tell the
# two rules apart.
#
# No `@pytest.mark.parametrize`: `tools/inventory.py` counts tests with `ast`.
# The profiles are a loop inside one test.

import pytest

from core.cortexm0.abi import (
    PROFILE_V6M,
    PROFILE_V7EM,
    MemoryFault,
    Unimplemented,
)

SCB_ICSR = 0xE000ED04
SCB_VTOR = 0xE000ED08
SCB_SHPR2 = 0xE000ED1C
SCB_SHPR3 = 0xE000ED20
NVIC_ISER = 0xE000E100
NVIC_ICER = 0xE000E180
NVIC_ISPR = 0xE000E200
NVIC_ICPR = 0xE000E280
NVIC_IPR = 0xE000E400

ICSR_PENDSVCLR = 1 << 27
ICSR_PENDSVSET = 1 << 28

EXC_SVCALL = 11
EXC_PENDSV = 14
EXC_SYSTICK = 15
EXC_IRQ0 = 16

EXC_RETURN_THREAD = 0xFFFFFFF9
EXC_RETURN_HANDLER = 0xFFFFFFF1

VECTORS = 0x20000000
PROGRAM = 0x20001000
#: One handler per exception number, 0x40 bytes apart, from here.
HANDLERS = 0x20004000
SCRATCH = 0x20008000
STACK_TOP = 0x2000C000
LOG = 0x2000D000

B_SELF = 0xE7FE
BX_LR = 0x4770
CPSID_I = 0xB672
CPSIE_I = 0xB662
SVC_0 = 0xDF00
UDF = 0xDE00


def movs(rd: int, imm: int) -> int:
    return 0x2000 | (rd << 8) | imm


def adds(rd: int, imm: int) -> int:
    return 0x3000 | (rd << 8) | imm


def str_(rt: int, rn: int) -> int:
    return 0x6000 | (rn << 3) | rt


def strb(rt: int, rn: int) -> int:
    return 0x7000 | (rn << 3) | rt


def ldrb(rt: int, rn: int) -> int:
    return 0x7800 | (rn << 3) | rt


def record(mark: int) -> list[int]:
    """Append `mark` to the log r7 points at. r7 is not stacked, so it is one
    pointer shared by every handler however deeply they nest."""
    return [movs(1, mark), strb(1, 7), adds(7, 1)]


@pytest.fixture(autouse=True)
def _back_to_armv6m(cpu):
    yield
    cpu.set_profile(PROFILE_V6M)


def handler_at(number: int) -> int:
    return HANDLERS + 0x40 * number


def lay_out(cpu, handlers: dict[int, list[int]], program: list[int]) -> None:
    """A vector table naming one handler per exception, and a program."""
    cpu.write_word(SCB_VTOR, VECTORS)
    for number, body in handlers.items():
        cpu.write_word(VECTORS + 4 * number, handler_at(number) | 1)
        for index, halfword in enumerate(body):
            cpu.write_halfword(handler_at(number) + 2 * index, halfword)
    for index, halfword in enumerate(program):
        cpu.write_halfword(PROGRAM + 2 * index, halfword)
    regs = [0] * 16
    regs[7] = LOG
    regs[13] = STACK_TOP
    regs[14] = 0xFFFFFFFF
    regs[15] = PROGRAM
    cpu.set_regs(regs, apsr=0)


def pc(cpu) -> int:
    return cpu.get_regs().r[15]


def ipsr(cpu) -> int:
    return cpu.read_word(SCB_ICSR) & 0x1FF


def store_byte(cpu, address: int, value: int) -> None:
    """A byte store as firmware makes one -- `strb` -- because the IPR bytes
    are the case a word write from the host cannot reach."""
    saved = cpu.get_regs()
    cpu.write_halfword(SCRATCH, strb(1, 0))
    regs = saved.as_list()
    regs[0], regs[1], regs[15] = address, value, SCRATCH
    cpu.set_regs(regs, apsr=saved.apsr)
    cpu.step()
    cpu.set_regs(saved.as_list(), apsr=saved.apsr)


def load_byte(cpu, address: int) -> int:
    saved = cpu.get_regs()
    cpu.write_halfword(SCRATCH, ldrb(1, 0))
    regs = saved.as_list()
    regs[0], regs[15] = address, SCRATCH
    cpu.set_regs(regs, apsr=saved.apsr)
    cpu.step()
    value = cpu.get_regs().r[1]
    cpu.set_regs(saved.as_list(), apsr=saved.apsr)
    return value


def set_priority(cpu, number: int, priority: int) -> None:
    """NVIC_SetPriority: an IRQ's IPR byte, or a system handler's SHPR byte."""
    if number >= EXC_IRQ0:
        store_byte(cpu, NVIC_IPR + number - EXC_IRQ0, priority)
    elif number == EXC_SVCALL:
        store_byte(cpu, SCB_SHPR2 + 3, priority)
    elif number == EXC_PENDSV:
        store_byte(cpu, SCB_SHPR3 + 2, priority)
    elif number == EXC_SYSTICK:
        store_byte(cpu, SCB_SHPR3 + 3, priority)


def log(cpu, length: int) -> list[int]:
    return list(cpu.read_block(LOG, length))


# --- the registers ----------------------------------------------------------


def test_the_enable_and_pending_banks_set_and_clear_by_writing_ones(cpu):
    """B3.4.4-B3.4.7: each bank is write-one-to-act, a zero changes nothing,
    and the set and clear addresses of a pair read back the same bits."""
    cpu.set_profile(PROFILE_V7EM)
    for word in (0, 1):
        cpu.write_word(NVIC_ISER + 4 * word, 0x00000005)
        cpu.write_word(NVIC_ISER + 4 * word, 0x00000100)
        assert cpu.read_word(NVIC_ISER + 4 * word) == 0x00000105
        assert cpu.read_word(NVIC_ICER + 4 * word) == 0x00000105
        cpu.write_word(NVIC_ICER + 4 * word, 0x00000001)
        assert cpu.read_word(NVIC_ISER + 4 * word) == 0x00000104

        cpu.write_word(NVIC_ISPR + 4 * word, 0x80000002)
        assert cpu.read_word(NVIC_ICPR + 4 * word) == 0x80000002
        cpu.write_word(NVIC_ICPR + 4 * word, 0x80000000)
        assert cpu.read_word(NVIC_ISPR + 4 * word) == 0x00000002


def test_armv6m_has_thirty_two_lines_and_no_second_bank_word(cpu):
    """DDI0419 B3.4: one word per bank. The second word is an address the
    part does not decode, so it faults here as any unmodelled one does."""
    cpu.set_profile(PROFILE_V6M)
    assert cpu.is_mapped(NVIC_ISER)
    assert cpu.is_mapped(NVIC_IPR + 4 * 7)
    assert not cpu.is_mapped(NVIC_ISER + 4)
    assert not cpu.is_mapped(NVIC_IPR + 4 * 8)
    cpu.set_profile(PROFILE_V7EM)
    assert cpu.is_mapped(NVIC_ISER + 4)
    assert cpu.is_mapped(NVIC_IPR + 4 * 15)
    assert not cpu.is_mapped(NVIC_ISER + 8)


def test_a_priority_byte_keeps_only_the_implemented_high_bits(cpu):
    """Two bits under Armv6-M, three under Armv7E-M (the nRF52840's
    __NVIC_PRIO_BITS); the rest read as zero whatever was written."""
    for profile, mask in ((PROFILE_V6M, 0xC0), (PROFILE_V7EM, 0xE0)):
        cpu.clear_registers()
        cpu.set_profile(profile)
        store_byte(cpu, NVIC_IPR + 5, 0xFF)
        assert load_byte(cpu, NVIC_IPR + 5) == mask
        assert cpu.read_word(NVIC_IPR + 4) == mask << 8
        cpu.write_word(NVIC_IPR, 0xFFFFFFFF)
        assert cpu.read_word(NVIC_IPR) == mask * 0x01010101
        # SHPR2's top byte is SVCall; SHPR3's top two are PendSV and SysTick.
        # Every other byte is reserved and reads as zero.
        cpu.write_word(SCB_SHPR2, 0xFFFFFFFF)
        cpu.write_word(SCB_SHPR3, 0xFFFFFFFF)
        assert cpu.read_word(SCB_SHPR2) == mask << 24
        assert cpu.read_word(SCB_SHPR3) == (mask << 24) | (mask << 16)


def test_pendsvset_pends_pendsv_and_pendsvclr_clears_it(cpu):
    assert cpu.read_word(SCB_ICSR) & ICSR_PENDSVSET == 0
    cpu.write_word(SCB_ICSR, ICSR_PENDSVSET)
    assert cpu.read_word(SCB_ICSR) & ICSR_PENDSVSET
    cpu.write_word(SCB_ICSR, ICSR_PENDSVCLR)
    assert cpu.read_word(SCB_ICSR) & ICSR_PENDSVSET == 0


# --- taking one -------------------------------------------------------------


def test_an_enabled_pending_irq_is_taken_through_vector_sixteen_plus_n(cpu):
    lay_out(cpu, {EXC_IRQ0 + 3: [B_SELF]}, [B_SELF])
    cpu.write_word(NVIC_ISPR, 1 << 3)
    # Pending and not enabled: never taken, and still pending.
    for _ in range(5):
        cpu.step()
    assert pc(cpu) == PROGRAM
    assert cpu.read_word(NVIC_ISPR) == 1 << 3

    cpu.write_word(NVIC_ISER, 1 << 3)
    cpu.step()
    assert pc(cpu) == handler_at(EXC_IRQ0 + 3)
    assert ipsr(cpu) == EXC_IRQ0 + 3
    assert cpu.get_regs().r[14] == EXC_RETURN_THREAD
    # Entry clears the pending bit; the stacked return address is the
    # instruction that had not yet run.
    assert cpu.read_word(NVIC_ISPR) == 0
    assert cpu.read_word(cpu.get_regs().r[13] + 0x18) == PROGRAM


def test_pendsv_is_taken_through_vector_fourteen(cpu):
    lay_out(cpu, {EXC_PENDSV: [B_SELF]}, [B_SELF])
    cpu.write_word(SCB_ICSR, ICSR_PENDSVSET)
    cpu.step()
    assert pc(cpu) == handler_at(EXC_PENDSV)
    assert ipsr(cpu) == EXC_PENDSV
    assert cpu.read_word(SCB_ICSR) & ICSR_PENDSVSET == 0


def test_two_pending_are_taken_lowest_priority_value_first(cpu):
    """B1.5.4: priority decides, not exception number. IRQ0 is number 16 and
    PendSV 14, and IRQ0 goes first because its priority value is lower."""
    lay_out(cpu, {EXC_PENDSV: [B_SELF], EXC_IRQ0: [B_SELF]}, [B_SELF])
    set_priority(cpu, EXC_PENDSV, 0x80)
    set_priority(cpu, EXC_IRQ0, 0x40)
    cpu.write_word(NVIC_ISER, 1)
    cpu.write_word(NVIC_ISPR, 1)
    cpu.write_word(SCB_ICSR, ICSR_PENDSVSET)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0


def test_equal_priorities_go_to_the_lower_exception_number(cpu):
    lay_out(cpu, {EXC_PENDSV: [B_SELF], EXC_IRQ0: [B_SELF]}, [B_SELF])
    cpu.write_word(NVIC_ISER, 1)
    cpu.write_word(NVIC_ISPR, 1)
    cpu.write_word(SCB_ICSR, ICSR_PENDSVSET)
    cpu.step()
    assert ipsr(cpu) == EXC_PENDSV


def test_primask_holds_every_configurable_exception(cpu):
    lay_out(cpu, {EXC_IRQ0: [B_SELF]}, [CPSID_I, B_SELF])
    cpu.step()
    cpu.write_word(NVIC_ISER, 1)
    cpu.write_word(NVIC_ISPR, 1)
    for _ in range(5):
        cpu.step()
    assert ipsr(cpu) == 0
    assert cpu.read_word(NVIC_ISPR) == 1


# --- pre-emption, tail-chaining and nesting ---------------------------------


def test_a_strictly_higher_priority_pre_empts_a_running_handler(cpu):
    lay_out(cpu, {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [B_SELF]}, [B_SELF])
    set_priority(cpu, EXC_IRQ0, 0x80)
    set_priority(cpu, EXC_IRQ0 + 1, 0x40)
    cpu.write_word(NVIC_ISER, 0b11)
    cpu.write_word(NVIC_ISPR, 0b01)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0
    cpu.write_word(NVIC_ISPR, 0b10)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    # Nested: the handler's EXC_RETURN says it came from Handler mode, and the
    # interrupted handler's number is in the stacked xPSR.
    assert cpu.get_regs().r[14] == EXC_RETURN_HANDLER
    assert cpu.read_word(cpu.get_regs().r[13] + 0x1C) & 0x1FF == EXC_IRQ0


def test_an_equal_priority_waits_and_is_tail_chained_on_return(cpu):
    lay_out(cpu, {EXC_IRQ0: [BX_LR], EXC_IRQ0 + 1: [B_SELF]}, [B_SELF])
    cpu.write_word(NVIC_ISER, 0b11)
    cpu.write_word(NVIC_ISPR, 0b01)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0
    cpu.write_word(NVIC_ISPR, 0b10)
    # The IRQ0 handler's `bx lr` runs: same priority does not pre-empt.
    cpu.step()
    assert ipsr(cpu) == 0
    assert pc(cpu) == PROGRAM
    # And the waiting one is taken at the next step, from Thread mode.
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    assert cpu.get_regs().r[14] == EXC_RETURN_THREAD


def test_returning_from_a_nested_handler_restores_the_outer_priority(cpu):
    """IRQ0 at 0x40 is pre-empted by IRQ1 at 0x00. While IRQ1 runs, IRQ2 at
    0x80 becomes pending. When IRQ1 returns the execution priority is IRQ0's
    0x40 again -- not 256 -- so IRQ2 still waits until IRQ0 returns too."""
    lay_out(
        cpu,
        {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [BX_LR], EXC_IRQ0 + 2: [B_SELF]},
        [B_SELF],
    )
    set_priority(cpu, EXC_IRQ0, 0x40)
    set_priority(cpu, EXC_IRQ0 + 1, 0x00)
    set_priority(cpu, EXC_IRQ0 + 2, 0x80)
    cpu.write_word(NVIC_ISER, 0b111)
    cpu.write_word(NVIC_ISPR, 0b001)
    cpu.step()
    cpu.write_word(NVIC_ISPR, 0b010)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    cpu.write_word(NVIC_ISPR, 0b100)
    cpu.step()  # IRQ1's bx lr
    assert ipsr(cpu) == EXC_IRQ0
    assert pc(cpu) == handler_at(EXC_IRQ0)
    for _ in range(3):
        cpu.step()
    assert ipsr(cpu) == EXC_IRQ0
    assert cpu.read_word(NVIC_ISPR) == 0b100


def test_the_execution_priority_is_over_every_active_handler_not_the_last(cpu):
    """B1.5.4 takes the minimum over ALL active exceptions. IRQ0 at 0x40 is
    pre-empted by IRQ1, whose priority the host then lowers to 0xC0. IRQ2 at
    0x80 is above IRQ1 now but still below IRQ0, which is active underneath,
    so it must wait. A core that read the priority from IPSR alone would let
    it in."""
    lay_out(
        cpu,
        {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [B_SELF], EXC_IRQ0 + 2: [B_SELF]},
        [B_SELF],
    )
    set_priority(cpu, EXC_IRQ0, 0x40)
    set_priority(cpu, EXC_IRQ0 + 1, 0x00)
    set_priority(cpu, EXC_IRQ0 + 2, 0x80)
    cpu.write_word(NVIC_ISER, 0b111)
    cpu.write_word(NVIC_ISPR, 0b001)
    cpu.step()
    cpu.write_word(NVIC_ISPR, 0b010)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    set_priority(cpu, EXC_IRQ0 + 1, 0xC0)
    cpu.write_word(NVIC_ISPR, 0b100)
    for _ in range(3):
        cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    assert cpu.read_word(NVIC_ISPR) == 0b100


def test_an_unpaired_exception_return_is_refused(cpu):
    """B1.5.8: returning to Thread mode with another handler still active is
    the part's INVPC UsageFault. This core takes none, so it stops."""
    lay_out(cpu, {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [B_SELF]}, [B_SELF])
    set_priority(cpu, EXC_IRQ0, 0x80)
    cpu.write_word(NVIC_ISER, 0b11)
    cpu.write_word(NVIC_ISPR, 0b01)
    cpu.step()
    cpu.write_word(NVIC_ISPR, 0b10)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0 + 1
    regs = cpu.get_regs().as_list()
    regs[14] = EXC_RETURN_THREAD
    cpu.set_regs(regs, apsr=cpu.get_regs().apsr)
    cpu.write_halfword(handler_at(EXC_IRQ0 + 1), BX_LR)
    # Reported as the return's fault, the way every refused EXC_RETURN is.
    with pytest.raises(MemoryFault):
        cpu.step()
    assert pc(cpu) == handler_at(EXC_IRQ0 + 1)
    assert ipsr(cpu) == EXC_IRQ0 + 1


def test_a_return_whose_stacked_ipsr_was_forged_is_refused(cpu):
    """B1.5.8 checks the frame's IPSR before restoring it: a return to Thread
    mode resumes exception 0, and one to Handler mode resumes an exception
    still active underneath. A handler that overwrites its own stacked xPSR
    -- out of range, a live number from Thread, a number that is not active
    -- is refused, and nothing it returned to is committed."""
    forged = [
        (EXC_RETURN_THREAD, 0x100, 1),
        (EXC_RETURN_THREAD, EXC_IRQ0 + 1, 1),
        (EXC_RETURN_HANDLER, EXC_IRQ0 + 2, 2),
        (EXC_RETURN_HANDLER, 0, 2),
    ]
    for exc_return, number, depth in forged:
        cpu.clear_registers()
        lay_out(cpu, {EXC_IRQ0: [B_SELF], EXC_IRQ0 + 1: [BX_LR]}, [B_SELF])
        set_priority(cpu, EXC_IRQ0, 0x80)
        cpu.write_word(NVIC_ICPR, 0xFFFFFFFF)
        cpu.write_word(NVIC_ISER, 0b11)
        cpu.write_word(NVIC_ISPR, 0b01)
        cpu.step()
        if depth == 2:
            cpu.write_word(NVIC_ISPR, 0b10)
            cpu.step()
        top = EXC_IRQ0 + depth - 1
        assert ipsr(cpu) == top
        regs = cpu.get_regs().as_list()
        regs[14] = exc_return
        cpu.set_regs(regs, apsr=cpu.get_regs().apsr)
        frame = regs[13]
        cpu.write_word(frame + 28, (cpu.read_word(frame + 28) & ~0x1FF) | number)
        cpu.write_halfword(handler_at(top), BX_LR)
        with pytest.raises(MemoryFault):
            cpu.step()
        assert pc(cpu) == handler_at(top), (exc_return, number)
        assert ipsr(cpu) == top, (exc_return, number)


def test_an_exception_that_cannot_be_stacked_stops_rather_than_runs_on(cpu):
    """A pending exception whose frame lands outside memory is a fault, not a
    reason to execute the next instruction as if nothing were due."""
    lay_out(cpu, {EXC_IRQ0: [B_SELF]}, [movs(0, 1), B_SELF])
    regs = cpu.get_regs().as_list()
    regs[13] = 0x10000000  # nothing is mapped here
    cpu.set_regs(regs, apsr=0)
    cpu.write_word(NVIC_ISER, 1)
    cpu.write_word(NVIC_ISPR, 1)
    with pytest.raises(MemoryFault):
        cpu.step()
    assert pc(cpu) == PROGRAM
    assert cpu.get_regs().r[0] == 0
    assert cpu.read_word(NVIC_ISPR) == 1


# --- SVC --------------------------------------------------------------------


def test_svc_takes_svcall_with_the_next_instruction_stacked(cpu):
    lay_out(cpu, {EXC_SVCALL: [B_SELF]}, [SVC_0, B_SELF])
    cpu.step()
    assert pc(cpu) == handler_at(EXC_SVCALL)
    assert ipsr(cpu) == EXC_SVCALL
    assert cpu.get_regs().r[14] == EXC_RETURN_THREAD
    assert cpu.read_word(cpu.get_regs().r[13] + 0x18) == PROGRAM + 2


def test_svc_and_its_handler_return_resume_after_the_svc(cpu):
    lay_out(cpu, {EXC_SVCALL: [BX_LR]}, [SVC_0, movs(0, 7), B_SELF])
    for _ in range(3):
        cpu.step()
    assert ipsr(cpu) == 0
    assert cpu.get_regs().r[0] == 7


def test_svc_that_could_not_pre_empt_is_refused_untouched(cpu):
    """Under PRIMASK, or from a handler at SVCall's priority or above, the
    part escalates to HardFault. This core takes none, so it refuses."""
    lay_out(cpu, {EXC_SVCALL: [B_SELF]}, [CPSID_I, SVC_0])
    cpu.step()
    before = cpu.get_regs().as_list()
    with pytest.raises(Unimplemented):
        cpu.step()
    assert cpu.get_regs().as_list() == before

    cpu.clear_registers()  # PRIMASK off again
    lay_out(cpu, {EXC_SVCALL: [B_SELF], EXC_IRQ0: [SVC_0]}, [B_SELF])
    set_priority(cpu, EXC_SVCALL, 0x40)
    set_priority(cpu, EXC_IRQ0, 0x40)
    cpu.write_word(NVIC_ISER, 1)
    cpu.write_word(NVIC_ISPR, 1)
    cpu.step()
    assert ipsr(cpu) == EXC_IRQ0
    before = cpu.get_regs().as_list()
    with pytest.raises(Unimplemented):
        cpu.step()
    assert cpu.get_regs().as_list() == before
    assert ipsr(cpu) == EXC_IRQ0


# --- the done-when: an image whose handlers record their order ---------------


def test_an_image_runs_its_handlers_in_the_order_priority_gives(cpu):
    """Thread code pends PendSV and IRQ0 with interrupts masked, unmasks, and
    then issues SVC. Each handler appends its mark to a log.

    Priorities: IRQ1 0x00, SVCall 0x00, IRQ0 0x40, PendSV 0x80.

    - IRQ0 wins over PendSV on priority although its number is higher: 0x10.
    - IRQ0 pends IRQ1, which pre-empts it at once: 0x20, then IRQ0 resumes:
      0x11.
    - IRQ0 returns; PendSV, still pending, tail-chains: 0x30.
    - PendSV issues SVC; SVCall's 0x00 beats PendSV's 0x80, so it pre-empts:
      0x40, and PendSV resumes: 0x31.
    - Back in Thread mode the SVC there takes SVCall again: 0x40.

    Taking exceptions by number instead would run PendSV (14) before IRQ0
    (16) and log 0x30 first.
    """
    for profile in (PROFILE_V6M, PROFILE_V7EM):
        cpu.clear_registers()
        cpu.clear_memory()
        cpu.set_profile(profile)
        program = [
            CPSID_I,
            str_(3, 2),        # ICSR = PENDSVSET
            movs(1, 0b01),
            str_(1, 4),        # ISPR = IRQ0
            CPSIE_I,
            SVC_0,
            B_SELF,
        ]
        handlers = {
            EXC_IRQ0: [*record(0x10), movs(1, 0b10), str_(1, 4),
                       *record(0x11), BX_LR],
            EXC_IRQ0 + 1: [*record(0x20), BX_LR],
            EXC_PENDSV: [*record(0x30), SVC_0, *record(0x31), BX_LR],
            EXC_SVCALL: [*record(0x40), BX_LR],
        }
        lay_out(cpu, handlers, program)
        set_priority(cpu, EXC_IRQ0 + 1, 0x00)
        set_priority(cpu, EXC_SVCALL, 0x00)
        set_priority(cpu, EXC_IRQ0, 0x40)
        set_priority(cpu, EXC_PENDSV, 0x80)
        cpu.write_word(NVIC_ISER, 0b11)
        regs = cpu.get_regs().as_list()
        regs[2], regs[3], regs[4] = SCB_ICSR, ICSR_PENDSVSET, NVIC_ISPR
        cpu.set_regs(regs, apsr=0)

        end = PROGRAM + 2 * (len(program) - 1)
        for _ in range(200):
            if pc(cpu) == end and ipsr(cpu) == 0:
                break
            cpu.step()
        else:
            raise AssertionError(f"never reached the end; pc=0x{pc(cpu):08x}")

        assert log(cpu, 7) == [0x10, 0x20, 0x11, 0x30, 0x40, 0x31, 0x40], profile
        assert cpu.get_regs().r[13] == STACK_TOP
        assert cpu.read_word(NVIC_ISPR) == 0
        assert cpu.read_word(SCB_ICSR) & ICSR_PENDSVSET == 0
