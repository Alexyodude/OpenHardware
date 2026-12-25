# OpenHardware — the analog converter, OH-440.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# Arduino's `analogRead` sets ADSC and spins until it reads clear, so a register
# that only stores hangs it. The first half of this file is the core, with codes
# it was handed; then the board, with volts; then a compiled sketch.
#
# Section and table numbers are the ATmega328P datasheet's, 7810D.

import pytest

from core.avr import abi
from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch
from tests.avr.test_arduino_sketch import HERE as SKETCHES
from webui import api
from webui.boards import atmega328p as board

ADCL, ADCH = board.ADCL, board.ADCL + 1
ADCSRA, ADMUX = board.ADCSRA, board.ADMUX
SREG, SPL, SMCR = 0x5F, 0x5D, 0x53

ADEN, ADSC, ADATE, ADIF, ADIE = 0x80, 0x40, 0x20, 0x10, 0x08
ADLAR = 0x20
AVCC, INTERNAL = 0x40, 0xC0
SE = 1
EERIE = 0x08
I_FLAG = 0x80

NOP, RETI, SLEEP, INC_R16, RJMP_SELF = 0x0000, 0x9518, 0x9588, 0x9503, 0xCFFF
STS_R16 = 0x9300
SBI_06_6, CBI_06_3 = 0x9A36, 0x9833

#: What the bare core is told: channel 3 on AVCC, and a full-scale neighbour.
CODES = {AVCC | 3: 0x2A5, AVCC | 4: 0x3FF}


@pytest.fixture
def adc(cpu):
    """An ADC and nothing else: no timer, so its clock must not need one."""
    cpu.map_adc(data=ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
    cpu.hold_adc(CODES)
    for address in range(0x400):
        cpu.write_program(address, NOP)
    cpu.write_data(ADMUX, AVCC | 3)
    return cpu


@pytest.fixture
def uno(cpu):
    board.install(cpu)
    for address in range(0x400):
        cpu.write_program(address, NOP)
    return cpu


def steps_until_done(cpu, limit: int = 4000) -> int:
    """How many instructions ADSC stays set for."""
    for count in range(limit):
        if not cpu.read_data(ADCSRA) & ADSC:
            return count
        if cpu.pc > 0x300:
            cpu.pc = 0
        cpu.step()
    raise AssertionError("ADSC never cleared")


def result(cpu) -> int:
    return cpu.read_data(ADCL) | cpu.read_data(ADCH) << 8


def convert(cpu, mux: int) -> int:
    cpu.write_data(ADMUX, mux)
    cpu.write_data(ADCSRA, ADEN | ADSC)
    steps_until_done(cpu)
    return result(cpu)


# --- the core ---------------------------------------------------------------


def test_a_conversion_ends_by_itself_after_the_clocks_adps_asks_for(adc):
    """Tables 23-1 and 23-5: 25 ADC clocks after ADEN is set and 13 after that,
    each of them 2, 2, 4 ... 128 cycles."""
    for adps, divide in enumerate((2, 2, 4, 8, 16, 32, 64, 128)):
        adc.write_data(ADCSRA, 0)
        for clocks in (25, 13, 13):
            adc.write_data(ADCSRA, ADEN | ADSC | adps)
            assert steps_until_done(adc) == clocks * divide, (adps, clocks)
            assert adc.read_data(ADCSRA) == ADEN | ADIF | adps
            assert result(adc) == 0x2A5


def test_the_store_that_starts_a_conversion_is_its_first_cycle(adc):
    adc.set_reg(16, ADEN | ADSC)
    adc.write_program(0, STS_R16)
    adc.write_program(1, ADCSRA)
    adc.step()
    assert adc.read_data(ADCSRA) & ADSC
    assert steps_until_done(adc) == 25 * 2 - 1


def test_the_result_is_not_there_before_the_conversion_ends(adc):
    adc.write_data(ADCSRA, ADEN | ADSC)
    for _ in range(49):
        adc.step()
        assert result(adc) == 0
        assert not adc.read_data(ADCSRA) & ADIF
    adc.step()
    assert result(adc) == 0x2A5


def test_adlar_moves_a_result_that_is_already_there(adc):
    """Section 23.9.1: the change takes effect immediately."""
    assert convert(adc, AVCC | 3) == 0x2A5
    adc.write_data(ADMUX, AVCC | 3 | ADLAR)
    assert (adc.read_data(ADCH), adc.read_data(ADCL)) == (0x2A5 >> 2, (0x2A5 & 3) << 6)
    adc.write_data(ADMUX, AVCC | 3)
    assert (adc.read_data(ADCH), adc.read_data(ADCL)) == (0x2A5 >> 8, 0x2A5 & 0xFF)


def test_the_data_register_is_read_only(adc):
    assert convert(adc, AVCC | 3) == 0x2A5
    adc.write_data(ADCL, 0)
    adc.write_data(ADCH, 0)
    assert result(adc) == 0x2A5


def test_the_channel_is_the_one_selected_at_the_start(adc):
    """Section 23.5: the selection is locked once the conversion starts."""
    adc.write_data(ADCSRA, ADEN | ADSC)
    adc.write_data(ADMUX, AVCC | 4)
    steps_until_done(adc)
    assert result(adc) == 0x2A5
    assert convert(adc, AVCC | 4) == 0x3FF


def test_admux_bit_4_reads_zero(adc):
    adc.write_data(ADMUX, 0xFF)
    assert adc.read_data(ADMUX) == 0xEF


def test_neither_a_zero_nor_a_second_one_disturbs_a_running_conversion(adc):
    for value in (ADEN, ADEN | ADSC):
        adc.write_data(ADCSRA, 0)
        adc.write_data(ADCSRA, ADEN | ADSC)
        for _ in range(10):
            adc.step()
        adc.write_data(ADCSRA, value)
        assert steps_until_done(adc) == 40, f"{value:#04x}"


def test_clearing_aden_ends_a_conversion_without_a_result(adc):
    adc.write_data(ADCSRA, ADEN | ADSC)
    adc.write_data(ADCSRA, 0)
    for _ in range(100):
        adc.step()
    assert adc.read_data(ADCSRA) == 0
    assert result(adc) == 0


def test_a_start_with_the_adc_off_starts_nothing(adc):
    adc.write_data(ADCSRA, ADSC)
    assert adc.read_data(ADCSRA) == 0


def test_adif_is_cleared_by_writing_a_one_and_kept_by_writing_a_zero(adc):
    convert(adc, AVCC | 3)
    adc.write_data(ADCSRA, ADEN)
    assert adc.read_data(ADCSRA) == ADEN | ADIF
    adc.write_data(ADCSRA, ADEN | ADIF)
    assert adc.read_data(ADCSRA) == ADEN


def test_a_write_during_a_conversion_changes_the_other_bits(adc):
    convert(adc, AVCC | 3)
    adc.write_data(ADCSRA, ADEN | ADSC)
    assert adc.read_data(ADCSRA) == ADEN | ADSC | ADIF, "a start keeps the flag"
    adc.write_data(ADCSRA, ADEN | ADIE | 5)
    assert adc.read_data(ADCSRA) == ADEN | ADSC | ADIF | ADIE | 5
    adc.write_data(ADCSRA, ADEN | ADIF)
    assert adc.read_data(ADCSRA) == ADEN | ADSC


def test_a_start_and_a_clear_in_one_write_do_both(adc):
    convert(adc, AVCC | 3)
    adc.write_data(ADCSRA, ADEN | ADSC | ADIF)
    assert adc.read_data(ADCSRA) == ADEN | ADSC


def test_clearing_aden_keeps_a_flag_that_is_set(adc):
    convert(adc, AVCC | 3)
    adc.write_data(ADCSRA, 0)
    assert adc.read_data(ADCSRA) == ADIF


def test_sbi_and_cbi_on_a_low_adcsra_are_read_modify_writes(cpu):
    """Section 23.9.2 warns of it. This part's ADCSRA is out of their reach, and
    an ATmega8's, at 0x26, is not."""
    low = 0x26
    cpu.map_adc(data=ADCL, control=low, mux=ADMUX, vector=board.ADC_VECTOR)
    cpu.hold_adc({0: 1})
    for address, word in enumerate((SBI_06_6, NOP, NOP, CBI_06_3)):
        cpu.write_program(address, word)
    cpu.write_data(low, ADEN | ADIE)
    cpu.step()
    assert cpu.read_data(low) == ADEN | ADSC | ADIE
    for _ in range(50):
        if cpu.pc == 3:
            cpu.pc = 1
        cpu.step()
    assert cpu.read_data(low) == ADEN | ADIF | ADIE
    cpu.pc = 3
    cpu.step()
    assert cpu.read_data(low) == ADEN


def test_a_selection_with_no_answer_is_refused_where_it_starts(adc):
    adc.write_data(ADMUX, INTERNAL | 5)
    adc.write_data(ADCSRA, ADEN)
    with pytest.raises(abi.MemoryFault, match="channel 5 with REFS1:0 at 3"):
        adc.write_data(ADCSRA, ADEN | ADSC)
    assert adc.read_data(ADCSRA) == ADEN, "and nothing was stored"

    adc.set_reg(16, ADEN | ADSC)
    adc.write_program(0, STS_R16)
    adc.write_program(1, ADCSRA)
    with pytest.raises(abi.MemoryFault, match="channel 5 with REFS1:0 at 3"):
        adc.step()


def test_an_auto_trigger_nothing_raises_is_refused(adc):
    adc.write_data(board.ADCSRB, 1)
    adc.set_reg(16, ADEN | ADATE)
    adc.write_program(0, STS_R16)
    adc.write_program(1, ADCSRA)
    with pytest.raises(abi.MemoryFault, match="ADATE"):
        adc.step()
    assert adc.read_data(ADCSRA) == 0


def test_a_refusal_does_not_colour_the_next_fault(adc):
    adc.write_data(board.ADCSRB, 1)
    with pytest.raises(abi.MemoryFault, match="ADATE"):
        adc.write_data(ADCSRA, ADATE)
    with pytest.raises(abi.MemoryFault, match="outside") as caught:
        adc.read_data(adc.data_bytes)
    assert "ADATE" not in str(caught.value)


def test_mapping_again_starts_from_nothing(adc):
    convert(adc, AVCC | 3)
    adc.map_adc(data=ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
    assert adc.read_data(ADCSRA) == 0
    assert result(adc) == 0
    with pytest.raises(abi.MemoryFault, match="channel 3"):
        adc.write_data(ADCSRA, ADEN | ADSC)
    adc.hold_adc(CODES)
    adc.write_data(ADCSRA, ADEN | ADSC)
    assert steps_until_done(adc) == 50, "a first conversion again"


def test_a_reset_forgets_the_conversion_and_not_the_pads(adc):
    convert(adc, AVCC | 3)
    adc.write_data(ADCSRA, ADEN | ADSC)
    adc.reset()
    assert adc.read_data(ADCSRA) == 0
    assert result(adc) == 0
    for address in range(0x400):
        adc.write_program(address, NOP)
    adc.write_data(ADMUX, AVCC | 3)
    adc.write_data(ADCSRA, ADEN | ADSC)
    assert steps_until_done(adc) == 25 * 2, "the first conversion again"
    assert result(adc) == 0x2A5


def test_configure_drops_the_adc(adc):
    adc.configure(adc.program_words, adc.data_bytes)
    adc.write_data(ADCSRA, 0xFF)
    assert adc.read_data(ADCSRA) == 0xFF, "a plain byte again"
    with pytest.raises(abi.AbiError):
        adc.hold_adc(CODES)


def test_an_adc_that_cannot_be_mapped_is_refused(cpu):
    good = dict(data=ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
    wrong = [{name: good[name] + bad} for name in ("data", "control", "mux")
             for bad in (0x10000, -0x10000)]
    wrong += [{name: cpu.data_bytes} for name in ("data", "control", "mux")]
    wrong += [dict(data=cpu.data_bytes - 1), dict(control=ADCL), dict(control=ADCH),
              dict(mux=ADCL), dict(mux=ADCH), dict(mux=ADCSRA),
              dict(mux=ADCSRA + 1), dict(control=ADCL - 1),
              dict(control=cpu.data_bytes - 1),
              dict(vector=cpu.program_words), dict(vector=-1),
              dict(vector=board.ADC_VECTOR + (1 << 32))]
    for change in wrong:
        with pytest.raises(abi.AbiError):
            cpu.map_adc(**{**good, **change})
    cpu.write_data(ADCSRA, 0xFF)
    assert cpu.read_data(ADCSRA) == 0xFF, "nothing was mapped"


def test_a_table_that_cannot_be_held_changes_nothing(adc):
    for bad in ({AVCC | ADLAR: 0}, {0x10: 0}, {0x100: 0}, {-1: 0},
                {AVCC: 0x400}, {AVCC: -1}, {AVCC: 0xFFFF}):
        with pytest.raises(abi.AbiError):
            adc.hold_adc(bad)
    assert convert(adc, AVCC | 3) == 0x2A5


# --- the interrupt and the sleep --------------------------------------------


def test_a_finished_conversion_takes_its_vector_and_clears_adif(adc):
    adc.write_data(SREG, I_FLAG)
    adc.write_data(ADCSRA, ADEN | ADSC | ADIE)
    adc.write_program(board.ADC_VECTOR, RETI)
    adc.pc = 0x100
    for _ in range(50):
        adc.step()
    assert adc.pc == 0x100 + 50
    assert adc.read_data(ADCSRA) == ADEN | ADIE | ADIF

    adc.step()
    assert adc.pc == board.ADC_VECTOR
    assert adc.read_data(ADCSRA) == ADEN | ADIE
    assert not adc.read_data(SREG) & I_FLAG
    adc.step()
    assert adc.pc == 0x100 + 50


def test_no_vector_without_both_adie_and_i(adc):
    for sreg, adie in ((0, ADIE), (I_FLAG, 0)):
        adc.write_data(ADCSRA, ADIF)
        adc.write_data(SREG, sreg)
        adc.write_data(ADCSRA, ADEN | ADSC | adie)
        adc.pc = 0x100
        for _ in range(60):
            adc.step()
        assert adc.pc == 0x100 + 60, (sreg, adie)
        assert adc.read_data(ADCSRA) & ADIF


def both_due(uno) -> None:
    """Stopped at 0x101 with timer 0's overflow and the ADC both due."""
    convert(uno, AVCC)
    uno.write_data(board.TIMSK0, 1 << board.TOIE0)
    uno.write_data(board.TCCR0B, 1)  # one count an instruction
    uno.write_data(ADCSRA, ADEN | ADIE)
    uno.write_program(0x101, RJMP_SELF)
    uno.pc = 0x101
    while not uno.read_data(board.TIFR0) & 1 << board.TOV0:
        uno.step()
    uno.write_data(SREG, I_FLAG)


def test_with_two_interrupts_due_the_lower_vector_goes_first(uno):
    """Section 6.7, and the other one is still due when the first is done."""
    both_due(uno)
    uno.write_program(board.ADC_VECTOR, RETI)
    uno.write_program(board.TIMER0_OVF_VECTOR, RETI)

    visited = []
    for _ in range(4):
        uno.step()
        visited.append(uno.pc)
    # The instruction after a `reti` always runs, hence 0x101 between them.
    assert visited == [board.TIMER0_OVF_VECTOR, 0x101, 0x101, board.ADC_VECTOR]
    assert not uno.read_data(board.TIFR0) & 1 << board.TOV0


def test_timer_1_goes_before_the_adc_and_each_clears_only_its_own_flag(uno):
    convert(uno, AVCC)
    uno.write_data(ADCSRA, ADEN | ADIE)
    uno.write_data(board.TIMSK1, 1 << board.OCF1A)
    uno.write_data(board.TCCR1B, 1)
    uno.write_program(board.TIMER1_COMPA_VECTOR, RETI)
    uno.write_program(board.ADC_VECTOR, RETI)
    uno.write_program(0x101, RJMP_SELF)
    uno.pc = 0x101
    # OCR1A resets to 0, so the count meets it when it comes round.
    while not uno.read_data(board.TIFR1) & 1 << board.OCF1A:
        uno.step()
    uno.write_data(SREG, I_FLAG)

    uno.step()
    assert uno.pc == board.TIMER1_COMPA_VECTOR
    assert not uno.read_data(board.TIFR1) & 1 << board.OCF1A
    assert uno.read_data(ADCSRA) & ADIF
    for _ in range(3):
        uno.step()
    assert uno.pc == board.ADC_VECTOR
    assert not uno.read_data(ADCSRA) & ADIF


def test_the_adc_goes_before_eeprom_ready_which_keeps_waiting(uno):
    """EEPROM ready has no flag, so it is still due once the ADC is served."""
    convert(uno, AVCC)
    uno.write_data(ADCSRA, ADEN | ADIE)
    uno.write_data(board.EECR, EERIE)
    uno.write_program(board.ADC_VECTOR, RETI)
    uno.write_data(SREG, I_FLAG)

    uno.step()
    assert uno.pc == board.ADC_VECTOR
    assert not uno.read_data(ADCSRA) & ADIF
    for _ in range(3):
        uno.step()
    assert uno.pc == board.EE_READY_VECTOR


def test_an_adc_vector_below_the_timers_goes_first(uno):
    """The order is the vectors', not which peripheral is asked first."""
    low = board.TIMER0_OVF_VECTOR - 2
    uno.map_adc(data=ADCL, control=ADCSRA, mux=ADMUX, vector=low)
    board.hold_volts(uno, {})
    both_due(uno)
    uno.step()
    assert uno.pc == low
    assert uno.read_data(board.TIFR0) & 1 << board.TOV0


def test_a_push_onto_the_flag_does_not_change_the_vector(uno):
    """The return address 0x0101 lands on TIFR0 and clears TOV0. The timer's
    vector is still the one that was due, and the ADC's flag is untouched."""
    both_due(uno)
    uno.write_data(SPL, board.TIFR0 + 1)
    uno.write_data(SPL + 1, 0)
    uno.step()
    assert uno.pc == board.TIMER0_OVF_VECTOR
    assert uno.read_data(ADCSRA) & ADIF


def asleep_soon(cpu, control: int) -> None:
    cpu.write_program(0, SLEEP)
    cpu.write_program(1, INC_R16)
    cpu.write_program(board.ADC_VECTOR, RETI)
    cpu.write_data(SMCR, SE)
    cpu.write_data(SREG, I_FLAG)
    cpu.write_data(ADCSRA, control)


def test_an_idle_sleep_starts_a_conversion_and_ends_with_it(adc):
    """Section 23.6. The sleep is its own first cycle, as a store is."""
    asleep_soon(adc, ADEN | ADIE)
    for _ in range(50):
        adc.step()
        assert adc.pc == 1
    adc.step()
    assert adc.pc == board.ADC_VECTOR
    assert result(adc) == 0x2A5
    adc.step()
    adc.step()
    assert adc.reg(16) == 1


def test_a_sleep_does_not_restart_a_conversion_that_is_running(adc):
    asleep_soon(adc, ADEN | ADIE | ADSC)
    adc.write_program(0, NOP)
    adc.write_program(1, SLEEP)
    for _ in range(50):
        adc.step()
    assert adc.pc == 2
    adc.step()
    assert adc.pc == board.ADC_VECTOR


def test_a_sleep_into_a_conversion_with_no_answer_is_refused(adc):
    asleep_soon(adc, ADEN | ADIE)
    adc.write_data(ADMUX, 0)
    for _ in range(2):  # refused, and awake to be refused again
        with pytest.raises(abi.MemoryFault, match="channel 0 with REFS1:0 at 0"):
            adc.step()
        adc.pc = 0


def test_a_sleep_the_adc_cannot_end_is_refused(adc):
    for control in (ADEN, ADIE):
        asleep_soon(adc, control)
        adc.pc = 0
        with pytest.raises(abi.Unimplemented, match="0x9588"):
            adc.step()


def test_a_sleep_with_adie_clear_converts_nothing(uno):
    """Arduino's `init()` leaves ADEN set and ADMUX at 0, the AREF pin, in every
    sketch. One that sleeps on the timer must not be refused for that."""
    asleep_soon(uno, ADEN)
    uno.write_data(board.TIMSK0, 1 << board.TOIE0)
    uno.write_data(board.TCCR0B, 1)
    uno.step()
    assert uno.pc == 1
    assert uno.read_data(ADCSRA) == ADEN


# --- the board --------------------------------------------------------------


def test_a_held_voltage_converts_against_the_reference_refs_picks(uno):
    """Section 23.7: ADC = VIN * 1024 / VREF."""
    for volts, supply, internal in ((2.5, 512, 1023), (0.825, 168, 768),
                                    (0.0, 0, 0), (5, 1023, 1023), (1.1, 225, 1023),
                                    (4.99, 1021, 1023), (1.7e308, 1023, 1023)):
        for channel in range(6):
            board.hold_volts(uno, {board.HEADER[f"A{channel}"]: volts})
            assert convert(uno, AVCC | channel) == supply, (volts, channel)
            assert convert(uno, INTERNAL | channel) == internal, (volts, channel)
            others = {convert(uno, AVCC | other) for other in range(8)
                      if other != channel}
            assert others == {0}, "a pad left out reads 0"


def test_the_bandgap_and_ground_channels_answer(uno):
    assert convert(uno, AVCC | 14) == 225
    assert convert(uno, INTERNAL | 14) == 1023
    assert convert(uno, AVCC | 15) == convert(uno, INTERNAL | 15) == 0


def test_what_the_board_states_no_voltage_for_is_refused(uno):
    board.hold_volts(uno, {board.HEADER["A0"]: 2.5})
    aref_and_reserved = [refs | channel for refs in (0x00, 0x80)
                         for channel in range(16)]
    sensor_and_reserved = [refs | channel for refs in (AVCC, INTERNAL)
                           for channel in range(8, 14)]
    for mux in aref_and_reserved + sensor_and_reserved:
        uno.write_data(ADMUX, mux)
        with pytest.raises(abi.MemoryFault, match="the ADC has no answer"):
            uno.write_data(ADCSRA, ADEN | ADSC)


def test_a_voltage_that_is_not_one_is_refused_and_nothing_changes(uno):
    pad = board.HEADER["A0"]
    board.hold_volts(uno, {pad: 2.5})
    for bad in (-0.1, float("nan"), float("inf"), True, "2.5", None, 10 ** 400):
        with pytest.raises(ValueError, match="finite voltage"):
            board.hold_volts(uno, {pad: bad})
    for nowhere in (("C", 6), ("E", 0), "A0"):
        with pytest.raises(ValueError, match="no header pin"):
            board.hold_volts(uno, {nowhere: 1.0})
    assert convert(uno, AVCC) == 512
    board.hold_volts(uno, {board.HEADER["13"]: 5.0})
    assert convert(uno, AVCC) == 0, "a pad with no channel converts nowhere"


# --- a compiled sketch ------------------------------------------------------


def test_a_compiled_analogread_returns_and_the_sketch_goes_on():
    image, _ = compile_sketch(SKETCHES / "arduino" / "analog.cpp",
                              (*SERIAL_SOURCES, "wiring_analog.c"))
    with api.load_firmware(BOARD, image, base=0) as session:
        board.hold_volts(session.cpu, {board.HEADER["A0"]: 2.5,
                                       board.HEADER["A3"]: 0.825})
        for _ in range(60_000):
            session.step()
        assert board.uart0_output(session.cpu) == b"512\r\n168\r\n768\r\n"
        assert api.pin_levels(session.runtime, session.cpu)["13"] == "high"
