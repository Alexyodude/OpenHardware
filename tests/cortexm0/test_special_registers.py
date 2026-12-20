# OpenHardware — the special registers an RTOS needs: two stack pointers,
# BASEPRI, FAULTMASK and CONTROL (OH-288).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What is being checked against what
#
# **ARM DDI0403E, by hand.** `MRS` and `MSR` are B5.2.2 and B5.2.3; the
# execution priority BASEPRI and FAULTMASK raise is B1.5.4; exception entry
# and return on the process stack are B1.5.6 to B1.5.8. Unicorn 2.1.4 was run
# on the same `MSR` and `MRS` forms while this was written and agreed on
# every register-level answer asserted below. Nothing here is a vector,
# because neither oracle can produce one: `tools/m4_oracle.py`'s format
# carries r0-r15 and APSR, and an `MSR PSP` or `MSR BASEPRI` changes neither.
# Vectoring them is its own ticket.
#
# ## The scheduler at the end
#
# `test_two_tasks_switch_through_pendsv_the_way_freertos_does` is FreeRTOS's
# ARM_CM4F port with the function calls inlined: `vPortSVCHandler` starts the
# first task on the process stack and `xPortPendSVHandler` switches between
# two. Every special register this ticket adds is used there, in the order
# the port uses it. Without them no RTOS image runs on the Armv7E-M core.

import pytest

from tools import m4_oracle

CODE = m4_oracle.CODE
SANDBOX = m4_oracle.SANDBOX

#: Where `place_code` leaves SP: the main stack, until a test moves to PSP.
MSP0 = SANDBOX + 0x4000
#: A process stack, eight-byte aligned, well clear of the main one.
PSP0 = SANDBOX + 0x6000

#: The vector table, and room for a handler every 0x100 bytes above it.
VECTORS = SANDBOX
HANDLERS = SANDBOX + 0x400

SCB_ICSR = 0xE000ED04
SCB_VTOR = 0xE000ED08
SCB_AIRCR = 0xE000ED0C
SCB_SHPR2 = 0xE000ED1C
SCB_SHPR3 = 0xE000ED20
ICSR_PENDSVSET = 1 << 28
ICSR_PENDSTSET = 1 << 26

FPCCR = 0xE000EF34
FPCAR = 0xE000EF38
FPCCR_LSPACT = 1
CPACR = 0xE000ED88
CP10_CP11_FULL = 0xF << 20

SVCALL = 11
PENDSV = 14
SYSTICK = 15

#: SYSm, B5.1.1.
MSP, PSP, PRIMASK, BASEPRI, BASEPRI_MAX, FAULTMASK, CONTROL = 8, 9, 16, 17, 18, 19, 20

#: CONTROL's bits.
NPRIV, SPSEL, FPCA = 1, 2, 4

NOP = 0xBF00
BX_LR = 0x4770
B_SELF = 0xE7FE
CPSID_F = 0xB671
CPSIE_F = 0xB661
CPSID_IF = 0xB673
CPSIE_I = 0xB662
ISB = [0xF3BF, 0x8F6F]


def mrs(rd: int, sysm: int) -> list[int]:
    return [0xF3EF, 0x8000 | rd << 8 | sysm]


def msr(sysm: int, rn: int) -> list[int]:
    return [0xF380 | rn, 0x8800 | sysm]


def mov_from(rd: int, rm: int) -> int:
    """`MOV Rd, Rm`, the narrow form that reaches SP and LR."""
    return 0x4600 | (rd & 8) << 4 | rm << 3 | (rd & 7)


def movs(rd: int, imm8: int) -> int:
    return 0x2000 | rd << 8 | imm8


def mov32(rd: int, value: int) -> list[int]:
    """`MOVW` and `MOVT`: `value` into `rd` without a literal pool."""
    def wide(base: int, imm16: int) -> list[int]:
        return [base | (imm16 >> 11 & 1) << 10 | imm16 >> 12,
                (imm16 >> 8 & 7) << 12 | rd << 8 | (imm16 & 0xFF)]
    return wide(0xF240, value & 0xFFFF) + wide(0xF2C0, value >> 16)


def place(cpu, address: int, halfwords: list[int]) -> None:
    cpu.write_block(address, b"".join(h.to_bytes(2, "little") for h in halfwords))


@pytest.fixture
def abi():
    return pytest.importorskip("core.cortexm0.abi")


@pytest.fixture
def m4(cpu, abi):
    """The session core under Armv7E-M, and back to Armv6-M afterwards.

    FPCA is cleared on the way in and out, as `test_vfp.py`'s fixture does:
    `clear_registers` does not reset it, and an exception return here sets
    it, which would hand every later test an extended frame."""
    cpu.set_profile(abi.PROFILE_V7EM)
    cpu.set_fp([0] * 32, 0)
    yield cpu
    cpu.set_fp([0] * 32, 0)
    cpu.set_profile(abi.PROFILE_V6M)


def start(cpu, halfwords: list[int], regs: dict[int, int] | None = None) -> None:
    """Thread mode on the main stack at MSP0, PC at the first halfword."""
    cpu.set_itstate(0)
    place(cpu, CODE, halfwords + [B_SELF])
    values = [0] * 16
    for register, value in (regs or {}).items():
        values[register] = value
    values[13] = MSP0
    values[15] = CODE
    cpu.set_regs(values, 0)


def handlers(cpu, code: dict[int, list[int]]) -> dict[int, int]:
    """Install each exception's handler; where each one is."""
    cpu.write_word(SCB_VTOR, VECTORS)
    where = {}
    for slot, (number, halfwords) in enumerate(sorted(code.items())):
        where[number] = HANDLERS + 0x100 * slot
        place(cpu, where[number], halfwords)
        cpu.write_word(VECTORS + 4 * number, where[number] | 1)
    return where


def steps(cpu, count: int) -> None:
    for _ in range(count):
        cpu.step()


def reg(cpu, number: int) -> int:
    return cpu.get_regs().r[number]


def to_process_stack() -> list[int]:
    """`MSR PSP` from r0 and `MSR CONTROL` from r1: two instructions, which
    leave Thread mode running on the process stack r0 names when r1 sets
    SPSEL."""
    return msr(PSP, 0) + msr(CONTROL, 1)


def snapshot(cpu) -> list[int]:
    return list(cpu.get_regs().as_list()) + [cpu.get_regs().apsr, cpu.itstate()]


# --- MSP, PSP and CONTROL.SPSEL ----------------------------------------------


def test_msr_and_mrs_reach_both_stack_pointers(m4):
    """In Thread mode on the main stack, `MSR MSP` is a write to SP and
    `MSR PSP` is a write to the stack that is not in use, which `MRS PSP`
    reads back and SP does not see."""
    start(m4, msr(PSP, 0) + mrs(1, PSP) + mrs(2, MSP) + msr(MSP, 3) + mrs(4, MSP),
          {0: PSP0, 3: MSP0 - 0x1000})
    steps(m4, 3)
    assert (reg(m4, 1), reg(m4, 2), reg(m4, 13)) == (PSP0, MSP0, MSP0)
    steps(m4, 2)
    assert reg(m4, 13) == MSP0 - 0x1000
    assert reg(m4, 4) == MSP0 - 0x1000


def test_control_spsel_moves_thread_mode_onto_the_process_stack(m4):
    """Setting SPSEL in Thread mode makes SP the process stack -- a `PUSH`
    lands there -- and keeps the main one, which `MSR MSP` still writes and
    clearing SPSEL brings back."""
    start(m4, to_process_stack() + mrs(2, CONTROL) + mrs(3, MSP) + mrs(4, PSP)
          + [0xB404]                                  # push {r2}
          + msr(MSP, 5) + mrs(6, MSP) + msr(CONTROL, 7),
          {0: PSP0, 1: SPSEL, 5: MSP0 - 0x800, 7: 0})
    steps(m4, 2)
    assert reg(m4, 13) == PSP0
    steps(m4, 3)
    assert (reg(m4, 2), reg(m4, 3), reg(m4, 4)) == (SPSEL, MSP0, PSP0)
    steps(m4, 1)
    assert reg(m4, 13) == PSP0 - 4
    assert m4.read_word(PSP0 - 4) == SPSEL, "the push did not land on PSP"
    steps(m4, 2)
    assert reg(m4, 13) == PSP0 - 4, "MSR MSP moved the stack in use"
    assert reg(m4, 6) == MSP0 - 0x800
    steps(m4, 1)
    assert reg(m4, 13) == MSP0 - 0x800, "clearing SPSEL did not bring MSP back"


def test_an_exception_from_the_process_stack_stacks_there_and_returns_to_it(m4):
    """B1.5.6: the frame goes on the stack in use, Handler mode runs on MSP
    with SPSEL clear, and LR is 0xFFFFFFFD. Its return unstacks from PSP,
    gives PSP back the four bytes alignment took, and sets SPSEL again, with
    MSP still the handler's. Both an aligned and a misaligned PSP, since only
    the second realigns."""
    for psp in (PSP0, PSP0 - 4):
        where = handlers(m4, {SYSTICK: [mov_from(4, 14)] + mrs(5, CONTROL)
                              + mrs(6, PSP) + [mov_from(7, 13), BX_LR]})
        start(m4, to_process_stack() + [NOP] + mrs(2, CONTROL) + mrs(3, MSP),
              {0: psp, 1: SPSEL, 3: 0x33333333, 12: 0xCCCCCCCC})
        steps(m4, 2)
        m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
        m4.step()
        frame = (psp - 0x20) & ~4
        assert reg(m4, 15) == where[SYSTICK], hex(psp)
        assert reg(m4, 13) == MSP0, f"{psp:#x}: the handler is not on MSP"
        assert m4.read_word(frame + 0x0C) == 0x33333333, f"{psp:#x}: r3 not stacked on PSP"
        assert m4.read_word(frame + 0x10) == 0xCCCCCCCC
        assert m4.read_word(frame + 0x18) == CODE + 8, "return address"
        steps(m4, 4)
        assert reg(m4, 4) == 0xFFFFFFFD, hex(psp)
        assert reg(m4, 5) == 0, "SPSEL is clear in Handler mode"
        assert (reg(m4, 6), reg(m4, 7)) == (frame, MSP0)
        steps(m4, 1)                                  # bx lr
        assert reg(m4, 15) == CODE + 8
        assert reg(m4, 13) == psp, f"{psp:#x}: PSP not restored"
        steps(m4, 2)
        assert reg(m4, 2) == SPSEL, "SPSEL not set back by the return"
        steps(m4, 1)
        assert reg(m4, 3) == MSP0, f"{psp:#x}: MSP is not the handler's"


def test_an_fp_context_on_the_process_stack_returns_through_0xffffffed(m4):
    """With FPCA set as well, the frame is the extended one, LR says so with
    bit 4 clear, and the return puts FPCA, SPSEL and PSP all back."""
    where = handlers(m4, {SYSTICK: [mov_from(4, 14), BX_LR]})
    start(m4, to_process_stack() + [NOP] + mrs(2, CONTROL), {0: PSP0, 1: SPSEL | FPCA})
    steps(m4, 2)
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    m4.step()
    assert reg(m4, 15) == where[SYSTICK]
    assert reg(m4, 13) == MSP0
    assert m4.read_word(PSP0 - 0x68 + 0x18) == CODE + 8, "not the extended frame on PSP"
    steps(m4, 2)
    assert reg(m4, 4) == 0xFFFFFFED
    assert (reg(m4, 15), reg(m4, 13)) == (CODE + 8, PSP0)
    steps(m4, 2)
    assert reg(m4, 2) == SPSEL | FPCA


def test_clear_registers_puts_thread_mode_back_on_the_main_stack(m4):
    """The tests share one core and `clear_registers` is all that runs
    between them. A process stack selected by one test and kept would stack
    every later test's exceptions on it, so the selection resets with the
    rest of the exception state, and the next exception is 0xFFFFFFF9."""
    start(m4, to_process_stack() + mrs(3, MSP), {0: PSP0, 1: SPSEL})
    steps(m4, 2)
    assert reg(m4, 13) == PSP0
    steps(m4, 1)
    msp_before = reg(m4, 3)
    m4.clear_registers()
    # R13 is MSP again, and still holds what MSP held: not the process stack's.
    assert reg(m4, 13) == msp_before
    where = handlers(m4, {SYSTICK: [mov_from(4, 14), B_SELF]})
    start(m4, [NOP])
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    m4.step()
    assert reg(m4, 15) == where[SYSTICK]
    m4.step()
    assert reg(m4, 4) == 0xFFFFFFF9


def test_msr_writes_a_stack_pointer_whole(m4):
    """B5.2.3 makes a stack pointer with its low bits set UNPREDICTABLE, not
    masked, and Unicorn 2.1.4 keeps the value whole; so does this core."""
    odd_psp, odd_msp = PSP0 - 0x100 + 3, MSP0 - 0x100 + 3
    start(m4, msr(PSP, 0) + mrs(2, PSP) + msr(MSP, 1) + mrs(3, MSP),
          {0: odd_psp, 1: odd_msp})
    steps(m4, 4)
    assert (reg(m4, 2), reg(m4, 3)) == (odd_psp, odd_msp)


def test_a_lazy_fp_frame_on_the_process_stack_is_filled_there(m4):
    """With lazy stacking the extended frame's FP half is reserved on PSP and
    FPCAR says where; the handler's first FP instruction fills it and clears
    LSPACT, and the return puts S0, FPCA, SPSEL and PSP back."""
    old, new = 0x3F800000, 0x40000000
    slot = PSP0 - 0x68 + 0x20
    where = handlers(m4, {SYSTICK: [mov_from(4, 14), 0xEE00, 0x2A10, BX_LR]})
    m4.write_word(CPACR, CP10_CP11_FULL)
    start(m4, to_process_stack() + [NOP] + mrs(2, CONTROL),
          {0: PSP0, 1: SPSEL | FPCA, 2: new})
    m4.set_fp([old] + [0] * 31, 0, 1)
    steps(m4, 2)
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    m4.step()
    assert reg(m4, 15) == where[SYSTICK]
    assert m4.read_word(FPCAR) == slot
    assert m4.read_word(FPCCR) & FPCCR_LSPACT
    m4.step()
    assert reg(m4, 4) == 0xFFFFFFED
    m4.step()  # VMOV S0, R2 is the first FP instruction: S0-S15 are filled now
    assert m4.read_word(FPCCR) & FPCCR_LSPACT == 0
    assert m4.read_word(slot) == old
    m4.step()
    assert reg(m4, 13) == PSP0
    assert m4.get_fp().s[0] == old
    steps(m4, 2)
    assert reg(m4, 2) == SPSEL | FPCA


def test_spsel_is_ignored_in_handler_mode(m4):
    """B5.2.3: `MSR CONTROL` writes SPSEL only in Thread mode, because
    Handler mode always runs on MSP."""
    where = handlers(m4, {SYSTICK: msr(CONTROL, 0) + mrs(1, CONTROL)
                          + [mov_from(2, 13), B_SELF]})
    start(m4, [NOP, NOP])
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    m4.step()
    assert reg(m4, 15) == where[SYSTICK]
    regs = m4.get_regs().as_list()
    regs[0] = SPSEL
    m4.set_regs(regs, 0)
    steps(m4, 3)
    assert reg(m4, 1) == 0
    assert reg(m4, 2) == reg(m4, 13) == MSP0 - 0x20


def test_msr_control_writes_fpca_and_refuses_npriv(m4, abi):
    """FPCA is CONTROL bit 2 and `MSR` writes it. nPRIV would make Thread
    mode unprivileged, and this core has no unprivileged model -- every
    access it makes is a privileged one -- so setting it is refused with
    nothing moved, rather than ignored and carried on as if it held."""
    start(m4, msr(CONTROL, 0) + mrs(1, CONTROL) + msr(CONTROL, 2) + mrs(3, CONTROL),
          {0: FPCA, 2: 0})
    steps(m4, 4)
    assert (reg(m4, 1), reg(m4, 3)) == (FPCA, 0)
    for value in (NPRIV, NPRIV | SPSEL):
        start(m4, msr(CONTROL, 0), {0: value})
        before = snapshot(m4)
        with pytest.raises(abi.Unimplemented):
            m4.step()
        assert snapshot(m4) == before, f"CONTROL={value}: refused, but moved"


def test_unallocated_sysm_values_stay_refused(m4, abi):
    """B5.1.1 allocates 0-3, 5-9 and 16-20. Anything else is UNPREDICTABLE
    on either side, and refused untouched."""
    for sysm in (4, 10, 15, 21, 0x7F):
        for halfwords in (mrs(1, sysm), msr(sysm, 0)):
            start(m4, halfwords, {0: 0xFFFFFFFF})
            before = snapshot(m4)
            with pytest.raises(abi.Unimplemented):
                m4.step()
            assert snapshot(m4) == before, f"SYSm {sysm}: refused, but moved"


# --- BASEPRI and FAULTMASK ---------------------------------------------------


def pend_systick_at(cpu, priority: int) -> int:
    """SysTick at `priority`, pended, with a `b .` handler; where that is."""
    where = handlers(cpu, {SYSTICK: [B_SELF]})
    cpu.write_word(SCB_SHPR3, priority << 24)
    cpu.write_word(SCB_ICSR, ICSR_PENDSTSET)
    return where[SYSTICK]


def test_basepri_holds_off_what_it_does_not_outrank(m4):
    """BASEPRI raises the execution priority to its own value, so SysTick
    waits under a BASEPRI equal to its priority -- equal is not higher -- and
    is taken as soon as BASEPRI drops below it. BASEPRI 0 masks nothing."""
    for priority, lower in ((0x80, 0xA0), (0x40, 0x80)):
        start(m4, msr(BASEPRI, 0) + [NOP, NOP] + msr(BASEPRI, 1) + [NOP],
              {0: priority, 1: lower})
        m4.step()
        handler = pend_systick_at(m4, priority)
        steps(m4, 2)
        assert reg(m4, 15) == CODE + 8, f"{priority:#x}: taken under BASEPRI"
        steps(m4, 2)
        assert reg(m4, 15) == handler, f"{priority:#x}: not taken once BASEPRI fell"
        m4.clear_registers()                          # out of the handler

    start(m4, msr(BASEPRI, 0) + [NOP], {0: 0})
    m4.step()
    handler = pend_systick_at(m4, 0xE0)
    m4.step()
    assert reg(m4, 15) == handler, "BASEPRI 0 masked something"


def test_basepri_counts_only_its_group(m4):
    """B1.5.4: BASEPRI raises the priority to its group, as an active
    exception's priority does. With PRIGROUP 5 the group is bits 7:6, so
    BASEPRI 0xA0 masks at 0x80 and holds off SysTick at 0x80 -- which the
    test above shows it takes when PRIGROUP is 0."""
    m4.write_word(SCB_AIRCR, 0x05FA0000 | 5 << 8)
    start(m4, msr(BASEPRI, 0) + [NOP, NOP], {0: 0xA0})
    m4.step()
    pend_systick_at(m4, 0x80)
    steps(m4, 2)
    assert reg(m4, 15) == CODE + 8, "BASEPRI was not grouped"


def test_basepri_keeps_the_bits_the_priority_fields_keep(m4):
    """BASEPRI has the bits a priority field implements and no others --
    three under Armv7E-M here -- and reads zero in the rest."""
    start(m4, msr(BASEPRI, 0) + mrs(1, BASEPRI), {0: 0x1FF})
    steps(m4, 2)
    assert reg(m4, 1) == 0xE0


def test_basepri_max_only_ever_raises_the_priority(m4):
    """B5.2.3: `MSR BASEPRI_MAX` writes only a nonzero value that is higher
    priority -- lower -- than BASEPRI, or any nonzero one while BASEPRI is 0.
    `MRS BASEPRI_MAX` reads BASEPRI."""
    rows = (                       # BASEPRI, BASEPRI_MAX write, BASEPRI after
        (0x00, 0x80, 0x80),
        (0x80, 0x40, 0x40),
        (0x80, 0xC0, 0x80),
        (0x80, 0x00, 0x80),
        (0x80, 0x80, 0x80),
        # Compared on the implemented bits: 0x1F has none, so it is a write
        # of zero and is ignored, rather than a lower value that clears.
        (0x20, 0x1F, 0x20),
    )
    for basepri, write, want in rows:
        start(m4, msr(BASEPRI, 0) + msr(BASEPRI_MAX, 1) + mrs(2, BASEPRI)
              + mrs(3, BASEPRI_MAX), {0: basepri, 1: write})
        steps(m4, 4)
        assert (reg(m4, 2), reg(m4, 3)) == (want, want), (basepri, write)


def test_faultmask_holds_off_everything_and_cps_f_sets_and_clears_it(m4):
    """FAULTMASK raises the execution priority to -1, above every
    configurable priority including 0. `MSR FAULTMASK` writes bit 0, and
    `CPSID f` and `CPSIE f` set and clear it, alone or with `i`."""
    start(m4, msr(FAULTMASK, 0) + mrs(1, FAULTMASK) + [NOP, NOP, CPSIE_F, NOP], {0: 3})
    steps(m4, 2)
    assert reg(m4, 1) == 1
    handler = pend_systick_at(m4, 0x00)
    steps(m4, 2)
    assert reg(m4, 15) == CODE + 12, "taken under FAULTMASK"
    steps(m4, 2)
    assert reg(m4, 15) == handler, "CPSIE f did not clear FAULTMASK"

    m4.clear_registers()                              # out of the handler
    start(m4, [CPSID_F] + mrs(1, FAULTMASK) + [CPSIE_F] + mrs(2, FAULTMASK)
          + [CPSID_IF] + mrs(3, FAULTMASK) + mrs(4, PRIMASK))
    steps(m4, 7)
    assert [reg(m4, n) for n in (1, 2, 3, 4)] == [1, 0, 1, 1]


def test_msr_faultmask_clears_it_while_it_is_set(m4):
    """`__set_FAULTMASK(0)`: a write of zero clears it from priority -1, so a
    critical section opened with `CPSID f` can be closed with `MSR`."""
    start(m4, [CPSID_F] + msr(FAULTMASK, 0) + mrs(1, FAULTMASK) + [NOP], {0: 0, 1: 7})
    steps(m4, 3)
    assert reg(m4, 1) == 0
    handler = pend_systick_at(m4, 0xE0)
    m4.step()
    assert reg(m4, 15) == handler


def test_cps_forms_armv7m_does_not_have_stay_refused(m4, abi):
    """`a` is not an Armv7-M mask, and a CPS naming neither `i` nor `f` is
    UNPREDICTABLE; under Armv6-M `f` is not a mask either."""
    for encoding in (0xB660, 0xB670, 0xB664, 0xB674, 0xB666, 0xB677):
        start(m4, [encoding])
        before = snapshot(m4)
        with pytest.raises(abi.Unimplemented):
            m4.step()
        assert snapshot(m4) == before, hex(encoding)
    m4.set_profile(abi.PROFILE_V6M)
    for encoding in (CPSID_F, CPSIE_F, CPSID_IF):
        start(m4, [encoding])
        with pytest.raises(abi.Unimplemented):
            m4.step()


def test_leaving_armv7m_drops_basepri_faultmask_and_the_process_stack(m4, abi):
    """Armv6-M here can write none of them, so one carried across a profile
    switch would mask, or select a stack, for good."""
    start(m4, msr(BASEPRI, 0) + [CPSID_F] + to_process_stack(), {0: 0x40})
    regs = m4.get_regs().as_list()
    regs[1] = SPSEL
    m4.set_regs(regs, 0)
    steps(m4, 2)
    regs = m4.get_regs().as_list()
    regs[0], regs[1] = PSP0, SPSEL
    m4.set_regs(regs, 0)
    steps(m4, 2)
    assert reg(m4, 13) == PSP0
    m4.set_profile(abi.PROFILE_V6M)
    assert reg(m4, 13) == MSP0, "still on the process stack"
    m4.set_profile(abi.PROFILE_V7EM)
    start(m4, mrs(1, BASEPRI) + mrs(2, FAULTMASK) + mrs(3, CONTROL))
    steps(m4, 3)
    assert [reg(m4, n) for n in (1, 2, 3)] == [0, 0, 0]


def test_an_exception_return_clears_faultmask(m4):
    """B1.5.8 DeActivate: returning from any exception but NMI clears
    FAULTMASK, which is how a fault handler that set it gives it up."""
    where = handlers(m4, {SYSTICK: [CPSID_F] + mrs(4, FAULTMASK) + [BX_LR]})
    start(m4, [NOP] + mrs(2, FAULTMASK))
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    m4.step()
    assert reg(m4, 15) == where[SYSTICK]
    steps(m4, 3)
    assert reg(m4, 4) == 1, "r4, which the frame does not restore"
    assert reg(m4, 15) == CODE
    steps(m4, 2)
    assert reg(m4, 2) == 0


def test_an_svc_that_basepri_or_faultmask_masks_is_refused(m4, abi):
    """An SVC that cannot pre-empt escalates to HardFault, which this core
    does not take; it stops untouched, as it already does under PRIMASK."""
    handlers(m4, {SVCALL: [BX_LR]})
    m4.write_word(SCB_SHPR2, 0x80 << 24)
    for sysm, value in ((BASEPRI, 0x80), (FAULTMASK, 1)):
        start(m4, msr(sysm, 0) + [0xDF00], {0: value})    # svc #0
        m4.step()
        before = snapshot(m4)
        with pytest.raises(abi.Unimplemented):
            m4.step()
        assert snapshot(m4) == before, sysm


# --- the scheduler -------------------------------------------------------------

#: Two task control blocks, each one word holding its task's saved SP, and
#: pxCurrentTCB pointing at one of them. TCB_A has bit 2 clear, so `EOR #4`
#: is the whole of vTaskSwitchContext.
TCB_A = SANDBOX + 0x800
TCB_B = TCB_A + 4
CURRENT = TCB_A + 8
TASK_A, TASK_B = CODE + 0x100, CODE + 0x200
STACK_A, STACK_B = SANDBOX + 0x3000, SANDBOX + 0x5000


def initial_stack(cpu, top: int, entry: int, r4: int) -> int:
    """pxPortInitialiseStack: a frame that returns to `entry` in Thread mode
    on PSP, under the r4-r11 and EXC_RETURN the switch restores first."""
    words = ([r4] + [0] * 7 + [0xFFFFFFFD]              # r4-r11, EXC_RETURN
             + [0, 0, 0, 0, 0, 0, entry, 0x01000000])    # r0-r3, r12, lr, pc, xPSR
    sp = top - 4 * len(words)
    for i, word in enumerate(words):
        cpu.write_word(sp + 4 * i, word)
    return sp


def run_until(cpu, pc: int, limit: int = 64) -> None:
    for _ in range(limit):
        if reg(cpu, 15) == pc:
            return
        cpu.step()
    raise AssertionError(f"never reached {pc:#x}; at {reg(cpu, 15):#x}")


def test_two_tasks_switch_through_pendsv_the_way_freertos_does(m4):
    """vPortStartFirstTask, vPortSVCHandler and xPortPendSVHandler from
    FreeRTOS's ARM_CM4F port, with the calls inlined. Each task counts in
    r4, one up and one down; if the switch kept one stack, or one r4, the
    counts would interleave."""
    svc = (mov32(3, CURRENT) + [0x6819, 0x6808]         # ldr r1,[r3]; ldr r0,[r1]
           + [0xE8B0, 0x4FF0]                           # ldmia r0!, {r4-r11, lr}
           + msr(PSP, 0) + ISB + [movs(0, 0)] + msr(BASEPRI, 0) + [BX_LR])
    pendsv = (mrs(0, PSP) + ISB + mov32(3, CURRENT)
              + [0x681A, 0xE920, 0x4FF0, 0x6010]        # ldr r2,[r3]; stmdb r0!,{r4-r11,lr}; str r0,[r2]
              + [movs(0, 0xA0)] + msr(BASEPRI, 0)       # portRAISE_PRIORITY
              + [0xF082, 0x0204, 0x601A]                # eor r2, #4; str r2, [r3]
              + [movs(0, 0)] + msr(BASEPRI, 0)
              + [0x6819, 0x6808, 0xE8B0, 0x4FF0]        # ldr r1; ldr r0; ldmia r0!
              + msr(PSP, 0) + ISB + [BX_LR])
    where = handlers(m4, {SVCALL: svc, PENDSV: pendsv})
    m4.write_word(SCB_SHPR3, 0xE0E00000)                # PendSV and SysTick lowest
    place(m4, TASK_A, [0x1C64, 0xE7FD])                 # adds r4, #1; b
    place(m4, TASK_B, [0x1E64, 0xE7FD])                 # subs r4, #1; b
    m4.write_word(TCB_A, initial_stack(m4, STACK_A, TASK_A, 0))
    m4.write_word(TCB_B, initial_stack(m4, STACK_B, TASK_B, 1000))
    m4.write_word(CURRENT, TCB_A)

    start(m4, msr(MSP, 0) + [CPSIE_I, CPSIE_F, 0xDF00], {0: MSP0})
    run_until(m4, TASK_A)
    assert reg(m4, 13) == STACK_A, "the first task is not on its own stack"

    counts = {TASK_A: 0, TASK_B: 1000}
    for task, other, rounds, step in ((TASK_A, TASK_B, 5, 1), (TASK_B, TASK_A, 3, -1),
                                      (TASK_A, TASK_B, 4, 1), (TASK_B, TASK_A, 2, -1)):
        for _ in range(rounds):
            m4.step()
            m4.step()
            counts[task] += step
        assert reg(m4, 4) == counts[task]
        m4.write_word(SCB_ICSR, ICSR_PENDSVSET)
        m4.step()
        assert reg(m4, 15) == where[PENDSV]
        # The SVC's frame stays on MSP, abandoned, as on the part.
        assert reg(m4, 13) == MSP0 - 0x20, "PendSV is not running on MSP"
        run_until(m4, other)
        assert reg(m4, 4) == counts[other], "a task resumed with the other's r4"
    assert m4.read_word(CURRENT) == TCB_A
