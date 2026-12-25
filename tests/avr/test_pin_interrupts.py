# OpenHardware — the interrupts a pin raises: INT0, INT1 and PCINT0 to PCINT2.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-446. `attachInterrupt` used to store its handler and nothing ever called
# it. The first tests run on the Uno's map with instructions written below and
# need no toolchain; the last ones build a sketch that calls `attachInterrupt`.

import pathlib

import pytest

from core.avr import abi
from tests.avr.test_arduino_sketch import BOARD, BUDGET, compile_sketch
from webui import api
from webui.boards import atmega328p as board

SREG, SMCR = 0x5F, 0x53
I_FLAG = 1 << 7
NOP, SEI, RETI, SLEEP = 0x0000, 0x9478, 0x9518, 0x9588

#: Where `main` runs: past all 26 vectors.
MAIN = 26 * board.VECTOR_WORDS

INT0, INT1, PCINT0, PCINT1, PCINT2 = 2, 4, 6, 8, 10  # vectors, as word addresses
LOW, CHANGE, FALLING, RISING = range(4)  # EICRA's modes, as the datasheet numbers them

D2, D3 = board.HEADER["2"], board.HEADER["3"]


@pytest.fixture
def uno(cpu):
    """The Uno's map, `reti` at every vector, `nop`s round and round from
    `MAIN`, and I set."""
    board.install(cpu)
    for vector in range(0, MAIN, board.VECTOR_WORDS):
        cpu.write_program(vector, RETI)
    for word in range(MAIN, MAIN + 63):
        cpu.write_program(word, NOP)
    cpu.write_program(MAIN + 63, 0xCFC0)  # rjmp back to MAIN
    cpu.pc = MAIN
    cpu.write_data(SREG, I_FLAG)
    return cpu


def taken(cpu, steps: int = 12) -> list[int]:
    """The vectors taken over the next `steps`, in order."""
    vectors = []
    for _ in range(steps):
        cpu.step()
        if cpu.pc < MAIN:
            vectors.append(cpu.pc)
    return vectors


def flags(cpu) -> tuple[int, int]:
    return cpu.read_data(board.EIFR), cpu.read_data(board.PCIFR)


def test_int0_and_int1_run_once_for_each_edge_eicra_chose(uno):
    for pin, vector, bit, shift in ((D2, INT0, 0, 0), (D3, INT1, 1, 2)):
        uno.write_data(board.EIMSK, 1 << bit)
        for mode, on_rise, on_fall in (
            (CHANGE, [vector], [vector]),
            (FALLING, [], [vector]),
            (RISING, [vector], []),
        ):
            uno.write_data(board.EICRA, LOW)  # drops what the last mode left
            board.drive_gpio(uno, {pin: False})
            uno.write_data(board.EICRA, mode << shift)
            assert taken(uno) == [], "a level that was already there is no edge"
            board.drive_gpio(uno, {pin: True})
            assert taken(uno) == on_rise, (pin, mode, "rising")
            board.drive_gpio(uno, {pin: True})
            assert taken(uno) == [], "driven to the level it was at"
            board.drive_gpio(uno, {pin: False})
            assert taken(uno) == on_fall, (pin, mode, "falling")
        uno.write_data(board.EIMSK, 0)


def test_a_low_level_interrupts_for_as_long_as_it_lasts_and_sets_no_flag(uno):
    uno.write_data(board.EIMSK, 1)
    uno.write_data(board.EICRA, LOW)
    board.drive_gpio(uno, {D2: True})
    assert taken(uno) == []
    board.drive_gpio(uno, {D2: False})
    assert flags(uno)[0] == 0
    # The handler, `reti`, one instruction of the program, and again.
    assert taken(uno, 9) == [INT0] * 3
    board.drive_gpio(uno, {D2: True})
    assert taken(uno) == []


def test_going_to_low_level_mode_drops_the_edge_that_was_waiting(uno):
    uno.write_data(board.EICRA, CHANGE | CHANGE << 2)
    board.drive_gpio(uno, {D2: True, D3: True})
    assert flags(uno)[0] == 0b11
    uno.write_data(board.EICRA, LOW | CHANGE << 2)
    assert flags(uno)[0] == 0b10


def test_an_edge_is_flagged_while_disabled_and_a_one_clears_only_its_own_flag(uno):
    uno.write_data(board.EICRA, CHANGE | CHANGE << 2)
    uno.write_data(board.PCMSK0, 0xFF)
    uno.write_data(board.PCMSK2, 0xFF)
    board.drive_gpio(uno, {D2: True, D3: True, board.HEADER["8"]: True})
    assert flags(uno) == (0b11, 0b101)
    assert taken(uno) == []

    uno.write_data(board.EIFR, 0b01)
    uno.write_data(board.PCIFR, 0b100)
    assert flags(uno) == (0b10, 0b001)
    uno.write_data(board.EIFR, 0)
    assert flags(uno) == (0b10, 0b001), "a zero clears nothing"

    uno.write_data(board.EIMSK, 0b11)
    assert taken(uno) == [INT1], "the edge that came while it was disabled"
    assert flags(uno) == (0, 0b001), "taking the vector clears its flag only"


def test_sbi_and_cbi_on_eifr_clear_only_the_flag_they_name(uno):
    """The datasheet's section 7.5, as `test_timer.py` holds TIFR0 to it. Both
    flags are up each time, and only the one `sbi` names goes."""
    uno.write_data(board.EICRA, CHANGE | CHANGE << 2)
    address = (board.EIFR - 0x20) << 3
    level = False
    for name, encoding, left in (
        ("sbi EIFR, 0", 0x9A00 | address | 0, 0b10),
        ("sbi EIFR, 1", 0x9A00 | address | 1, 0b01),
        ("cbi EIFR, 0", 0x9800 | address | 0, 0b11),
        ("sbi EIFR, 2", 0x9A00 | address | 2, 0b11),
    ):
        level = not level
        board.drive_gpio(uno, {D2: level, D3: level})
        assert uno.read_data(board.EIFR) == 0b11, name
        uno.write_program(uno.pc, encoding)
        uno.step()
        assert uno.read_data(board.EIFR) == left, name


def test_a_ports_pin_change_interrupt_watches_the_pins_its_mask_names(uno):
    for label, vector, bit, mask in (
        ("8", PCINT0, 0, board.PCMSK0),
        ("A0", PCINT1, 1, board.PCMSK1),
        ("7", PCINT2, 2, board.PCMSK2),
    ):
        pin = board.HEADER[label]
        uno.write_data(board.PCICR, 0b111)
        board.drive_gpio(uno, {pin: True})
        assert flags(uno)[1] == 0 and taken(uno) == [], (label, "masked")

        uno.write_data(mask, 1 << pin[1])
        for level in (False, True):
            board.drive_gpio(uno, {pin: level})
            assert flags(uno)[1] == 1 << bit
            assert taken(uno) == [vector], (label, level)
        board.drive_gpio(uno, {pin: True, ("B", 1): True, ("C", 1): True,
                               ("D", 6): True})
        assert taken(uno) == [], (label, "another pin of each port")
        uno.write_data(mask, 0)
        board.drive_gpio(uno, {})


def test_the_lowest_vector_goes_first(uno):
    # An overflow of timer 0, with the interrupts off.
    uno.write_data(SREG, 0)
    uno.write_data(board.TIMSK0, 1 << board.TOIE0)
    uno.write_data(board.TCCR0B, 3)  # a count each INSTRUCTIONS_PER_TICK
    for _ in range(256 * board.INSTRUCTIONS_PER_TICK):
        uno.step()
    assert uno.read_data(board.TIFR0) & 1 << board.TOV0

    uno.write_data(board.EICRA, CHANGE | CHANGE << 2)
    uno.write_data(board.EIMSK, 0b11)
    uno.write_data(board.PCICR, 0b111)
    for mask in (board.PCMSK0, board.PCMSK1, board.PCMSK2):
        uno.write_data(mask, 0xFF)
    board.drive_gpio(uno, dict.fromkeys(board.HEADER.values(), True))
    uno.write_data(SREG, I_FLAG)
    assert taken(uno, 20) == [INT0, INT1, PCINT0, PCINT1, PCINT2,
                              board.TIMER0_OVF_VECTOR]


def test_a_pin_goes_before_the_twi_and_the_twi_still_follows(uno):
    """One list in vector order holds both. Taking the TWI's vector leaves
    TWINT up, so only turning TWIE off stops it."""
    uno.write_data(board.TWCR, 0xA5)  # TWINT, TWSTA, TWEN and TWIE: a START
    uno.write_data(board.EICRA, CHANGE)
    uno.write_data(board.EIMSK, 1)
    board.drive_gpio(uno, {D2: True})
    assert taken(uno, 4) == [INT0, board.TWI_VECTOR]  # `reti` protects one step
    uno.write_data(board.TWCR, 0x04)
    assert board.TWI_VECTOR not in taken(uno)


def test_an_edge_the_program_makes_on_its_own_output_counts(uno):
    uno.write_data(board.EICRA, CHANGE)
    uno.write_data(board.EIMSK, 1)
    pd2 = 1 << D2[1]
    for register, value, what in (
        (board.PORTD, pd2, "a pull-up switched on"),
        (board.DDRD, pd2, None),
        (board.PORTD, 0, "an output driven low"),
        (board.PIND, pd2, "PINx toggling an output"),
        (board.DDRD, 0, None),
        (board.PORTD, 0, "a pull-up switched off"),
    ):
        uno.write_data(register, value)
        assert taken(uno) == ([INT0] if what else []), what or "no level moved"
    board.drive_gpio(uno, {D2: True})
    assert taken(uno) == [INT0]
    uno.write_data(board.DDRD, pd2)
    assert taken(uno) == [INT0], "an output taking the pin low against the wire"


def test_a_pin_interrupt_wakes_a_sleep(uno):
    uno.write_data(SMCR, 1)  # sleep enabled, idle
    uno.write_data(board.PCMSK2, 1 << D2[1])
    for enable, bit, sense, vector, what in (
        (board.EIMSK, 0, FALLING, INT0, "an edge"),
        (board.EIMSK, 0, LOW, INT0, "a low level"),
        (board.PCICR, 2, LOW, PCINT2, "a pin change"),
    ):
        board.drive_gpio(uno, {D2: True})
        uno.write_data(board.EICRA, sense)
        uno.write_data(board.PCIFR, 0b111)  # drops the change just made
        uno.write_data(enable, 1 << bit)
        uno.pc = MAIN
        uno.write_program(MAIN, SLEEP)
        assert taken(uno, 100) == [], what
        assert uno.pc == MAIN + 1, "asleep: nothing after the sleep ran"
        board.drive_gpio(uno, {D2: False})
        assert taken(uno, 1) == [vector], what
        uno.write_data(enable, 0)
        taken(uno)
        assert uno.pc > MAIN + 1, "and the program went on"


def test_a_sleep_no_watched_pin_could_end_is_refused(uno):
    uno.write_data(SMCR, 1)  # sleep enabled, idle
    uno.write_data(board.PCICR, 0b111)  # and no PCMSKn names a pin
    uno.write_program(MAIN, SLEEP)
    with pytest.raises(abi.Unimplemented, match="0x9588"):
        uno.step()


def test_bit_7_of_pcmsk1_reads_zero(uno):
    """Port C has no PCINT15: DS40002061B section 13.2.7."""
    masks = (board.PCMSK0, board.PCMSK1, board.PCMSK2)
    for mask in masks:
        uno.write_data(mask, 0xFF)
    assert [uno.read_data(mask) for mask in masks] == [0xFF, 0x7F, 0xFF]


def test_a_sleep_only_pcmsk1s_reserved_bit_could_end_is_refused(uno):
    uno.write_data(SMCR, 1)  # sleep enabled, idle
    uno.write_data(board.PCICR, 0b010)
    uno.write_data(board.PCMSK1, 0x80)
    uno.write_program(MAIN, SLEEP)
    with pytest.raises(abi.Unimplemented, match="0x9588"):
        uno.step()


def test_a_reset_or_a_new_mapping_is_not_an_edge(uno):
    pd2 = 1 << D2[1]
    uno.write_data(board.PORTD, pd2)
    uno.reset()  # the pull-up goes, and the pin with it
    assert uno.read_data(board.PIND) == 0
    uno.write_data(board.EICRA, FALLING)
    uno.write_data(board.DDRD, 0)  # looks at the pins again
    assert flags(uno) == (0, 0), "a reset"

    board.drive_gpio(uno, {D2: False})
    uno.write_data(board.PORTD, pd2)
    # Forgets what was driving the port, so the pull-up has the pin.
    uno.map_port(pin=board.PIND, direction=board.DDRD, output=board.PORTD)
    assert uno.read_data(board.PIND) == pd2
    uno.write_data(board.EICRA, RISING)
    uno.write_data(board.DDRD, 0)
    assert flags(uno) == (0, 0), "a mapping"


def test_a_watchdog_restart_is_not_an_edge(uno):
    pd2 = 1 << D2[1]
    uno.write_data(board.PORTD, pd2)
    uno.write_data(board.WDTCSR, 1 << 3)  # WDE: restart at the time-out
    uno.write_program(0, 0xCFFF)  # rjmp to itself, where a restart begins
    uno.pc = 0
    for _ in range(board.WATCHDOG_INSTRUCTIONS + 1):
        uno.step()
    assert uno.read_data(board.PORTD) == 0, "it restarted"
    uno.write_data(board.EICRA, FALLING)
    uno.write_data(board.DDRD, 0)
    assert flags(uno) == (0, 0)


def test_mapping_a_vector_again_moves_it_to_the_new_pin(uno):
    uno.map_external_interrupt(flag=board.EIFR, enable=board.EIMSK, bit=0, vector=INT0,
                               pin=board.PIND, pin_bit=4, sense=board.EICRA)
    uno.write_data(board.EICRA, CHANGE)
    uno.write_data(board.EIMSK, 1)
    board.drive_gpio(uno, {D2: True})
    assert taken(uno) == [], "the old pin"
    board.drive_gpio(uno, {D2: True, board.HEADER["4"]: True})
    assert taken(uno) == [INT0], "the new one"


def test_an_edge_a_timer_makes_on_its_own_pad_counts(uno):
    """Pin 3 is INT1, PCINT19 and timer 2's OC2B, so `analogWrite(3, n)` raises
    one rising and one falling edge for each period."""
    uno.write_data(board.DDRD, 1 << 3)
    uno.write_data(board.OCR2B, 99)
    uno.write_data(board.TCCR2A, 0b10_0011)  # COM2B1, and fast PWM
    uno.write_data(board.TCCR2B, 1)          # a count for each instruction
    for mode, edges in ((RISING, 1), (FALLING, 1), (CHANGE, 2)):
        uno.write_data(board.EICRA, mode << 2)
        while uno.read_data(board.TCNT2) != 10:  # clear of either edge
            uno.step()
        uno.write_data(board.EIFR, 0b11)
        uno.write_data(board.EIMSK, 0b10)
        assert taken(uno, 1024).count(INT1) == 4 * edges, mode
        uno.write_data(board.EIMSK, 0)


def test_a_write_to_a_stopped_timer_that_moves_its_pad_is_an_edge(uno):
    """Each write that moves OC2B's pad, with no tick to show the change later.
    Fails if the core looks at its pins only when a timer ticks. A write of
    OCR2B or TCNT2 moves nothing until the next match."""
    foc2b = 1 << 6
    uno.write_data(board.DDRD, 1 << 3)
    uno.write_data(board.EICRA, CHANGE << 2)
    uno.write_data(board.PCMSK2, 1 << 3)
    for what, register, value, moved in (
        ("COM2B gives the pad back to PORTD", board.TCCR2A, 0, True),
        ("FOC2B toggles the pad", board.TCCR2B, foc2b, True),
        ("OCR2B", board.OCR2B, 5, False),
        ("TCNT2", board.TCNT2, 200, False),
    ):
        uno.write_data(board.TCCR2A, 0b11_0000)  # COM2B 3, in normal mode
        uno.write_data(board.TCCR2B, foc2b)      # sets the pad
        uno.write_data(board.TCCR2A, 0b01_0000)  # and a match toggles it
        assert uno.read_data(board.PIND) & 1 << 3, what
        uno.step()
        uno.write_data(board.EIFR, 0b11)
        uno.write_data(board.PCIFR, 0b111)
        uno.step()
        assert flags(uno) == (0, 0), "nothing moved"
        uno.write_data(register, value)
        uno.step()
        assert flags(uno) == ((0b10, 0b100) if moved else (0, 0)), what


def test_an_edge_timer_1_makes_on_its_pad_counts(uno):
    """Pin 9 is PCINT1 and OC1A."""
    uno.write_data(board.DDRB, 1 << 1)
    uno.write_data(board.OCR1A, 99)
    uno.write_data(board.TCCR1A, 0b1000_0001)  # COM1A1, and 8-bit fast PWM
    uno.write_data(board.TCCR1B, 0b1001)       # a count for each instruction
    for _ in range(256 + 10):    # the first period starts low, and has one edge
        uno.step()
    uno.write_data(board.PCMSK0, 1 << 1)
    uno.write_data(board.PCIFR, 1)
    uno.write_data(board.PCICR, 1)
    assert taken(uno, 1024).count(PCINT0) == 4 * 2


def test_a_write_to_a_stopped_timer_1_that_moves_its_pad_is_an_edge(uno):
    """A strobe, and a pad given to its port or taken from it. A new count or
    the other polarity moves nothing until the timer runs."""
    uno.write_data(board.DDRB, 1 << 1)
    uno.write_data(board.PCMSK0, 1 << 1)
    for name, register, value, edge in (
            ("FOC1A", board.TCCR1A + 2, 1 << 7, 0b001),        # high to low
            ("polarity", board.TCCR1A, 0b1100_0000, 0),
            ("TCNT1", board.TCNT1, 200, 0),
            ("COM1A 0", board.TCCR1A, 0, 0b001),
            ("COM1A 2", board.TCCR1A, 0b1000_0000, 0b001)):
        uno.write_data(board.TCCR1A, 0b1100_0000)    # COM1A at 3, in mode 0
        uno.write_data(board.TCCR1A + 2, 1 << 7)     # the strobe puts it high
        uno.write_data(board.TCCR1A, 0 if name == "COM1A 2" else 0b1000_0000)
        uno.step()
        uno.write_data(board.PCIFR, 0b111)
        uno.step()
        assert flags(uno) == (0, 0), "nothing moved"
        uno.write_data(register, value)
        uno.step()
        assert flags(uno) == (0, edge), name


def test_a_mapping_the_core_cannot_honour_is_refused(uno):
    external = dict(flag=board.EIFR, enable=board.EIMSK, bit=0, vector=INT0,
                    pin=board.PIND, pin_bit=2, sense=board.EICRA)
    change = dict(flag=board.PCIFR, enable=board.PCICR, bit=0, vector=PCINT0,
                  pin=board.PINB, mask=board.PCMSK0, last_bit=7)
    # 0x10000 is 0 once ctypes has cut it to 16 bits, and 256 is 0 in 8.
    addresses = (board.DATA_BYTES, 0x10000, -1)
    bits = (8, 256, -1)
    vectors = (board.PROGRAM_WORDS, 1 << 32, -1)
    for call, good, bad in (
        (uno.map_external_interrupt, external,
         dict(flag=addresses, enable=addresses, sense=addresses, bit=(4, *bits),
              pin_bit=bits, vector=vectors,
              pin=(board.PORTD, *addresses))),
        (uno.map_pin_change, change,
         dict(flag=addresses, enable=addresses, mask=addresses, bit=bits,
              last_bit=bits, vector=vectors, pin=(board.PORTB, *addresses))),
    ):
        call(**good)
        for name, values in bad.items():
            for value in values:
                with pytest.raises(abi.AbiError):
                    call(**{**good, name: value})


def test_the_library_itself_refuses_what_is_outside_the_part(uno):
    """`abi.py` refuses these first, so the C ABI is called with no binding."""
    size, words = board.DATA_BYTES, board.PROGRAM_WORDS
    for call, good, bad in (
        (uno._lib.avr_map_external_interrupt,
         (board.EIFR, board.EIMSK, 0, INT0, board.PIND, 2, board.EICRA),
         (size, size, 4, words, size, 8, size)),
        (uno._lib.avr_map_pin_change,
         (board.PCIFR, board.PCICR, 0, PCINT0, board.PINB, board.PCMSK0, 7),
         (size, size, 8, words, size, size, 8)),
    ):
        assert call(uno._handle, *good)
        for i, value in enumerate(bad):
            assert not call(uno._handle, *good[:i], value, *good[i + 1:]), i


def test_mapping_the_timer_again_moves_its_interrupt_and_no_other(uno):
    new = board.TIMER0_OVF_VECTOR + board.VECTOR_WORDS
    pad_a, pad_b = ((board.PORTS[port][0], 1 << bit) for port, bit in
                    (board.HEADER["6"], board.HEADER["5"]))
    uno.map_compare_timer(
        counter=board.TCNT0, control_a=board.TCCR0A, control_b=board.TCCR0B,
        compare_a=board.OCR0A, compare_b=board.OCR0B, flag=board.TIFR0,
        enable=board.TIMSK0, compare_a_vector=board.TIMER0_COMPA_VECTOR,
        compare_b_vector=board.TIMER0_COMPB_VECTOR, overflow_vector=new,
        prescalers=board.TIMER0_PRESCALERS, pad_a=pad_a, pad_b=pad_b)
    uno.write_data(board.TIMSK0, 1 << board.TOIE0)
    uno.write_data(board.TCCR0B, 1)  # a count for each instruction
    assert taken(uno, 270) == [new]
    uno.write_data(board.EICRA, CHANGE)
    uno.write_data(board.EIMSK, 1)
    board.drive_gpio(uno, {D2: True})
    assert taken(uno) == [INT0]


def test_configure_drops_every_interrupt_and_the_timer(cpu):
    board.install(cpu)
    cpu.configure(program_words=1024, data_bytes=0x100)
    # Plain bytes again: a one is stored, where a flag would be cleared and
    # the counter would refuse it.
    for register in (board.EIFR, board.PCIFR, board.TIFR0, board.TCNT0):
        cpu.write_data(register, 1)
        assert cpu.read_data(register) == 1


# --- a compiled sketch ---------------------------------------------------------

INTERRUPTS = pathlib.Path(__file__).parent / "arduino" / "interrupts.cpp"


@pytest.fixture(scope="module")
def interrupts_sketch() -> tuple[bytes, dict[str, int]]:
    return compile_sketch(INTERRUPTS, ("WInterrupts.c",))


def test_attachinterrupt_runs_the_handler_once_for_each_edge_it_asked_for(
        interrupts_sketch):
    image, _ = interrupts_sketch
    eight = board.HEADER["8"]
    idle = {D2: True, D3: True, eight: True}
    with api.load_firmware(BOARD, image, base=0) as session:
        def moves(wired: dict) -> dict[str, int]:
            """Wire the pins so, and count how often each output moves."""
            board.drive_gpio(session.cpu, wired)
            leds = {label: 1 << board.HEADER[label][1] for label in ("11", "12", "13")}
            counts = dict.fromkeys(leds, 0)
            was = session.cpu.read_data(board.PORTB)
            for _ in range(BUDGET):
                session.step()
                now = session.cpu.read_data(board.PORTB)
                for label, bit in leds.items():
                    counts[label] += bool((was ^ now) & bit)
                was = now
            return counts

        none = {"11": 0, "12": 0, "13": 0}
        assert moves(idle) == none, "nothing has moved yet"
        assert moves({**idle, D2: False}) == {**none, "13": 1}, "2 falling"
        assert moves(idle) == none, "2 rising, and it asked for FALLING"
        assert moves({**idle, D2: False}) == {**none, "13": 1}, "2 falling again"
        assert moves({**idle, D2: False, D3: False}) == {**none, "12": 1}, "3 falling"
        assert moves({**idle, D2: False}) == {**none, "12": 1}, "3 rising"
        assert moves({**idle, D2: False, eight: False}) == {**none, "11": 1}, (
            "8, whose handler is a pin change ISR")
