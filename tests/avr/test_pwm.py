# OpenHardware — the duty of the Uno's two timer 0 pads (OH-437).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `pin_duties` reads what the registers ask for and nothing here counts it out,
# so the first tests write the registers and the last runs a compiled sketch.

import importlib.util
import pathlib

import pytest

from webui import api
from webui.boards import atmega328p as uno

HERE = pathlib.Path(__file__).resolve().parent

#: What Arduino's `init()` leaves in TCCR0A and TCCR0B: fast PWM, clock / 64.
FAST, CLOCK_64 = 0b11, 0b011
PHASE_CORRECT = 0b01

#: COM0A1:0 in TCCR0A, for a pad cleared on the match and for one set on it.
CLEAR_A, SET_A = 0b10 << 6, 0b11 << 6


@pytest.fixture
def cpu():
    abi = pytest.importorskip("core.avr.abi")
    with abi.Cpu() as cpu:
        uno.install(cpu)
        yield cpu


def write_pwm(cpu, *, control=CLEAR_A | FAST, clock=CLOCK_64, a=128, b=0,
              ddrd=0b0110_0000, prr=0, gtccr=0) -> None:
    """The registers `analogWrite(6, 128)` leaves, with any of them changed."""
    for address, value in ((uno.TCCR0A, control), (uno.TCCR0B, clock),
                           (uno.OCR0A, a), (uno.OCR0B, b), (uno.DDRD, ddrd),
                           (uno.PRR, prr), (uno.GTCCR, gtccr)):
        cpu.write_data(address, value)


def test_analogwrite_6_128_is_129_of_256(cpu):
    write_pwm(cpu)
    assert uno.pin_duties(cpu) == {"6": (129, 256)}
    assert uno.pin_states(cpu)["6"] == "unknown", "a duty is not a level"


def test_each_mode_at_both_ends_of_the_compare_register(cpu):
    """Table 14-3's two outputs in each of the two modes that count to 0xFF."""
    for control, compare, duty in (
        (CLEAR_A | FAST, 0, (1, 256)),
        (CLEAR_A | FAST, 255, (256, 256)),
        (SET_A | FAST, 0, (255, 256)),
        (SET_A | FAST, 255, (0, 256)),
        (CLEAR_A | PHASE_CORRECT, 0, (0, 255)),
        (CLEAR_A | PHASE_CORRECT, 255, (255, 255)),
        (SET_A | PHASE_CORRECT, 0, (255, 255)),
        (SET_A | PHASE_CORRECT, 255, (0, 255)),
    ):
        write_pwm(cpu, control=control, a=compare)
        assert uno.pin_duties(cpu) == {"6": duty}, (bin(control), compare)


def test_the_two_pads_read_their_own_registers(cpu):
    write_pwm(cpu, control=CLEAR_A | 0b11 << 4 | FAST, a=63, b=9)
    assert uno.pin_duties(cpu) == {"6": (64, 256), "5": (246, 256)}


def test_a_pad_with_no_pwm_on_it_has_no_duty(cpu):
    held = 1 << 7 | 1 << 0
    for why, registers in {
        "an input": {"ddrd": 0},
        "COM 0, the port's own pad": {"control": FAST},
        "COM 1, not a PWM output": {"control": 0b01 << 6 | FAST},
        "normal mode": {"control": CLEAR_A},
        "CTC": {"control": CLEAR_A | 0b10},
        "phase correct to OCR0A": {"control": CLEAR_A | PHASE_CORRECT,
                                   "clock": 1 << uno.WGM02 | CLOCK_64},
        "fast PWM to OCR0A": {"clock": 1 << uno.WGM02 | CLOCK_64},
        "no clock": {"clock": 0},
        "the T0 pin, falling": {"clock": 6},
        "the T0 pin, rising": {"clock": 7},
        "timer 0 shut down": {"prr": 1 << uno.PRTIM0},
        "the prescaler held in reset": {"gtccr": held},
    }.items():
        write_pwm(cpu, **registers)
        assert uno.pin_duties(cpu) == {}, why


def test_every_running_clock_gives_the_same_duty(cpu):
    for select in range(1, 6):
        write_pwm(cpu, clock=select)
        assert uno.pin_duties(cpu) == {"6": (129, 256)}, select
    for one_bit in (1 << 7, 1 << 0):
        write_pwm(cpu, gtccr=one_bit)
        assert uno.pin_duties(cpu) == {"6": (129, 256)}, (
            "it takes TSM and PSRSYNC together to hold the prescaler"
        )
    write_pwm(cpu, clock=1, gtccr=1 << 7 | 1 << 0)
    assert uno.pin_duties(cpu) == {"6": (129, 256)}, (
        "the undivided clock does not go through the prescaler"
    )


def test_a_compiled_sketch_reports_the_duty_it_asked_for():
    """SKIPPED where no AVR compiler is. The build is `test_arduino_sketch.py`'s,
    loaded by path because `tests/` is not a package."""
    pytest.importorskip("core.avr.abi")
    spec = importlib.util.spec_from_file_location(
        "arduino_sketch_build", HERE / "test_arduino_sketch.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    image, _ = build.compile_sketch(HERE / "arduino" / "pwm6.cpp",
                                    ("wiring_analog.c",))
    with api.load_firmware("Arduino Uno", image, base=0) as session:
        for _ in range(20_000):
            session.step()
        assert uno.pin_duties(session.cpu) == {"6": (129, 256)}
        states = uno.pin_states(session.cpu)
    assert (states["6"], states["7"]) == ("unknown", "high")
