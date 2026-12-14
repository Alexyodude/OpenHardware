# OpenHardware — a mapped counter whose compare match pends an interrupt.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this is for (OH-311)
#
# FreeRTOS on Seeed's nRF52 core takes its tick from RTC1. It writes CC[0]
# and INTENSET, then expects COUNTER to advance and EVENTS_COMPARE[0] to
# raise IRQ 17. `map_counter` already advances; `map_compare` is the half
# that makes the match do something.
#
# ## Where the expectations come from
#
# The nRF52840 Product Specification v1.7, §6.22 (RTC): a COMPARE event is
# generated when COUNTER *becomes* equal to CC[n], so writing a CC equal to
# the current COUNTER does not fire it (§6.22.7); the interrupt is
# EVENTS_COMPARE[n] gated by INTEN's COMPARE[n] bit (§6.22.9); and the
# register offsets below are §6.22.10's. Which line a peripheral raises is
# the board's fact, so these tests name the line and never derive it.
#
# The rate, `instructions_per_tick`, is the core's stated approximation and
# not a measurement -- see `map_counter` -- so expected step counts follow
# from it and the counter's start at the map call, never from a clock.
#
# No `@pytest.mark.parametrize`: `tools/inventory.py` counts tests with `ast`.

import pytest

from core.cortexm0.abi import PROFILE_V6M, PROFILE_V7EM, AbiError

#: RTC1 on the nRF52840 (PS v1.7, §4.2.4 and §6.22.10).
RTC1 = 0x40011000
EVENTS_COMPARE0 = RTC1 + 0x140
INTEN = RTC1 + 0x300
INTENSET = RTC1 + 0x304
INTENCLR = RTC1 + 0x308
COUNTER = RTC1 + 0x504
CC0 = RTC1 + 0x540
#: INTEN.COMPARE0.
INTEN_COMPARE0 = 1 << 16
EVENTS_OVRFLW = RTC1 + 0x104
#: INTEN.OVRFLW.
INTEN_OVRFLW = 1 << 1
#: RTC1's line on the nRF52840 (PS v1.7, §4.2.4: ID 17).
RTC1_IRQ = 17

NVIC_ISER = 0xE000E100
NVIC_ISPR = 0xE000E200
SCB_ICSR = 0xE000ED04
SCB_VTOR = 0xE000ED08

EXC_IRQ0 = 16

VECTORS = 0x20000000
PROGRAM = 0x20001000
HANDLER = 0x20004000
STACK_TOP = 0x2000C000
LOG = 0x2000D000

B_SELF = 0xE7FE
BX_LR = 0x4770


def movs(rd: int, imm: int) -> int:
    return 0x2000 | (rd << 8) | imm


def adds(rd: int, imm: int) -> int:
    return 0x3000 | (rd << 8) | imm


def str_(rt: int, rn: int) -> int:
    return 0x6000 | (rn << 3) | rt


def strb(rt: int, rn: int) -> int:
    return 0x7000 | (rn << 3) | rt


@pytest.fixture(autouse=True)
def _back_to_armv6m(cpu):
    yield
    cpu.set_profile(PROFILE_V6M)


def install_rtc(cpu, instructions_per_tick: int, width: int = 32) -> None:
    """RTC1 as a board would map it: COUNTER counts, CC0 and EVENTS_COMPARE0
    are plain words firmware writes, and INTENSET/INTENCLR set and clear the
    bits of INTEN, which the compare reads as its gate."""
    cpu.map_register(EVENTS_COMPARE0)
    cpu.map_register(INTEN)
    cpu.map_alias(INTENSET, INTEN, "set")
    cpu.map_alias(INTENCLR, INTEN, "clear")
    cpu.map_register(CC0)
    cpu.map_counter(COUNTER, instructions_per_tick, width=width)
    cpu.map_compare(COUNTER, compare=CC0, event=EVENTS_COMPARE0, irq=RTC1_IRQ,
                    enable=INTEN, enable_mask=INTEN_COMPARE0)


def spin(cpu) -> None:
    """A `b .` at PROGRAM: every step retires one instruction and moves
    nothing else, so the counter is the only thing that changes."""
    cpu.write_halfword(PROGRAM, B_SELF)
    regs = [0] * 16
    regs[13] = STACK_TOP
    regs[15] = PROGRAM
    cpu.set_regs(regs, apsr=0)


def pending(cpu) -> bool:
    return bool(cpu.read_word(NVIC_ISPR) & (1 << RTC1_IRQ))


def test_the_match_sets_the_event_and_pends_the_named_line(cpu):
    """At four instructions a tick, COUNTER reaches CC0 = 3 on the twelfth
    instruction retired after the map, and not one before."""
    install_rtc(cpu, 4)
    spin(cpu)
    cpu.write_word(CC0, 3)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    for _ in range(11):
        cpu.step()
    assert cpu.read_word(COUNTER) == 2
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    assert not pending(cpu)

    cpu.step()
    assert cpu.read_word(COUNTER) == 3
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    assert pending(cpu)
    # Pending and not enabled at the NVIC, so not taken: still spinning.
    assert cpu.get_regs().r[15] == PROGRAM


def test_the_event_is_set_with_the_interrupt_disabled_and_nothing_pends(cpu):
    """§6.22.9: INTEN gates the interrupt, not the event."""
    install_rtc(cpu, 1)
    spin(cpu)
    cpu.write_word(CC0, 5)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    cpu.write_word(INTENCLR, INTEN_COMPARE0)
    for _ in range(5):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    assert not pending(cpu)


def test_enabling_the_interrupt_after_the_event_pends_the_line_at_once(cpu):
    """OH-325. The RTC's interrupt is a level, EVENTS_COMPARE[n] AND
    INTEN.COMPARE[n] (§6.22.9), so firmware that sees the event first and
    sets INTENSET after pends the line on that write -- not on a match the
    count has already made and will not make again for a whole period."""
    install_rtc(cpu, 1)
    spin(cpu)
    cpu.write_word(CC0, 3)
    for _ in range(3):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    assert not pending(cpu)

    cpu.write_word(INTENSET, INTEN_COMPARE0)
    assert pending(cpu)


def test_a_gate_write_pends_only_while_the_event_and_its_own_bit_are_set(cpu):
    """OH-325's other half: a write to INTEN pends nothing while the event
    reads 0, nor while it reads 1 and the write leaves the compare's own bit
    clear -- another channel's bit is not this one's gate."""
    install_rtc(cpu, 1)
    spin(cpu)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    cpu.write_word(INTENCLR, INTEN_COMPARE0)
    assert not pending(cpu)

    cpu.write_word(CC0, 2)
    for _ in range(2):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    cpu.write_word(INTENSET, INTEN_COMPARE0 << 1)
    cpu.write_word(INTEN, INTEN_COMPARE0 << 1)
    assert not pending(cpu)

    cpu.write_word(EVENTS_COMPARE0, 0)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    assert not pending(cpu)


def test_a_compare_already_reached_waits_for_the_count_to_arrive_at_it(cpu):
    """§6.22.7: the event is the count becoming CC, so a CC written equal to
    the count does not fire, and a match fires once and not again while the
    count moves on."""
    install_rtc(cpu, 1)
    spin(cpu)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    for _ in range(5):
        cpu.step()
    cpu.write_word(CC0, cpu.read_word(COUNTER))
    cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    assert not pending(cpu)

    cpu.write_word(CC0, 8)
    cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    assert pending(cpu)

    # Firmware clears the event and the pending bit; the count is past CC.
    cpu.write_word(EVENTS_COMPARE0, 0)
    cpu.write_word(0xE000E280, 1 << RTC1_IRQ)
    for _ in range(20):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    assert not pending(cpu)


def test_a_count_that_has_not_moved_does_not_match_again(cpu):
    """At three instructions a tick the count sits at CC for three
    instructions; it became equal once, so it fires once."""
    install_rtc(cpu, 3)
    spin(cpu)
    cpu.write_word(CC0, 1)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    for _ in range(3):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    cpu.write_word(EVENTS_COMPARE0, 0)
    for _ in range(2):
        cpu.step()
    assert cpu.read_word(COUNTER) == 1
    assert cpu.read_word(EVENTS_COMPARE0) == 0


def test_a_compare_that_cannot_be_served_is_refused_and_attaches_nothing(cpu):
    """A board mistake is refused when the board is installed, rather than
    answering wrongly when the firmware runs: a compare on an address that
    does not count; a compare, event or gate word nothing mapped, or one that
    is not a plain word -- an alias stores its write in its target and a
    counter answers from the clock, so the compare would read a word nothing
    writes; and a line past those this profile's NVIC has, which would latch
    and never be taken."""
    cpu.set_profile(PROFILE_V6M)
    unmapped = RTC1 + 0x800
    good = dict(compare=CC0, event=EVENTS_COMPARE0, irq=RTC1_IRQ,
                enable=INTEN, enable_mask=INTEN_COMPARE0)
    refusals = [
        (CC0, {}),
        (unmapped, {}),
        (COUNTER, {"compare": unmapped}),
        (COUNTER, {"event": unmapped}),
        (COUNTER, {"enable": unmapped}),
        (COUNTER, {"enable": INTENSET}),
        (COUNTER, {"compare": COUNTER}),
        (COUNTER, {"irq": 32}),
    ]
    # Each is refused and none attached: the count passes CC0 = 2 with
    # INTEN set, and nothing fires.
    cpu.map_register(EVENTS_COMPARE0)
    cpu.map_register(INTEN, INTEN_COMPARE0)
    cpu.map_alias(INTENSET, INTEN, "set")
    cpu.map_register(CC0, 2)
    cpu.map_counter(COUNTER, 1)
    for counter, change in refusals:
        with pytest.raises(AbiError):
            cpu.map_compare(counter, **{**good, **change})
    spin(cpu)
    for _ in range(4):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    assert cpu.read_word(NVIC_ISPR) == 0


def test_a_line_only_the_wider_nvic_has_is_accepted_on_that_profile(cpu):
    """The bound is the profile's, not the core's widest: Armv7-M's NVIC
    has the line Armv6-M's refuses."""
    cpu.set_profile(PROFILE_V7EM)
    install_rtc(cpu, 1)
    cpu.map_compare(COUNTER, compare=CC0, event=EVENTS_COMPARE0, irq=40,
                    enable=INTEN, enable_mask=INTEN_COMPARE0)
    spin(cpu)
    cpu.write_word(CC0, 2)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    for _ in range(2):
        cpu.step()
    assert cpu.read_word(NVIC_ISPR + 4) & (1 << (40 - 32))
    assert pending(cpu)


def test_a_compare_whose_word_is_mapped_over_does_nothing_until_it_is_plain(cpu):
    """OH-326. `map_compare` refuses a word that is not plain when it
    attaches, and the same holds while it runs: with EVENTS_COMPARE0 mapped
    over as a mirror, a match neither pends the line nor writes a word the
    mirror never answers from. The compare follows the map, as it follows a
    counter mapped again, so a plain word mapped back fires at the next
    match."""
    install_rtc(cpu, 1)
    cpu.map_mirror(EVENTS_COMPARE0, CC0)
    spin(cpu)
    cpu.write_word(CC0, 2)
    cpu.write_word(INTENSET, INTEN_COMPARE0)
    for _ in range(2):
        cpu.step()
    assert cpu.read_word(COUNTER) == 2
    assert not pending(cpu)

    cpu.map_register(EVENTS_COMPARE0)
    cpu.write_word(CC0, 4)
    for _ in range(2):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    assert pending(cpu)


def test_a_gate_mapped_over_neither_pends_at_a_match_nor_on_a_write(cpu):
    """OH-326 for the gate, and for OH-325's write: INTEN mapped over as a
    constant whose read has the compare's bit set gates nothing, at the
    match or when it is written."""
    install_rtc(cpu, 1)
    cpu.map_constant(INTEN, INTEN_COMPARE0)
    spin(cpu)
    cpu.write_word(CC0, 2)
    for _ in range(2):
        cpu.step()
    assert not pending(cpu)
    cpu.write_word(INTEN, INTEN_COMPARE0)
    assert not pending(cpu)


def test_two_compares_on_one_counter_each_fire_at_their_own_value(cpu):
    """An RTC has several CC registers on one COUNTER, so the compare is
    attached to the counter rather than being a property of it."""
    cc1 = RTC1 + 0x544
    event1 = RTC1 + 0x144
    install_rtc(cpu, 1)
    cpu.map_register(cc1)
    cpu.map_register(event1)
    cpu.map_compare(COUNTER, compare=cc1, event=event1, irq=RTC1_IRQ,
                    enable=INTEN, enable_mask=1 << 17)
    spin(cpu)
    cpu.write_word(CC0, 3)
    cpu.write_word(cc1, 6)
    for _ in range(3):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    assert cpu.read_word(event1) == 0
    for _ in range(3):
        cpu.step()
    assert cpu.read_word(event1) == 1


def test_a_compare_of_zero_is_not_reached_by_a_count_that_starts_there(cpu):
    """The count is zero at the map call and first becomes something when it
    moves to one, so a CC of zero waits for a wrap this counter does not
    have. Firing it at once would be the write-equals-count case again."""
    install_rtc(cpu, 1)
    spin(cpu)
    for _ in range(10):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 0


def test_a_counter_mapped_again_is_compared_from_its_new_start(cpu):
    """`map_counter` over a counter restarts it. The compare reads the
    counter's rate and origin when it ticks rather than keeping a copy, so it
    follows the restart instead of matching against the old clock."""
    install_rtc(cpu, 1)
    spin(cpu)
    cpu.write_word(CC0, 4)
    for _ in range(3):
        cpu.step()
    cpu.map_counter(COUNTER, 2)
    for _ in range(7):
        cpu.step()
    assert cpu.read_word(COUNTER) == 3
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    cpu.step()
    assert cpu.read_word(COUNTER) == 4
    assert cpu.read_word(EVENTS_COMPARE0) == 1


def test_a_counter_reads_masked_to_its_stated_width(cpu):
    """OH-323. A two-bit counter at three instructions a tick reads 3 after
    nine instructions and 0 after twelve: it wraps at its own top rather than
    counting on into bits the register does not have."""
    cpu.map_counter(COUNTER, 3, width=2)
    spin(cpu)
    for _ in range(9):
        cpu.step()
    assert cpu.read_word(COUNTER) == 3
    for _ in range(3):
        cpu.step()
    assert cpu.read_word(COUNTER) == 0
    for _ in range(3):
        cpu.step()
    assert cpu.read_word(COUNTER) == 1


def test_a_24_bit_counter_wraps_and_its_compare_matches_again(cpu):
    """OH-323, the nRF52 RTC's own width: COUNTER is 24 bits and goes from
    0xFFFFFF to 0 (PS v1.7, §6.22), so a CC0 the count has passed is reached
    again one period later. Stepped through 2^24 + CC0 instructions at one
    instruction a tick, the fewest a whole period can take."""
    install_rtc(cpu, 1, width=24)
    spin(cpu)
    cpu.write_word(CC0, 5)
    step = cpu.step
    for _ in range(5):
        step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    cpu.write_word(EVENTS_COMPARE0, 0)

    for _ in range((1 << 24) - 1 - 5):
        step()
    assert cpu.read_word(COUNTER) == 0xFFFFFF
    step()
    assert cpu.read_word(COUNTER) == 0
    assert cpu.read_word(EVENTS_COMPARE0) == 0

    for _ in range(4):
        step()
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    step()
    assert cpu.read_word(COUNTER) == 5
    assert cpu.read_word(EVENTS_COMPARE0) == 1


def install_overflow(cpu) -> None:
    """EVENTS_OVRFLW and INTEN.OVRFLW on the RTC `install_rtc` mapped."""
    cpu.map_register(EVENTS_OVRFLW)
    cpu.map_overflow(COUNTER, event=EVENTS_OVRFLW, irq=RTC1_IRQ, enable=INTEN,
                     enable_mask=INTEN_OVRFLW)


def test_the_wrap_sets_the_overflow_event_and_pends_the_line(cpu):
    """OH-328. On the part the wrap to 0 sets EVENTS_OVRFLW and, with
    INTEN.OVRFLW, raises the RTC's line (PS v1.7, §6.22 and §6.22.10). A
    three-bit counter at two instructions a tick reads 7 after fourteen
    instructions and wraps on the sixteenth: not before, and again one
    period of sixteen later."""
    install_rtc(cpu, 2, width=3)
    install_overflow(cpu)
    spin(cpu)
    cpu.write_word(INTENSET, INTEN_OVRFLW)
    for _ in range(15):
        cpu.step()
    assert cpu.read_word(COUNTER) == 7
    assert cpu.read_word(EVENTS_OVRFLW) == 0
    assert not pending(cpu)

    cpu.step()
    assert cpu.read_word(COUNTER) == 0
    assert cpu.read_word(EVENTS_OVRFLW) == 1
    assert pending(cpu)

    cpu.write_word(EVENTS_OVRFLW, 0)
    cpu.write_word(0xE000E280, 1 << RTC1_IRQ)
    for _ in range(15):
        cpu.step()
    assert cpu.read_word(EVENTS_OVRFLW) == 0
    cpu.step()
    assert cpu.read_word(EVENTS_OVRFLW) == 1
    assert pending(cpu)


def test_the_overflow_event_is_its_own_and_the_gate_is_a_level(cpu):
    """The wrap sets EVENTS_OVRFLW whatever INTEN says and leaves
    EVENTS_COMPARE0 to its own CC, and an INTENSET.OVRFLW after it pends the
    line on the write, as OH-325 made a compare's gate do."""
    install_rtc(cpu, 1, width=2)
    install_overflow(cpu)
    spin(cpu)
    cpu.write_word(CC0, 3)
    for _ in range(3):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 1
    assert cpu.read_word(EVENTS_OVRFLW) == 0
    cpu.write_word(EVENTS_COMPARE0, 0)
    cpu.step()
    assert cpu.read_word(COUNTER) == 0
    assert cpu.read_word(EVENTS_OVRFLW) == 1
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    assert not pending(cpu)

    cpu.write_word(INTENSET, INTEN_COMPARE0)
    assert not pending(cpu)
    cpu.write_word(INTENSET, INTEN_OVRFLW)
    assert pending(cpu)


def test_an_overflow_that_cannot_be_served_is_refused_and_attaches_nothing(cpu):
    """`map_compare`'s refusals, less the compare word an overflow does not
    have: an address that does not count, an event or gate that is not a
    plain word, and a line this profile's NVIC does not have."""
    cpu.set_profile(PROFILE_V6M)
    unmapped = RTC1 + 0x800
    good = dict(event=EVENTS_OVRFLW, irq=RTC1_IRQ, enable=INTEN,
                enable_mask=INTEN_OVRFLW)
    refusals = [
        (unmapped, {}),
        (INTEN, {}),
        (COUNTER, {"event": unmapped}),
        (COUNTER, {"event": COUNTER}),
        (COUNTER, {"enable": INTENSET}),
        (COUNTER, {"irq": 32}),
    ]
    cpu.map_register(EVENTS_OVRFLW)
    cpu.map_register(INTEN, INTEN_OVRFLW)
    cpu.map_alias(INTENSET, INTEN, "set")
    cpu.map_counter(COUNTER, 1, width=1)
    for counter, change in refusals:
        with pytest.raises(AbiError):
            cpu.map_overflow(counter, **{**good, **change})
    spin(cpu)
    for _ in range(4):
        cpu.step()
    assert cpu.read_word(EVENTS_OVRFLW) == 0
    assert cpu.read_word(NVIC_ISPR) == 0


def test_a_width_the_word_cannot_hold_is_refused_and_maps_nothing(cpu):
    """No bits never advances, which is the hang `map_counter` exists to
    prevent, and more than 32 is not a word. Each is refused before the core
    is asked, so nothing is mapped."""
    for width in (0, 33, -1):
        with pytest.raises(ValueError):
            cpu.map_counter(COUNTER, 1, width=width)
        assert not cpu.is_mapped(COUNTER)


def test_clearing_the_registers_drops_every_compare(cpu):
    """A compare is board configuration, so it goes with the board -- the
    leak `streams_` and `counters_` each had before."""
    install_rtc(cpu, 1)
    cpu.clear_registers()
    cpu.map_register(EVENTS_COMPARE0)
    cpu.map_register(INTEN, INTEN_COMPARE0)
    cpu.map_register(CC0, 2)
    cpu.map_counter(COUNTER, 1)
    spin(cpu)
    for _ in range(4):
        cpu.step()
    assert cpu.read_word(EVENTS_COMPARE0) == 0
    assert not pending(cpu)


def test_an_image_takes_the_compare_interrupt_through_its_vector(cpu):
    """FreeRTOS's tick, in miniature. Thread code enables NVIC line 17, sets
    INTEN.COMPARE0 through INTENSET, writes CC0 and spins. The handler, at
    vector 16 + 17, logs, clears EVENTS_COMPARE0 and returns.

    At four instructions a tick and CC0 = 5, the count becomes 5 on the
    twentieth instruction; the handler is entered on the step after, and
    runs once, since the count does not return to 5 in the budget."""
    for profile in (PROFILE_V6M, PROFILE_V7EM):
        cpu.clear_registers()
        cpu.clear_memory()
        cpu.set_profile(profile)
        install_rtc(cpu, 4)
        program = [
            str_(3, 2),        # NVIC ISER = 1 << 17
            str_(5, 4),        # INTENSET = COMPARE0
            movs(1, 5),
            str_(1, 6),        # CC0 = 5
            B_SELF,
        ]
        handler = [
            movs(1, EXC_IRQ0 + RTC1_IRQ),
            strb(1, 7),
            adds(7, 1),        # log the mark
            movs(1, 0),
            str_(1, 0),        # EVENTS_COMPARE0 = 0
            BX_LR,
        ]
        cpu.write_word(SCB_VTOR, VECTORS)
        cpu.write_word(VECTORS + 4 * (EXC_IRQ0 + RTC1_IRQ), HANDLER | 1)
        for index, halfword in enumerate(program):
            cpu.write_halfword(PROGRAM + 2 * index, halfword)
        for index, halfword in enumerate(handler):
            cpu.write_halfword(HANDLER + 2 * index, halfword)
        regs = [0] * 16
        regs[0] = EVENTS_COMPARE0
        regs[2], regs[3] = NVIC_ISER, 1 << RTC1_IRQ
        regs[4], regs[5] = INTENSET, INTEN_COMPARE0
        regs[6] = CC0
        regs[7] = LOG
        regs[13] = STACK_TOP
        regs[14] = 0xFFFFFFFF
        regs[15] = PROGRAM
        cpu.set_regs(regs, apsr=0)

        entered = []
        for _ in range(100):
            cpu.step()
            if cpu.read_word(SCB_ICSR) & 0x1FF:
                entered.append(cpu.get_regs().r[15])
        assert entered and entered[0] == HANDLER, profile
        assert cpu.read_block(LOG, 2) == bytes([EXC_IRQ0 + RTC1_IRQ, 0]), profile
        assert cpu.read_word(EVENTS_COMPARE0) == 0
        assert not pending(cpu)
        regs = cpu.get_regs()
        assert regs.r[15] == PROGRAM + 2 * (len(program) - 1)
        assert regs.r[13] == STACK_TOP
        assert cpu.read_word(SCB_ICSR) & 0x1FF == 0
