# OpenHardware — timer 1: sixteen bits, four interrupts, and one shared byte.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## One instruction is one clock
#
# `webui/boards/atmega328p.py` states that approximation, so every count below
# is a number of steps. The prescaler runs freely, as it does on the part:
# selecting a clock does not start it from zero. `start()` therefore steps to
# a multiple of 1024, the longest prescaler, before it selects one.
#
# ## Why the two-byte reads are instructions and not `read_data`
#
# The high byte a program reads is the one TEMP took when it read the low one.
# `read_data` is somebody looking at the machine from outside, and that must
# not disturb a read the program is halfway through, so it takes no part in
# this and answers what the counter holds.

import pathlib

import pytest

from core.avr import abi
from tests.avr.test_arduino_sketch import BOARD, compile_sketch
from webui import api
from webui.boards import atmega328p as board

SKETCH = pathlib.Path(__file__).resolve().parent / "arduino" / "timer1.cpp"

SREG = 0x5F
I_FLAG = 1 << 7

SMCR = 0x53
RETI = 0x9518
SLEEP = 0x9588
SPIN = 0xCFFF        # rjmp .-2: one word that branches to itself
LDS_R16 = 0x9100     # and the address is the next word
LDS_R17 = 0x9110
STS_R16 = 0x9300

#: Somewhere clear of the vectors to run.
HOME = 0x100

#: TCCR1B's clock select bits, and how many clocks one count then takes.
PRESCALERS = {1: 1, 2: 8, 3: 64, 4: 256, 5: 1024}

TOV1 = 1 << board.TOV1
OCF1A = 1 << board.OCF1A
OCF1B = 1 << board.OCF1B
ICF1 = 1 << board.ICF1


@pytest.fixture
def uno(cpu):
    """The board installed, spinning on one word clear of the vectors."""
    board.install(cpu)
    cpu.write_program(HOME, SPIN)
    cpu.pc = HOME
    return cpu


def run(cpu, steps: int) -> None:
    for _ in range(steps):
        cpu.step()


def write16(cpu, address: int, value: int) -> None:
    """High byte first, which is the order the part requires."""
    cpu.write_data(address + 1, value >> 8)
    cpu.write_data(address, value & 0xFF)


def read16(cpu, address: int) -> int:
    return cpu.read_data(address) | cpu.read_data(address + 1) << 8


def start(cpu, mode: int, clock: int = 1, *, count: int = 0, **registers) -> None:
    """Put timer 1 in a waveform mode with a clock, on a prescaler boundary."""
    cpu.write_data(board.TCCR1B, 0)
    cpu.write_data(board.TCCR1A, mode & 3)
    cpu.write_data(board.TCCR1B, (mode >> 2) << board.WGM12)
    for name, value in registers.items():
        write16(cpu, getattr(board, name), value)
    write16(cpu, board.TCNT1, count)
    run(cpu, 1)
    run(cpu, -cpu.executed() % 1024)
    cpu.write_data(board.TIFR1, 0xFF)
    cpu.write_data(board.TCCR1B, (mode >> 2) << board.WGM12 | clock)


def set_count(cpu, value: int) -> None:
    """Write the count with the timer running. The write has priority over the
    clock it lands on, which this spends, so the next step counts."""
    write16(cpu, board.TCNT1, value)
    run(cpu, 1)


def flags(cpu) -> int:
    return cpu.read_data(board.TIFR1)


# --- the count --------------------------------------------------------------


def test_each_prescaler_sets_how_long_a_count_takes(uno):
    for clock, clocks in PRESCALERS.items():
        start(uno, 0, clock)
        run(uno, clocks * 3 - 1)
        assert read16(uno, board.TCNT1) == 2, f"clock select {clock}"
        run(uno, 1)
        assert read16(uno, board.TCNT1) == 3, f"clock select {clock}"


def test_the_count_stands_still_without_a_clock(uno):
    """No clock selected, and the two selections that count edges on pin 5,
    which nothing here is wired to."""
    for clock in (0, 6, 7):
        start(uno, 0, clock, count=0x1234)
        run(uno, 5000)
        assert read16(uno, board.TCNT1) == 0x1234, f"clock select {clock}"
        assert flags(uno) == 0


def test_the_count_is_sixteen_bits_and_overflows_past_the_last(uno):
    """In normal mode, and in 13, which is reserved and counts like it."""
    for mode in (0, 13):
        start(uno, mode, count=0xFFFE)
        run(uno, 1)
        assert read16(uno, board.TCNT1) == 0xFFFF, f"mode {mode}"
        assert not flags(uno) & TOV1, f"mode {mode}"
        run(uno, 1)
        assert read16(uno, board.TCNT1) == 0, f"mode {mode}"
        assert flags(uno) & TOV1, f"mode {mode}"


def test_clear_on_compare_wraps_at_the_register_the_mode_names(uno):
    """Modes 4 and 12: OCR1A is the top of one and ICR1 of the other."""
    for mode, top, other in ((4, "OCR1A", "ICR1"), (12, "ICR1", "OCR1A")):
        # The other register holds a lower number, so reading the wrong one shows.
        registers = {top: 299} if mode == 4 else {top: 299, other: 7}
        start(uno, mode, **registers)
        run(uno, 299)
        assert read16(uno, board.TCNT1) == 299, f"mode {mode}"
        run(uno, 1)
        assert read16(uno, board.TCNT1) == 0, f"mode {mode}"
        run(uno, 300)
        assert read16(uno, board.TCNT1) == 0, f"mode {mode}"
        assert flags(uno) & (OCF1A if mode == 4 else ICF1), f"mode {mode}"
        assert not flags(uno) & TOV1, "wrapping at the top is not an overflow"


def test_a_top_lowered_below_the_count_is_missed(uno):
    """The datasheet's warning about clear-on-compare: the count goes on to
    0xFFFF and round before it can match."""
    start(uno, 4, count=100, OCR1A=50)
    run(uno, 10)
    assert read16(uno, board.TCNT1) == 110
    set_count(uno, 0xFFFF)
    run(uno, 1)
    assert read16(uno, board.TCNT1) == 0
    assert flags(uno) & TOV1


def test_the_one_slope_pwm_modes_wrap_at_their_top_and_say_so(uno):
    """Fast PWM, whose overflow flag is set at the top and not at 0xFFFF."""
    for mode, top in ((5, 0xFF), (6, 0x1FF), (7, 0x3FF), (14, 699), (15, 699)):
        start(uno, 0, 0, OCR1A=top)    # where it takes effect at once
        start(uno, mode, **({"ICR1": top} if mode == 14 else {}))
        set_count(uno, top - 1)
        uno.write_data(board.TIFR1, 0xFF)
        run(uno, 1)
        assert read16(uno, board.TCNT1) == top, f"mode {mode}"
        assert not flags(uno) & (TOV1 | ICF1), f"mode {mode}"
        run(uno, 1)
        assert read16(uno, board.TCNT1) == 0, f"mode {mode}"
        assert flags(uno) & TOV1, f"mode {mode}"
        assert bool(flags(uno) & ICF1) == (mode == 14), f"mode {mode}"
        run(uno, top + 1)
        assert read16(uno, board.TCNT1) == 0, f"mode {mode}"


def test_the_two_slope_pwm_modes_count_up_and_back_down(uno):
    """A period is twice the top, and the overflow comes at the bottom.
    Mode 1 is where Arduino's `init()` leaves this timer and mode 8 is the one
    the TimerOne library takes its interrupt from."""
    for mode, top in ((1, 0xFF), (2, 0x1FF), (3, 0x3FF),
                      (8, 700), (9, 700), (10, 700), (11, 700)):
        start(uno, 0, 0, OCR1A=top)    # where it takes effect at once
        start(uno, mode, **({"ICR1": top} if mode in (8, 10) else {}))
        run(uno, top)
        assert read16(uno, board.TCNT1) == top, f"mode {mode}"
        run(uno, 1)
        assert read16(uno, board.TCNT1) == top - 1, f"mode {mode}"
        run(uno, top - 1)
        assert read16(uno, board.TCNT1) == 0, f"mode {mode}"
        assert not flags(uno) & TOV1, f"mode {mode}"
        run(uno, 1)
        assert read16(uno, board.TCNT1) == 1, f"mode {mode}"
        assert flags(uno) & TOV1, f"mode {mode}"
        assert bool(flags(uno) & ICF1) == (mode in (8, 10)), f"mode {mode}"


def test_a_compare_register_waits_for_the_period_to_end_in_pwm(uno):
    """And where it waits to differs: the wrap in fast PWM (14, 15), the top
    in phase-correct (10, 11), the bottom in phase-and-frequency-correct (8,
    9). The program reads back what it wrote all the while."""
    for mode, boundary in ((14, 101), (15, 101), (10, 101), (11, 101),
                           (8, 201), (9, 201)):
        start(uno, 0, 0, OCR1A=100, OCR1B=0x8000)
        start(uno, mode, ICR1=100)     # which 9, 11 and 15 do not take
        write16(uno, board.OCR1B, 50)
        assert read16(uno, board.OCR1B) == 50
        run(uno, boundary)
        assert not flags(uno) & OCF1B, f"mode {mode}: loaded early"
        run(uno, 60)
        assert flags(uno) & OCF1B, f"mode {mode}: never loaded"


def test_a_top_in_ocr1a_waits_too(uno):
    """Lowered past the count, and the period it was written in still ends
    where it would have. The next one is the shorter."""
    for mode, next_top in ((15, 101 + 40), (11, 200 + 40), (9, 200 + 40)):
        start(uno, 0, 0, OCR1A=100)
        start(uno, mode)
        run(uno, 50)
        write16(uno, board.OCR1A, 40)
        run(uno, 50)
        assert read16(uno, board.TCNT1) == 100, f"mode {mode}"
        run(uno, next_top - 100)
        assert read16(uno, board.TCNT1) == 40, f"mode {mode}"
        run(uno, 1)
        assert read16(uno, board.TCNT1) == (0 if mode == 15 else 39), f"mode {mode}"


def test_a_top_of_zero_does_not_stop_the_timer_for_good(uno):
    """OCR1A is 0 after a reset, and a sketch may well choose its mode before
    it writes the top. These modes load OCR1A only where the count turns, so a
    count that stood still off the bottom would never see what was written."""
    for mode in (9, 11):
        for count in (0, 37):
            start(uno, 0, 0, OCR1A=0)
            start(uno, mode, count=count)
            run(uno, 50)
            assert read16(uno, board.TCNT1) == (count and count + 50)
            write16(uno, board.OCR1A, 100)
            if count:
                set_count(uno, 0xFFF0)    # most of the way round
                run(uno, 0x10)
            seen = set()
            for _ in range(500):
                run(uno, 1)
                seen.add(read16(uno, board.TCNT1))
            assert seen == set(range(101)), f"mode {mode} from {count}"


def test_a_compare_register_takes_effect_at_once_outside_pwm(uno):
    for mode in (0, 13):
        start(uno, 0, 0, OCR1B=0x8000)
        start(uno, mode)
        write16(uno, board.OCR1B, 50)
        run(uno, 51)
        assert flags(uno) & OCF1B, f"mode {mode}"


# --- the shared byte --------------------------------------------------------


def program(cpu, *words: int) -> None:
    """Put instructions at HOME with the spin after them, and go there."""
    for offset, word in enumerate((*words, SPIN)):
        cpu.write_program(HOME + offset, word)
    cpu.pc = HOME


def test_a_two_byte_read_is_one_moment(uno):
    """The count goes from 0x01FF to 0x0200 between the two loads. Without the
    shared byte the answer is 0x02FF, which it never held."""
    program(uno, LDS_R16, board.TCNT1, LDS_R17, board.TCNT1 + 1)
    write16(uno, board.TCNT1, 0x01FE)
    uno.write_data(board.OCR1B + 1, 0x55)    # something else in the byte
    uno.write_data(board.TCCR1B, 1)
    uno.pc = HOME + 4
    run(uno, 2)
    uno.pc = HOME
    run(uno, 2)
    assert read16(uno, board.TCNT1) == 0x0201, "the carry did not happen"
    assert (uno.reg(16), uno.reg(17)) == (0xFF, 0x01)


def test_looking_from_outside_does_not_disturb_a_read(uno):
    """A memory panel open on the registers must not change what runs."""
    program(uno, LDS_R16, board.TCNT1, LDS_R17, board.TCNT1 + 1)
    write16(uno, board.TCNT1, 0x01FE)
    uno.write_data(board.OCR1B + 1, 0x55)    # something else in the byte
    uno.write_data(board.TCCR1B, 1)
    uno.pc = HOME + 4
    run(uno, 2)
    uno.pc = HOME
    run(uno, 1)
    assert read16(uno, board.TCNT1) == 0x0200
    run(uno, 1)
    assert uno.reg(17) == 0x01


def test_a_two_byte_write_lands_when_the_low_byte_does(uno):
    write16(uno, board.TCNT1, 0x1111)
    uno.write_data(board.TCNT1 + 1, 0x22)
    assert read16(uno, board.TCNT1) == 0x1111
    uno.write_data(board.TCNT1, 0x33)
    assert read16(uno, board.TCNT1) == 0x2233


def test_reading_a_compare_register_leaves_the_shared_byte_alone(uno):
    """OCR1x is read directly, and TCNT1 is not. So a load of OCR1A between
    the two halves of a TCNT1 read does not spoil it."""
    for register in (board.OCR1A, board.OCR1B):
        write16(uno, register, 0x5566)
        write16(uno, board.TCNT1, 0x7788)
        program(uno, LDS_R16, board.TCNT1, LDS_R17, register,
                LDS_R17, board.TCNT1 + 1)
        run(uno, 2)
        assert uno.reg(17) == 0x66
        run(uno, 1)
        assert uno.reg(17) == 0x77


def test_a_program_reads_icr1_through_the_shared_byte(uno):
    """As it does the count: the low half fetches the high one, and what the
    high half answers is whatever was fetched last."""
    start(uno, 12, 0, ICR1=0x0123, count=0x7788)
    program(uno, LDS_R16, board.ICR1, LDS_R17, board.ICR1 + 1,
            LDS_R16, board.TCNT1, LDS_R17, board.ICR1 + 1)
    run(uno, 2)
    assert (uno.reg(16), uno.reg(17)) == (0x23, 0x01)
    run(uno, 2)
    assert uno.reg(17) == 0x77


def test_the_bits_that_hold_nothing_read_zero(uno):
    """The reserved ones, and the force-compare strobes in TCCR1C, which is
    the register after TCCR1B."""
    for address, kept in ((board.TCCR1A, 0xF3), (board.TCCR1B, 0xDF),
                          (board.TCCR1B + 1, 0)):
        uno.write_data(address, 0xFF)
        assert uno.read_data(address) == kept, f"{address:#x}"


def test_icr1_is_written_only_where_it_is_the_top(uno):
    """Elsewhere the part leaves it to the capture unit."""
    start(uno, 4, 0, OCR1A=10)
    write16(uno, board.ICR1, 0x0123)
    assert read16(uno, board.ICR1) == 0
    start(uno, 12, 0)
    write16(uno, board.ICR1, 0x0123)
    assert read16(uno, board.ICR1) == 0x0123


# --- the flags --------------------------------------------------------------


def test_a_compare_match_sets_its_flag_on_the_count_after(uno):
    """And with a prescaler that is a whole count later, not one clock."""
    for register, flag in (("OCR1A", OCF1A), ("OCR1B", OCF1B)):
        start(uno, 0, 2, **{"OCR1A": 0x8000, "OCR1B": 0x8000, register: 5})
        run(uno, 8 * 6 - 1)
        assert flags(uno) == 0, register
        run(uno, 1)
        assert flags(uno) == flag, register


def test_writing_the_count_blocks_the_next_match(uno):
    """So a sketch can start the count on the compare value without an
    interrupt it did not ask for."""
    start(uno, 0, count=5, OCR1A=5, OCR1B=6)
    run(uno, 1)
    assert not flags(uno) & OCF1A
    run(uno, 1)
    assert flags(uno) & OCF1B, "only the first match is blocked"


def test_writing_the_count_onto_the_top_misses_the_top(uno):
    """The datasheet's warning: the count goes on to 0xFFFF. A top that is a
    constant and not a register is not a match, and is not missed."""
    for mode, register in ((4, "OCR1A"), (12, "ICR1"), (14, "ICR1")):
        start(uno, mode, count=100, **{register: 100})
        run(uno, 1)
        assert read16(uno, board.TCNT1) == 101, f"mode {mode}"
        assert flags(uno) & (TOV1 | ICF1) == 0, f"mode {mode}"
    start(uno, 5, count=0xFF)
    run(uno, 1)
    assert read16(uno, board.TCNT1) == 0


def test_a_write_to_the_count_takes_the_clock_it_lands_on(uno):
    """`sts TCNT1L, r16` at one clock a count: the next instruction finds what
    was written, not one more."""
    start(uno, 0, count=0x1000)
    program(uno, STS_R16, board.TCNT1)
    uno.set_reg(16, 0x42)
    uno.write_data(board.TCNT1 + 1, 0)
    run(uno, 1)
    assert read16(uno, board.TCNT1) == 0x42
    run(uno, 1)
    assert read16(uno, board.TCNT1) == 0x43


def test_a_compare_register_loses_the_bits_above_a_constant_top(uno):
    """So the sketch that sets WGM12 and forgets Arduino left WGM10 set lands
    in mode 5 and is interrupted every 256 counts, as it is on a real Uno."""
    start(uno, 5, OCR1A=15624)
    assert read16(uno, board.OCR1A) == 15624 & 0xFF
    run(uno, 512)
    uno.write_data(board.TIFR1, 0xFF)
    run(uno, 256)
    assert flags(uno) & OCF1A


def test_leaving_pwm_puts_a_waiting_compare_value_to_work(uno):
    """And a count on its way down turns round: the other modes only go up."""
    start(uno, 1)
    run(uno, 0xFF + 5)
    assert read16(uno, board.TCNT1) == 0xFF - 5
    write16(uno, board.OCR1A, 0xFD)
    uno.write_data(board.TCCR1A, 0)
    uno.write_data(board.TCCR1B, 1 << board.WGM12 | 1)
    run(uno, 3)
    assert read16(uno, board.TCNT1) == 0xFD
    run(uno, 1)
    assert read16(uno, board.TCNT1) == 0


def test_a_flag_is_cleared_by_writing_a_one_to_it(uno):
    start(uno, 0, count=0xFFFE, OCR1A=0xFFFE, OCR1B=0xFFFF)
    set_count(uno, 0xFFFD)
    run(uno, 3)
    assert flags(uno) == TOV1 | OCF1A | OCF1B
    uno.write_data(board.TIFR1, OCF1A)
    assert flags(uno) == TOV1 | OCF1B
    uno.write_data(board.TIFR1, 0)
    assert flags(uno) == TOV1 | OCF1B


def test_sbi_clears_the_one_flag_it_names(uno):
    program(uno, 0x9A00 | board.TIFR1_IO << 3 | board.OCF1A)
    start(uno, 0, count=0xFFFD, OCR1A=0xFFFE, OCR1B=0xFFFF)
    uno.pc = HOME + 1
    run(uno, 3)
    assert flags(uno) == TOV1 | OCF1A | OCF1B
    uno.pc = HOME
    run(uno, 1)
    assert flags(uno) == TOV1 | OCF1B


# --- the interrupts ---------------------------------------------------------


def test_each_flag_has_its_own_vector(uno):
    for flag, vector in ((ICF1, board.TIMER1_CAPT_VECTOR),
                         (OCF1A, board.TIMER1_COMPA_VECTOR),
                         (OCF1B, board.TIMER1_COMPB_VECTOR),
                         (TOV1, board.TIMER1_OVF_VECTOR)):
        uno.write_data(SREG, 0)
        uno.pc = HOME
        # Fast PWM topped by ICR1, so one period raises all four.
        start(uno, 0, 0, OCR1A=5, OCR1B=6)
        start(uno, 14, ICR1=10)
        run(uno, 11)
        assert flags(uno) == ICF1 | OCF1A | OCF1B | TOV1
        uno.write_data(board.TIMSK1, flag)
        uno.write_data(SREG, I_FLAG)
        run(uno, 1)
        assert uno.pc == vector, f"flag {flag:#04x}"
        assert flags(uno) == (ICF1 | OCF1A | OCF1B | TOV1) ^ flag


def test_the_vectors_are_taken_lowest_first_and_before_timer_0(uno):
    """Everything pending at once, and `reti` at each vector."""
    vectors = (board.TIMER1_COMPA_VECTOR, board.TIMER1_COMPB_VECTOR,
               board.TIMER1_OVF_VECTOR, board.TIMER0_OVF_VECTOR)
    for vector in vectors:
        uno.write_program(vector, RETI)
    # Timer 0 overflows first and stays pending behind a clear I.
    uno.write_data(board.TCCR0B, 0b011)          # clock / 64
    run(uno, 256 * board.INSTRUCTIONS_PER_TICK)
    start(uno, 0, count=0xFFFD, OCR1A=0xFFFE, OCR1B=0xFFFF)
    run(uno, 3)
    uno.write_data(board.TIMSK0, 1 << board.TOIE0)
    uno.write_data(board.TIMSK1, OCF1A | OCF1B | TOV1)
    assert uno.pc == HOME

    uno.write_data(SREG, I_FLAG)
    taken = []
    for _ in range(20):
        uno.step()
        if uno.pc in vectors:
            taken.append(uno.pc)
    assert tuple(taken) == vectors
    assert flags(uno) == 0


def test_a_match_does_not_interrupt_without_both_enables(uno):
    for enable, sreg in ((0, I_FLAG), (OCF1A, 0), (OCF1B, I_FLAG)):
        start(uno, 0, OCR1A=5, OCR1B=0x8000)
        uno.write_data(board.TIMSK1, enable)
        uno.write_data(SREG, sreg)
        run(uno, 50)
        assert uno.pc == HOME, f"TIMSK1 {enable:#04x}, SREG {sreg:#04x}"
        assert flags(uno) & OCF1A


def test_a_compare_match_ends_an_idle_sleep(uno):
    """With timer 0's interrupt off, so nothing else could."""
    program(uno, SLEEP)
    start(uno, 0, OCR1A=300, OCR1B=0x8000)
    uno.write_data(SMCR, 1)
    uno.write_data(board.TIMSK1, OCF1A)
    uno.write_data(SREG, I_FLAG)
    uno.pc = HOME
    run(uno, 301)
    assert uno.pc == HOME + 1
    run(uno, 1)
    assert uno.pc == board.TIMER1_COMPA_VECTOR


def test_a_sleep_that_a_stopped_timer_would_have_to_end_is_refused(uno):
    program(uno, SLEEP)
    uno.write_data(SMCR, 1)
    uno.write_data(board.TIMSK1, OCF1A)
    uno.write_data(SREG, I_FLAG)
    with pytest.raises(abi.Unimplemented):
        uno.step()


def test_only_a_mode_icr1_tops_can_end_a_sleep_with_the_capture_flag(uno):
    """Nothing drives the capture pin, so elsewhere ICF1 never comes."""
    program(uno, SLEEP)
    uno.write_data(SMCR, 1)
    uno.write_data(board.TIMSK1, ICF1)
    uno.pc = HOME + 1
    start(uno, 4, OCR1A=100)
    uno.write_data(SREG, I_FLAG)
    uno.pc = HOME
    with pytest.raises(abi.Unimplemented):
        uno.step()
    uno.write_data(SREG, 0)
    uno.pc = HOME + 1
    start(uno, 12, ICR1=100)
    uno.write_data(SREG, I_FLAG)
    uno.pc = HOME
    run(uno, 102)
    assert uno.pc == board.TIMER1_CAPT_VECTOR


# --- mapping it -------------------------------------------------------------

#: What the board maps, for the tests that map timer 1 themselves.
MAPPING = dict(
    registers=board.TCCR1A, flag=board.TIFR1, enable=board.TIMSK1,
    capture_vector=board.TIMER1_CAPT_VECTOR,
    compare_a_vector=board.TIMER1_COMPA_VECTOR,
    compare_b_vector=board.TIMER1_COMPB_VECTOR,
    overflow_vector=board.TIMER1_OVF_VECTOR)


def test_it_counts_and_interrupts_with_nothing_else_mapped(cpu):
    """The board maps timer 0 and the TWI too, which would hide a timer 1
    that ran only beside them."""
    cpu.map_timer16(**MAPPING)
    cpu.write_program(HOME, SPIN)
    cpu.pc = HOME
    start(cpu, 0, OCR1A=5, OCR1B=0x8000)
    cpu.write_data(board.TIMSK1, OCF1A)
    cpu.write_data(SREG, I_FLAG)
    run(cpu, 7)
    assert cpu.pc == board.TIMER1_COMPA_VECTOR


def test_an_address_or_a_vector_out_of_range_maps_nothing(cpu):
    """The step path does not check them again, so the mapping has to."""
    cpu.configure(program_words=board.PROGRAM_WORDS, data_bytes=board.DATA_BYTES)
    bad = [
        dict(registers=board.DATA_BYTES - 11),   # the last register hangs off
        dict(flag=board.DATA_BYTES),
        dict(enable=board.DATA_BYTES),
    ] + [{name: board.PROGRAM_WORDS} for name in MAPPING if name.endswith("vector")]
    # What ctypes would cut to a good value.
    for name, good in MAPPING.items():
        cut = 0x1_0000_0000 if name.endswith("vector") else 0x10000
        bad += [{name: good - cut}, {name: good + cut}]
    for change in bad:
        with pytest.raises(abi.AbiError):
            cpu.map_timer16(**{**MAPPING, **change})
        cpu.write_data(board.TCNT1, 0x5A)
        assert cpu.read_data(board.TCNT1) == 0x5A, f"{change} mapped a timer"
    cpu.map_timer16(**MAPPING)
    cpu.map_timer16(**{**MAPPING, "registers": board.DATA_BYTES - 12})


def test_a_reset_starts_the_timer_over(uno):
    """Left halfway down a slope, with a compare value in force."""
    start(uno, 8, ICR1=100, OCR1A=30)
    run(uno, 250)
    write16(uno, board.OCR1B, 0x7700)
    run(uno, 100)
    assert read16(uno, board.TCNT1) == 50, "and on the way down"
    uno.reset()
    assert read16(uno, board.TCNT1) == 0
    # Straight into mode 8: `start` goes by way of mode 0, which only counts up.
    uno.write_program(0, SPIN)
    uno.write_data(board.TCCR1B, 2 << board.WGM12 | 1)
    write16(uno, board.ICR1, 100)
    set_count(uno, 10)
    run(uno, 5)
    assert read16(uno, board.TCNT1) == 15, "still counting down"


def test_sizing_the_machine_again_takes_the_timer_out(uno):
    """Its addresses were checked against the old size."""
    uno.configure(program_words=board.PROGRAM_WORDS, data_bytes=board.DATA_BYTES)
    uno.write_data(board.TCNT1, 0x5A)
    uno.write_data(board.TCNT1 + 1, 0xA5)
    uno.write_data(board.TCCR1B, 1)
    uno.write_program(0, SPIN)
    run(uno, 10)
    assert read16(uno, board.TCNT1) == 0xA55A


# --- a compiled sketch ------------------------------------------------------


@pytest.fixture(scope="module")
def sketch() -> bytes:
    return compile_sketch(SKETCH)[0]


def test_a_compiled_sketch_toggles_a_pin_from_the_compare_interrupt(sketch):
    """**OH-438's Done-when.** 2000 counts of eight clocks is 16,000
    instructions between edges, less or more the few a handler waits for.

    The sketch checks the other half itself, and `timer1.cpp` says how: pin 12
    is high once it has compared its pairs of reads and pin 13 if any was torn.
    """
    period = 2000 * 8
    edges = []
    with api.load_firmware(BOARD, sketch, base=0) as session:
        last = 0
        for _ in range(period * 25):
            session.step()
            port = session.cpu.read_data(board.PORTB)
            if (port ^ last) & 1:
                edges.append(session.cpu.executed())
            last = port

    assert len(edges) >= 20, f"{len(edges)} edges on pin 8"
    for n, edge in enumerate(edges):
        assert abs(edge - edges[0] - n * period) <= 16, (
            f"edge {n} came {edge - edges[0]} instructions after the first, "
            f"not {n * period}")
    assert last & 1 << 4, "the sketch never finished comparing its reads"
    assert not last & 1 << 5, "a two-byte read of TCNT1 was torn"
