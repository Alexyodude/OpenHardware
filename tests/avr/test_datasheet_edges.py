# OpenHardware — the flag rules the oracle cannot be asked about.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## Why these are not in the corpus
#
# `tests/avr/test_conformance.py` checks every case in the corpus against
# avr8js, and that is the right shape for almost everything. It cannot be the
# shape for a rule the oracle gets **wrong**, because there the corpus would
# pin the bug.
#
# Three such rules were measured, all in avr8js 0.21.0. The first two on
# 2026-08-26 and the third on 2026-12-24:
#
#   * **The half-carry**, in all eleven of its H expressions. It masks its
#     boolean with `1` where the datasheet's `Rd3.Rr3 + Rr3./R3 + /R3.Rd3`
#     reads bit **3**. `tools/gen_avr_corpus.mjs` works around this by
#     carrying the manual's answer beside the oracle's, so the corpus does
#     cover H — but only for operand draws the LCG happens to produce.
#
#   * **`neg` of 0x80**, at `dist/cjs/cpu/instruction.js:523`, which tests
#     `128 === R` where `R` is `0 - value` — a negative JavaScript number that
#     is never 128. So avr8js never sets V for `neg`, and the corpus cannot
#     say so because no seed draws 0x80 into a `neg` operand.
#
#   * **Z after `fmulsu`**, at `instruction.js:304`, whose `? 2 : 0` is the
#     wrong way round: it sets Z for every product except zero. `fmul` and
#     `fmuls`, a few lines above it, have it right.
#
# So these are asserted against the AVR Instruction Set Manual directly, on
# operands chosen because they are the ones where the two sources part company.
# **Every value below is one where a bit-0 reading and a bit-3 reading give
# different answers**, which is the whole reason each case is here.
#
# ## And one that needs no formula at all
#
# `0x08 + 0x08 = 0x10`. That carries out of the low nibble whatever any
# simulator says, and it is the case worth reaching for first when this file
# and a datasheet appear to disagree.
#
# ## And the instructions the oracle does not implement
#
# avr8js runs `break` as an unknown word and has `sleep` as an unimplemented
# branch, and both only move the PC, so
# its agreement would mean nothing. Those are held to the documents: the AVR
# Instruction Set Manual (DS40002198B) and the ATmega328P datasheet (7810D),
# section 9, for what `sleep` does.

import pytest

from core.avr import abi
from webui.boards import atmega328p as board

H = "H"
V = "V"
C = "C"

#: `1001 010d dddd 0001`, with d = 16.
NEG_R16 = 0x9401 | (16 << 4)

#: `0000 11rd dddd rrrr` — add r0, r1.
ADD_R0_R1 = 0x0C01

#: `0001 10rd dddd rrrr` — sub r0, r1.
SUB_R0_R1 = 0x1801


def step_once(cpu, encoding: int) -> None:
    """Load one instruction at word 0 and execute it."""
    cpu.write_program(0, encoding)
    cpu.pc = 0
    cpu.step()


def test_negating_the_one_value_that_cannot_be_negated_sets_overflow(cpu):
    """`neg 0x80` is 0x80, and the datasheet sets V for exactly that input.

    Eight bits hold -128 but not +128, so the negation of 0x80 is the only one
    that cannot be represented — which is what signed overflow means. avr8js
    never sets this flag for `neg`; see the header.
    """
    cpu.set_reg(16, 0x80)
    step_once(cpu, NEG_R16)

    assert cpu.reg(16) == 0x80, "negating 0x80 gives 0x80 back"
    assert cpu.flag(V), "the one input whose negation does not fit"


def test_negating_anything_else_clears_overflow(cpu):
    """The other direction, so the test above cannot pass on a core that sets
    V unconditionally."""
    cpu.set_reg(16, 0x7F)
    step_once(cpu, NEG_R16)

    assert cpu.reg(16) == 0x81
    assert not cpu.flag(V)


def test_negating_zero_clears_carry(cpu):
    """`neg` sets C for every input except zero — it is `R != 0`, not a borrow
    computed from the operands."""
    cpu.set_reg(16, 0x00)
    step_once(cpu, NEG_R16)

    assert cpu.reg(16) == 0x00
    assert not cpu.flag(C)
    assert not cpu.flag(H), "H is R3 | Rd3, and both are clear here"


def test_the_add_half_carry_is_a_carry_out_of_bit_three(cpu):
    """`0x08 + 0x08 = 0x10`. The case that needs no formula."""
    cpu.set_reg(0, 0x08)
    cpu.set_reg(1, 0x08)
    step_once(cpu, ADD_R0_R1)

    assert cpu.reg(0) == 0x10
    assert cpu.flag(H)


def test_the_add_half_carry_ignores_bit_zero(cpu):
    """`0x01 + 0x01 = 0x02`, which carries out of bit 0 and out of nothing
    else.

    This is the case that separates the two readings in the other direction: a
    core computing H from bit 0 would set it here, and the datasheet's rule
    over bit 3 clears it. Without this, a core that always set H would pass the
    test above.
    """
    cpu.set_reg(0, 0x01)
    cpu.set_reg(1, 0x01)
    step_once(cpu, ADD_R0_R1)

    assert cpu.reg(0) == 0x02
    assert not cpu.flag(H)


def test_the_subtract_half_carry_is_a_borrow_out_of_bit_three(cpu):
    """`0x10 - 0x01 = 0x0F`, which borrows into the high nibble."""
    cpu.set_reg(0, 0x10)
    cpu.set_reg(1, 0x01)
    step_once(cpu, SUB_R0_R1)

    assert cpu.reg(0) == 0x0F
    assert cpu.flag(H)


def test_the_subtract_half_carry_ignores_bit_zero(cpu):
    """`0x0F - 0x01 = 0x0E`: bit 0 borrows in a bit-0 reading, and the low
    nibble does not borrow at all."""
    cpu.set_reg(0, 0x0F)
    cpu.set_reg(1, 0x01)
    step_once(cpu, SUB_R0_R1)

    assert cpu.reg(0) == 0x0E
    assert not cpu.flag(H)


def test_subtracting_a_value_from_itself_does_not_borrow(cpu):
    """`sub` does not read the carry, and this is where forgetting that shows.

    `tools/gen_avr_corpus.mjs` fed the seeded carry to every arithmetic
    mnemonic, so the manual's H expectation for `sub r5, r5` was computed for
    `x - x - 1` — bit 3 set — while the machine computes `x - x` and clears it.
    The oracle agreed with the core and only the second source was wrong.
    """
    cpu.write_data(0x5F, 0x01)      # SREG with C set
    cpu.set_reg(0, 0x18)
    cpu.set_reg(1, 0x18)
    step_once(cpu, SUB_R0_R1)

    assert cpu.reg(0) == 0x00, "sub ignores the carry; sbc would give 0xFF"
    assert not cpu.flag(H)
    assert not cpu.flag(C)


# --- the T bit: bst and bld -------------------------------------------------

SREG = 0x5F
T = "T"

#: `1111 101d dddd 0bbb` and `1111 100d dddd 0bbb`.
BST = 0xFA00
BLD = 0xF800


def test_bst_copies_each_bit_into_t_and_moves_no_other_flag(cpu):
    """`T <- Rd(b)`. Every other flag is seeded both ways, so one that moved
    would be seen whichever way it went."""
    for value in (0xA5, 0x5A):
        for bit in range(8):
            for before in (0x00, 0xFF):
                cpu.set_reg(24, value)
                cpu.write_data(SREG, before)
                step_once(cpu, BST | 24 << 4 | bit)
                assert cpu.flag(T) == bool(value >> bit & 1), (value, bit)
                assert cpu.sreg & 0xBF == before & 0xBF, "only T may move"
                assert cpu.reg(24) == value, "bst reads the register"


def test_bld_writes_t_into_one_bit_and_touches_no_flag(cpu):
    """`Rd(b) <- T`, and the other seven bits of Rd stay as they were."""
    for value in (0x00, 0xFF, 0xA5):
        for bit in range(8):
            for before in (0x00, 0x40, 0xBF, 0xFF):
                cpu.set_reg(31, value)
                cpu.write_data(SREG, before)
                step_once(cpu, BLD | 31 << 4 | bit)
                t = before >> 6 & 1
                assert cpu.reg(31) == value & ~(1 << bit) | t << bit
                assert cpu.sreg == before, "bld changes no flag"


def test_the_undefined_neighbours_of_bst_and_bld_refuse(cpu):
    """Bit 3 set is no instruction, in all three encodings that need it clear."""
    for encoding in (BST | 8, BLD | 8, 0xFC08):
        with pytest.raises(abi.Unimplemented):
            step_once(cpu, encoding)
        assert cpu.pc == 0


# --- the fractional multiplies ----------------------------------------------

#: `0000 0011 0ddd 1rrr`, `0000 0011 1ddd 0rrr`, `0000 0011 1ddd 1rrr`.
FMUL = 0x0308
FMULS = 0x0380
FMULSU = 0x0388


def test_the_fractional_multiplies_follow_the_manual(cpu):
    """R1:R0 is the product shifted left once, C is bit 15 of the product
    BEFORE the shift, and Z is taken from the sixteen bits after it.

    The rows are where the three instructions and the two flags part company:
    the same operand bytes signed, mixed and unsigned; a carry shifted out; and
    zero, which is the row avr8js answers wrongly for `fmulsu`. 0x80 by 0x80
    signed is the manual's own note: 0x8000, with no carry to say so.
    """
    for encoding, left, right, result, carry, zero in (
        (FMUL, 0x80, 0x80, 0x8000, 0, 0),
        (FMUL, 0xFF, 0xFF, 0xFC02, 1, 0),
        (FMUL, 0x00, 0xFF, 0x0000, 0, 1),
        (FMULS, 0x80, 0x80, 0x8000, 0, 0),
        (FMULS, 0xFF, 0xFF, 0x0002, 0, 0),
        (FMULS, 0xFF, 0x01, 0xFFFE, 1, 0),
        (FMULS, 0xFF, 0x00, 0x0000, 0, 1),
        (FMULSU, 0x80, 0xFF, 0x0100, 1, 0),
        (FMULSU, 0xFF, 0x02, 0xFFFC, 1, 0),
        (FMULSU, 0x02, 0xFF, 0x03FC, 0, 0),
        (FMULSU, 0xFF, 0x00, 0x0000, 0, 1),
    ):
        for before in (0x00, 0xFF):
            cpu.set_reg(23, left)
            cpu.set_reg(16, right)
            cpu.write_data(SREG, before)
            step_once(cpu, encoding | (23 - 16) << 4)
            case = f"{encoding:#06x} {left:#04x} * {right:#04x}"
            assert cpu.reg(1) << 8 | cpu.reg(0) == result, case
            assert cpu.flag(C) == bool(carry), case
            assert cpu.flag("Z") == bool(zero), case
            assert cpu.sreg & 0xFC == before & 0xFC, "only C and Z may move"


# --- the MCU control instructions -------------------------------------------

SLEEP = 0x9588
BREAK = 0x9598
WDR = 0x95A8
SEI = 0x9478
RETI = 0x9518
RJMP_SELF = 0xCFFF
INC_R16 = 0x9503

SMCR = 0x53
SE = 1 << 0

#: Instructions from reset to timer 0's first overflow, on this board.
OVERFLOW = 256 * board.INSTRUCTIONS_PER_TICK


def data_space(cpu) -> list[int]:
    return [cpu.read_data(address) for address in range(cpu.data_bytes)]


def test_wdr_break_and_a_disabled_sleep_only_move_the_pc(cpu):
    """`wdr` restarts the watchdog, and this `cpu` has none. `break` is a NOP
    where on-chip debug is not enabled, in the manual's words. `sleep` sleeps
    only if SMCR.SE is set, and it is clear out of reset."""
    for encoding in (WDR, BREAK, SLEEP):
        cpu.write_data(SREG, 0xFF)
        before = data_space(cpu)
        step_once(cpu, encoding)
        assert cpu.pc == 1
        assert data_space(cpu) == before, f"{encoding:#06x} changed data"


def asleep_soon(cpu, smcr: int = SE, timsk: int = 1 << board.TOV0,
                sreg: int = 0x80) -> None:
    """A board whose word 0 is `sleep`, word 1 `inc r16`, and whose timer 0
    counts at clock / 64 and has a bare `reti` for a handler."""
    board.install(cpu)
    cpu.write_data(board.TCCR0B, 0b011)
    cpu.write_program(0, SLEEP)
    cpu.write_program(1, INC_R16)
    cpu.write_program(board.TIMER0_OVF_VECTOR, RETI)
    cpu.write_data(SMCR, smcr)
    cpu.write_data(board.TIMSK0, timsk)
    cpu.write_data(SREG, sreg)


def test_an_idle_sleep_halts_until_the_timer_and_resumes_after_it(cpu):
    """Datasheet section 9: the MCU "executes the interrupt routine, and
    resumes execution from the instruction following SLEEP".

    The clock runs on while the CPU does not, which is what idle mode means and
    is why the wake lands on an exact step.
    """
    asleep_soon(cpu)
    for _ in range(OVERFLOW):
        cpu.step()
        assert cpu.pc == 1
    assert cpu.reg(16) == 0, "nothing after the sleep ran while asleep"

    cpu.step()
    assert cpu.pc == board.TIMER0_OVF_VECTOR
    cpu.step()
    assert cpu.pc == 1, "the handler returns past the sleep, not onto it"
    cpu.step()
    assert cpu.reg(16) == 1, "and the program carries on"


def test_an_interrupt_already_due_still_ends_the_sleep_after_sei(cpu):
    """`sei` then `sleep` is the datasheet's race-free pair: the instruction
    after `sei` runs first, so the interrupt wakes the sleep and is not taken
    before it."""
    asleep_soon(cpu, sreg=0x00)
    cpu.write_program(0x100, RJMP_SELF)
    cpu.pc = 0x100
    for _ in range(OVERFLOW):
        cpu.step()
    cpu.write_program(0x100, SEI)
    cpu.write_program(0x101, SLEEP)
    cpu.write_program(0x102, INC_R16)

    visited = []
    for _ in range(5):
        cpu.step()
        visited.append(cpu.pc)
    assert visited == [0x101, 0x102, board.TIMER0_OVF_VECTOR, 0x102, 0x103]
    assert cpu.reg(16) == 1


def test_a_sleep_nothing_modelled_can_end_refuses(cpu):
    """**The run loop that would spin forever, stopped at the word that did
    it.** Timer 2 is stopped, so timer 0's overflow is the only interrupt that can
    come. A sleep with it masked, or in one of the five other modes or the two
    reserved encodings, cannot end.
    """
    unwakeable = [dict(sreg=0x00), dict(timsk=0x00)]
    unwakeable += [dict(smcr=mode << 1 | SE) for mode in range(1, 8)]
    for setup in unwakeable:
        asleep_soon(cpu, **setup)
        before = data_space(cpu)
        with pytest.raises(abi.Unimplemented, match="0x9588"):
            cpu.step()
        assert cpu.pc == 0, setup
        assert data_space(cpu) == before, setup


def test_a_sleep_on_a_machine_with_no_timer_refuses(cpu):
    cpu.write_data(SMCR, SE)
    cpu.write_data(SREG, 0x80)
    with pytest.raises(abi.Unimplemented):
        step_once(cpu, SLEEP)


def test_a_reset_wakes_the_machine(cpu):
    """Section 9: after a reset it "wakes up and executes from the reset
    vector"."""
    asleep_soon(cpu)
    cpu.step()
    cpu.step()
    assert cpu.pc == 1, "asleep"

    cpu.reset()
    step_once(cpu, INC_R16)
    assert cpu.reg(16) == 1


# --- what the ATmega328P does not have --------------------------------------


def test_the_instructions_this_part_lacks_still_refuse(cpu):
    """No EIND, no RAMPZ, no DES engine and no read-modify-write group on an
    ATmega328P. `spm` it does have, and nothing here models self-programming.
    """
    for name, encoding in (
        ("eijmp", 0x9419), ("eicall", 0x9519), ("elpm", 0x95D8),
        ("elpm r16, Z", 0x9106), ("elpm r16, Z+", 0x9107), ("des 0", 0x940B),
        ("xch Z, r16", 0x9304), ("las Z, r16", 0x9305),
        ("lac Z, r16", 0x9306), ("lat Z, r16", 0x9307), ("spm", 0x95E8),
    ):
        cpu.write_program(0, encoding)
        cpu.pc = 0
        with pytest.raises(abi.Unimplemented):
            cpu.step()
        assert cpu.pc == 0, name
