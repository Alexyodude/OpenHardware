# OpenHardware — how a sketch starts on an Uno, after Optiboot has run.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# OH-452. Optiboot clears MCUSR and stops the watchdog before it jumps to the
# sketch, so a sketch the watchdog restarts finds both at zero. The bare chip's
# answer, WDRF set and the watchdog running, is `test_watchdog.py`'s.
#
# The last test runs Optiboot itself. It is GPL, so its image is read from an
# installed Arduino core and never committed.

import pytest

from core.avr import abi
from webui import firmware
from webui.boards import atmega328p as board

from tests.avr.test_arduino_sketch import toolchain
from tests.avr.test_watchdog import (
    NOP, RETI, RJMP_SELF, SREG, SREG_I, WDE, WDIE, WDRF, arm, map_dog, step,
    steps_to_restart,
)

TIMEOUT = board.WATCHDOG_INSTRUCTIONS
SPL = 0x5D


def install(cpu):
    """The Uno, with a program of a NOP at word 0 and then `rjmp .-2`."""
    board.install(cpu)
    cpu.write_program(0, NOP)
    cpu.write_program(1, RJMP_SELF)
    return cpu


@pytest.fixture
def uno(cpu):
    return install(cpu)


def assert_stopped(cpu) -> None:
    assert cpu.read_data(board.MCUSR) == 0
    assert cpu.read_data(board.WDTCSR) == 0


def test_a_restart_leaves_mcusr_clear_and_the_watchdog_stopped(uno):
    arm(uno, WDE)
    assert steps_to_restart(uno, TIMEOUT) == TIMEOUT
    assert_stopped(uno)
    uno.step()
    for _ in range(2 * TIMEOUT + 10):
        uno.step()
        assert uno.pc == 1, "restarted again"


def test_the_sketch_can_arm_the_watchdog_again(uno):
    for _ in range(2):
        arm(uno, WDE)
        assert uno.read_data(board.WDTCSR) == WDE
        assert steps_to_restart(uno, TIMEOUT) == TIMEOUT
        assert_stopped(uno)


def test_the_interrupt_still_comes_before_the_restart(uno):
    uno.write_program(board.WDT_VECTOR, RETI)
    uno.write_data(SREG, SREG_I)
    arm(uno, WDE | WDIE)
    step(uno, TIMEOUT + 1)
    assert uno.pc == board.WDT_VECTOR
    assert uno.read_data(board.WDTCSR) == WDE
    assert steps_to_restart(uno, TIMEOUT) == TIMEOUT - 1
    assert_stopped(uno)


def test_optiboot_itself_leaves_the_same_registers(uno):
    """Its own image, run over a bare chip's restart, against `install`'s."""
    _, framework = toolchain()
    path = framework / "bootloaders" / "optiboot" / "optiboot_atmega328.hex"
    if not path.is_file():
        pytest.skip(f"no Optiboot image at {path}")

    arm(uno, WDE)
    steps_to_restart(uno, TIMEOUT)
    for n in range(32):
        uno.set_reg(n, 0xA5)

    with abi.Cpu() as chip:
        install(chip)
        map_dog(chip)   # without `bootloader_clears`
        for segment in firmware.parse_hex(path.read_text()).segments:
            for at in range(0, len(segment.data), 2):
                chip.write_program(
                    (segment.address + at) // 2,
                    int.from_bytes(segment.data[at:at + 2], "little"))
        arm(chip, WDE)
        steps_to_restart(chip, TIMEOUT)
        assert chip.read_data(board.MCUSR) == WDRF
        for n in range(32):
            chip.set_reg(n, 0xA5)
        chip.pc = 0x3F00   # where high fuse 0xDE sends a reset
        steps_to_restart(chip, 100)

        differ = {at: chip.read_data(at) for at in range(chip.data_bytes)
                  if chip.read_data(at) != uno.read_data(at)}
        # What `atmega328p.py` says is left out. No register holds WDRF.
        for at in range(0x08FC, 0x0900):   # its stack, under a zeroed SRAM
            assert differ.pop(at) != 0
        assert differ == {1: 0, 24: 0, 25: 0x18, 30: 0, 31: 0,
                          SPL: 0xFD, SREG: 0x02}
