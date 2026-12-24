# OpenHardware — timer 2, and two timers' interrupts at once.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `test_tone.py` runs a compiled sketch's `tone()`, and skips where there is no
# AVR toolchain. These are the rules under it, and run wherever the core builds.
#
# A test of something that must NOT move also shows the timer moving, because on
# a core with no timer 2 its registers are bytes that never move either.

import pytest

from core.avr import abi
from webui.boards import atmega328p as board

SREG = 0x5F
SMCR = 0x53
I_FLAG = 1 << 7
SLEEP_ENABLE = 1 << 0        # SM2:0 zero beside it, which is idle mode

SEI = 0x9478
RETI = 0x9518
SLEEP = 0x9588
HERE = 0xCFFF                # rjmp to itself: one instruction, for ever

#: Where the program under test starts, clear of the vectors.
MAIN = 0x100

#: Bits of TIFR2 and TIMSK2, `iom328p.h:153-155,450-452`: the same in both.
OVERFLOW, COMPARE_A, COMPARE_B = 1 << 0, 1 << 1, 1 << 2

#: Bits of TWCR, `iom328p.h:720-726`: enough to send a START and have it interrupt.
TWIE, TWEN, TWSTA, TWINT = 1 << 0, 1 << 2, 1 << 5, 1 << 7

#: The waveform modes, as (WGM21:20 in TCCR2A, WGM22 in TCCR2B).
NORMAL = (0, 0)
PHASE_CORRECT = (1, 0)
CTC = (2, 0)
FAST = (3, 0)
PHASE_CORRECT_TO_OCR2A = (1, 1 << 3)
FAST_TO_OCR2A = (3, 1 << 3)

#: Clock select 1 is one tick per instruction and 4 is one per 64.
EVERY_INSTRUCTION, EVERY_64 = 1, 4


@pytest.fixture
def uno(cpu):
    board.install(cpu)
    return cpu


def start(cpu, mode=NORMAL, *, clock=EVERY_INSTRUCTION, ocr2a=0xFF, ocr2b=0xFF,
          program=()) -> None:
    """Reset, then `program` at `MAIN` and a loop after it, with timer 2 set."""
    cpu.reset()
    for offset, word in enumerate((*program, HERE)):
        cpu.write_program(MAIN + offset, word)
    cpu.pc = MAIN
    cpu.write_data(board.OCR2A, ocr2a)
    cpu.write_data(board.OCR2B, ocr2b)
    cpu.write_data(board.TCCR2A, mode[0])
    cpu.write_data(board.TCCR2B, mode[1] | clock)


def run(cpu, steps: int) -> None:
    for _ in range(steps):
        cpu.step()


def counts(cpu, steps: int) -> list[int]:
    """TCNT2 after each of the next `steps` instructions."""
    seen = []
    for _ in range(steps):
        cpu.step()
        seen.append(cpu.read_data(board.TCNT2))
    return seen


def raised(cpu, flag: int, steps: int) -> list[int]:
    """Which of the next `steps` instructions raised `flag`, counting from 1.
    Each is cleared as it is seen, the way a program clears it."""
    seen = []
    for step in range(1, steps + 1):
        cpu.step()
        if cpu.read_data(board.TIFR2) & flag:
            seen.append(step)
            cpu.write_data(board.TIFR2, flag)
    return seen


# --- the clock ---------------------------------------------------------------


def test_each_clock_select_ticks_at_its_own_prescaler(uno):
    """The datasheet's table for timer 2, which is not timer 0's."""
    for select, prescaler in enumerate((1, 8, 32, 64, 128, 256, 1024), start=1):
        start(uno, clock=select)
        run(uno, 3 * prescaler - 1)
        assert uno.read_data(board.TCNT2) == 2, prescaler
        run(uno, 1)
        assert uno.read_data(board.TCNT2) == 3, prescaler


def test_a_stopped_timer_holds_its_count_and_goes_on_from_it(uno):
    start(uno)
    run(uno, 5)
    uno.write_data(board.TCCR2B, 0)
    run(uno, 50)
    assert uno.read_data(board.TCNT2) == 5
    uno.write_data(board.TCCR2B, EVERY_INSTRUCTION)
    run(uno, 2)
    assert uno.read_data(board.TCNT2) == 7


def test_a_count_the_program_writes_is_where_it_goes_on_from(uno):
    start(uno)
    uno.write_data(board.TCNT2, 200)
    assert uno.read_data(board.TCNT2) == 200
    assert counts(uno, 3) == [201, 202, 203]


def test_a_reset_forgets_which_way_the_count_was_going(uno):
    start(uno, PHASE_CORRECT_TO_OCR2A, ocr2a=4)
    assert counts(uno, 6) == [1, 2, 3, 4, 3, 2]
    start(uno, PHASE_CORRECT_TO_OCR2A, ocr2a=4)
    uno.write_data(board.TCNT2, 2)
    assert counts(uno, 3) == [3, 4, 3]


# --- the waveform modes ------------------------------------------------------


def test_clear_on_compare_counts_one_more_than_ocr2a(uno):
    """OCR2A at 9 is ten ticks: the count holds 9 for a whole one, and the flag
    goes up as it leaves. `tone()` subtracts one from its divisor for this."""
    start(uno, CTC, ocr2a=9)
    assert counts(uno, 12) == [*range(1, 10), 0, 1, 2]
    start(uno, CTC, ocr2a=9)
    assert raised(uno, COMPARE_A, 35) == [10, 20, 30]


def test_clear_on_compare_is_not_an_overflow(uno):
    start(uno, CTC, ocr2a=9)
    run(uno, 35)
    assert uno.read_data(board.TIFR2) == COMPARE_A


def test_a_count_already_past_ocr2a_runs_on_to_the_top(uno):
    """It cannot match until it has wrapped, which is what a sketch that lowers
    OCR2A under a running count gets on the part."""
    start(uno, CTC, ocr2a=9, ocr2b=0)
    uno.write_data(board.TCNT2, 0xFD)
    assert counts(uno, 4) == [0xFE, 0xFF, 0, 1]
    assert uno.read_data(board.TIFR2) == OVERFLOW | COMPARE_B


def test_normal_mode_overflows_every_256_and_compares_on_the_way(uno):
    start(uno, NORMAL, ocr2a=99, ocr2b=49)
    assert raised(uno, OVERFLOW, 600) == [256, 512]
    start(uno, NORMAL, ocr2a=99, ocr2b=49)
    assert raised(uno, COMPARE_A, 400) == [100, 356]
    start(uno, NORMAL, ocr2a=99, ocr2b=49)
    assert raised(uno, COMPARE_B, 400) == [50, 306]


def test_fast_pwm_overflows_at_its_top(uno):
    start(uno, FAST)
    assert raised(uno, OVERFLOW, 600) == [256, 512]
    start(uno, FAST_TO_OCR2A, ocr2a=9)
    assert raised(uno, OVERFLOW, 35) == [10, 20, 30]


def test_phase_correct_counts_up_and_back_down(uno):
    """Twice TOP to a lap and not twice TOP plus two, since neither end is held
    for a second tick. Arduino's `init()` leaves timer 2 in this mode."""
    start(uno, PHASE_CORRECT_TO_OCR2A, ocr2a=4)
    assert counts(uno, 10) == [1, 2, 3, 4, 3, 2, 1, 0, 1, 2]
    start(uno, PHASE_CORRECT)
    assert raised(uno, OVERFLOW, 1100) == [1, 511, 1021]


def test_a_count_of_zero_goes_up_on_entering_phase_correct(uno):
    """`noTone()` makes this switch, from clear-on-compare."""
    start(uno, PHASE_CORRECT_TO_OCR2A, ocr2a=4)
    run(uno, 6)                                  # on the way down
    uno.write_data(board.TCCR2A, CTC[0])
    uno.write_data(board.TCCR2B, EVERY_INSTRUCTION)
    uno.write_data(board.TCNT2, 0)
    uno.write_data(board.TCCR2A, PHASE_CORRECT[0])
    assert counts(uno, 3) == [1, 2, 3]


# --- the flags ---------------------------------------------------------------


def test_writing_the_count_hides_the_next_compare(uno):
    """The datasheet: a CPU write to TCNT2 blocks any compare match on the next
    timer clock."""
    start(uno, NORMAL, ocr2a=9)
    uno.write_data(board.TCNT2, 9)
    run(uno, 1)
    assert uno.read_data(board.TCNT2) == 10
    assert not uno.read_data(board.TIFR2) & COMPARE_A

    uno.write_data(board.TCNT2, 8)
    run(uno, 2)
    assert uno.read_data(board.TIFR2) & COMPARE_A, "blocked for more than one"


def test_a_hidden_compare_does_not_clear_the_count(uno):
    """OCR2A is TOP by way of its match, so a count written there runs on."""
    for mode in (CTC, FAST_TO_OCR2A):
        start(uno, mode, ocr2a=9)
        uno.write_data(board.TCNT2, 9)
        run(uno, 1)
        assert uno.read_data(board.TCNT2) == 10, mode
        assert uno.read_data(board.TIFR2) == 0, mode
        run(uno, 0xFF - 10)
        assert uno.read_data(board.TCNT2) == 0xFF, mode
        run(uno, 1 + 10)
        assert uno.read_data(board.TCNT2) == 0, "the next match clears it"


def test_the_force_compare_strobes_read_as_zero(uno):
    uno.write_data(board.TCCR2B, 0xC0 | EVERY_INSTRUCTION)
    assert uno.read_data(board.TCCR2B) == EVERY_INSTRUCTION


def test_writing_one_clears_the_flags_it_names_and_no_others(uno):
    start(uno, NORMAL, ocr2a=3, ocr2b=3)
    run(uno, 256)
    assert uno.read_data(board.TIFR2) == OVERFLOW | COMPARE_A | COMPARE_B
    uno.write_data(board.TIFR2, COMPARE_A)
    assert uno.read_data(board.TIFR2) == OVERFLOW | COMPARE_B


def test_sbi_and_cbi_clear_only_the_flag_they_name(uno):
    """TIFR2 is I/O 0x17, in reach of both; OH-445 is the same for TIFR0."""
    address = board.TIFR2_IO << 3
    both = COMPARE_A | COMPARE_B
    for name, word, left in (
            ("sbi TIFR2, 1", 0x9A00 | address | 1, COMPARE_B),
            ("cbi TIFR2, 1", 0x9800 | address | 1, both),
            ("cbi TIFR2, 0", 0x9800 | address | 0, both)):
        start(uno, CTC, ocr2a=9, ocr2b=5, program=[0] * 10 + [word])
        run(uno, 10)
        assert uno.read_data(board.TIFR2) == both, name
        run(uno, 1)
        assert uno.read_data(board.TIFR2) == left, name


# --- delivery ----------------------------------------------------------------


def test_each_event_takes_its_own_vector_and_clears_only_its_own_flag(uno):
    """All three pending and one enabled, so the vector says which was taken."""
    for flag, vector in ((COMPARE_A, 14), (COMPARE_B, 16), (OVERFLOW, 18)):
        start(uno, NORMAL, ocr2a=3, ocr2b=3)
        run(uno, 256)
        uno.write_data(board.TCCR2B, 0)
        uno.write_data(board.TIMSK2, flag)
        uno.write_data(SREG, I_FLAG)
        run(uno, 1)
        assert uno.pc == vector
        everything = OVERFLOW | COMPARE_A | COMPARE_B
        assert uno.read_data(board.TIFR2) == everything & ~flag
        assert not uno.sreg & I_FLAG


def both_pending(cpu) -> None:
    """Timer 0's overflow and timer 2's compare, both pending and enabled."""
    start(cpu, CTC, clock=EVERY_64, ocr2a=9)
    cpu.write_data(board.TCCR0B, 0b011)          # timer 0 at clock / 64
    cpu.write_program(board.TIMER2_COMPA_VECTOR, RETI)
    cpu.write_program(board.TIMER0_OVF_VECTOR, RETI)
    run(cpu, 256 * board.INSTRUCTIONS_PER_TICK)
    assert cpu.read_data(board.TIFR0) and cpu.read_data(board.TIFR2)
    cpu.write_data(board.TCCR2B, 0)
    cpu.write_data(board.TIMSK0, 1 << board.TOIE0)
    cpu.write_data(board.TIMSK2, COMPARE_A)
    cpu.write_data(SREG, I_FLAG)


def test_timer_2_goes_first_and_timer_0_after_one_instruction_of_the_program(uno):
    """Vector 7 is below vector 16, so it is served first. The other waits for
    `reti` and for the one instruction that `reti` protects."""
    both_pending(uno)
    visited = []
    for _ in range(5):
        uno.step()
        visited.append(uno.pc)
    assert visited == [board.TIMER2_COMPA_VECTOR, MAIN, MAIN,
                       board.TIMER0_OVF_VECTOR, MAIN]


def test_the_order_is_the_vectors_and_not_which_timer_it_is(uno):
    uno.map_compare_timer(**mapping(compare_a_vector=40))
    both_pending(uno)
    run(uno, 1)
    assert uno.pc == board.TIMER0_OVF_VECTOR
    run(uno, 3)
    assert uno.pc == 40


def test_timer_2_goes_before_the_twi_whose_flag_the_vector_leaves(uno):
    """Taking the TWI's vector does not clear TWINT, where a timer's clears its
    flag: 21.9.2 of the datasheet, on TWINT."""
    both_pending(uno)
    uno.write_data(board.TIMSK0, 0)
    uno.write_program(board.TWI_VECTOR, RETI)
    uno.write_data(board.TWCR, TWINT | TWSTA | TWEN | TWIE)
    visited = []
    for _ in range(5):
        uno.step()
        visited.append(uno.pc)
    assert visited == [board.TIMER2_COMPA_VECTOR, MAIN, MAIN,
                       board.TWI_VECTOR, MAIN]
    assert not uno.read_data(board.TIFR2) & COMPARE_A
    assert uno.read_data(board.TWCR) & TWINT


# --- sleep -------------------------------------------------------------------


def test_a_compare_wakes_the_part_from_idle(uno):
    start(uno, CTC, ocr2a=99, program=(SLEEP,))
    uno.write_data(board.TIMSK2, COMPARE_A)
    uno.write_data(SMCR, SLEEP_ENABLE)
    uno.write_data(SREG, I_FLAG)
    run(uno, 100)
    assert uno.pc == MAIN + 1, "asleep, past the sleep that did it"
    run(uno, 1)
    assert uno.pc == board.TIMER2_COMPA_VECTOR


def test_a_sleep_only_a_stopped_timer_could_end_is_refused(uno):
    """And one that is stopped with its flag already up ends at once."""
    start(uno, CTC, clock=0, ocr2a=9, program=(SLEEP,))
    uno.write_data(board.TIMSK2, COMPARE_A)
    uno.write_data(SMCR, SLEEP_ENABLE)
    uno.write_data(SREG, I_FLAG)
    with pytest.raises(abi.Unimplemented, match="0x9588"):
        uno.step()

    start(uno, CTC, ocr2a=9, program=(HERE, SLEEP))
    run(uno, 10)
    uno.write_data(board.TCCR2B, 0)
    uno.write_data(board.TIMSK2, COMPARE_A)
    uno.write_data(SMCR, SLEEP_ENABLE)
    uno.write_program(MAIN, SEI)                 # which protects the sleep
    run(uno, 3)
    assert uno.pc == board.TIMER2_COMPA_VECTOR


# --- mapping -----------------------------------------------------------------


def mapping(**changed) -> dict:
    return dict(
        counter=board.TCNT2, control_a=board.TCCR2A, control_b=board.TCCR2B,
        compare_a=board.OCR2A, compare_b=board.OCR2B, flag=board.TIFR2,
        enable=board.TIMSK2, compare_a_vector=board.TIMER2_COMPA_VECTOR,
        compare_b_vector=board.TIMER2_COMPB_VECTOR,
        overflow_vector=board.TIMER2_OVF_VECTOR,
        prescalers=board.TIMER2_PRESCALERS) | changed


def test_a_mapping_that_does_not_fit_is_refused_and_the_old_one_stays(uno):
    """0x10000 above a good number is one ctypes would cut back to it."""
    registers = ("counter", "control_a", "control_b", "compare_a", "compare_b",
                 "flag", "enable")
    vectors = ("compare_a_vector", "compare_b_vector", "overflow_vector")
    good = mapping()
    bad = [{name: value} for name in registers
           for value in (uno.data_bytes, -1, good[name] + 0x10000)]
    bad += [{name: value} for name in vectors
            for value in (uno.program_words, -1, good[name] + 0x1_0000_0000)]
    bad += [dict(prescalers=value) for value in (
        (0, 1, 8, 32, 64, 128, 256), (0, 1, 8, 32, 64, 128, 256, 1000),
        (0, 1, 8, 32, 64, 128, 256, 0x10000), (0, 1, 8, 32, 64, 128, 256, -1))]
    bad += [{pad: value} for pad in ("pad_a", "pad_b")
            for value in ((uno.data_bytes, 1), (board.PINB + 0x10000, 1),
                          (board.PINB, 0x100))]
    for changed in bad:
        with pytest.raises(abi.AbiError, match="8-bit timer"):
            uno.map_compare_timer(**mapping(**changed))
    start(uno)
    assert counts(uno, 2) == [1, 2]


def test_the_core_refuses_a_pad_outside_the_data_space_by_itself(uno,
                                                                 monkeypatch):
    """`abi.py` checks first, so the core is asked with that check made blind."""
    outside = uno.data_bytes
    monkeypatch.setattr(abi.Cpu, "data_bytes", 0x10000)
    for pad in ("pad_a", "pad_b"):
        with pytest.raises(abi.AbiError, match="8-bit timer"):
            uno.map_compare_timer(**mapping(**{pad: (outside, 1)}))


def test_mapping_again_moves_the_vector(uno):
    uno.map_compare_timer(**mapping(compare_a_vector=40))
    start(uno, CTC, ocr2a=9)
    uno.write_data(board.TIMSK2, COMPARE_A)
    uno.write_data(SREG, I_FLAG)
    run(uno, 11)
    assert uno.pc == 40


def test_configure_drops_the_timer(uno):
    """A smaller space must not leave the step reading registers outside it."""
    start(uno)
    assert counts(uno, 1) == [1]
    uno.configure(program_words=uno.program_words, data_bytes=uno.data_bytes)
    start(uno)
    assert counts(uno, 3) == [0, 0, 0]
