# OpenHardware - the nRF52840's GPIO IN register, read per pin (OH-274).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this file is for
#
# Before OH-274 a read of either port's IN faulted, and PIN_CNF read zero
# after reset where the part reads 0x00000002. The first stopped any image
# that reads a button or reads back a pin it drives; the second told firmware
# every input buffer was connected when the part has them all disconnected.
#
# ## The oracle
#
# The nRF52840 Product Specification v1.7, section 6.9.2, as read: PIN_CNF's
# reset value is 0x00000002; its INPUT field, bit 1, disconnects the input
# buffer when set; PULL, bits 2-3, is 1 for pull-down and 3 for pull-up; and
# IN reads each pin's input buffer, so a disconnected buffer reads 0 whatever
# the pin is doing. Nothing here was measured on silicon
# (`rules/conformance-fixtures.md` section 7).

import pytest

from core.cortexm0 import abi
from webui.boards import nrf52840

PIN_CNF_RESET = 0x0000_0002
CONNECTED_INPUT = 0x0
CONNECTED_OUTPUT = nrf52840.PIN_CNF_DIR
PULL_DOWN = 1 << 2
PULL_UP = 3 << 2

#: One pin on each port, both header pads: D0 is P0.02 and D6 is P1.11.
PINS = (nrf52840.HEADER["D0"], nrf52840.HEADER["D6"])


def chip() -> abi.Cpu:
    """A bare core with the board installed and nothing loaded."""
    cpu = abi.Cpu()
    nrf52840.install(cpu)
    return cpu


def cnf(gpio: int) -> int:
    base, bit = nrf52840.port_of(gpio)
    return base + nrf52840.GPIO_PIN_CNF + 4 * bit


def level(cpu: abi.Cpu, gpio: int) -> int:
    """The pin's bit of its port's IN, read the way firmware reads it."""
    base, bit = nrf52840.port_of(gpio)
    return cpu.read_word(base + nrf52840.GPIO_IN) >> bit & 1


def test_every_pin_cnf_reads_its_reset_value_and_dir_stays_clear():
    """0x00000002 on all 48 pins: an input with its buffer disconnected. The
    field primitive starts a word at zero, so before OH-274 every PIN_CNF
    read 0 -- an input with its buffer connected, which the part is not."""
    with chip() as cpu:
        for base, pins in nrf52840.PORTS.items():
            for pin in range(pins):
                address = base + nrf52840.GPIO_PIN_CNF + 4 * pin
                assert cpu.read_word(address) == PIN_CNF_RESET, hex(address)
            assert cpu.read_word(base + nrf52840.GPIO_DIR) == 0, hex(base)


def test_in_reads_zero_at_reset_whatever_the_pin_is_driven_to():
    """Every buffer is disconnected at reset, so a level held on a pin from
    outside does not reach IN until firmware connects it."""
    with chip() as cpu:
        nrf52840.drive_gpio(cpu, {gpio: True for gpio in PINS})
        for base in nrf52840.PORTS:
            assert cpu.read_word(base + nrf52840.GPIO_IN) == 0, hex(base)


def test_a_connected_output_reads_back_what_it_drives():
    """Firmware that drives a pin and reads it back sees OUT, on both ports."""
    with chip() as cpu:
        for gpio in PINS:
            base, bit = nrf52840.port_of(gpio)
            cpu.write_word(cnf(gpio), CONNECTED_OUTPUT)
            cpu.write_word(base + nrf52840.GPIO_OUTSET, 1 << bit)
            assert level(cpu, gpio) == 1, gpio
            cpu.write_word(base + nrf52840.GPIO_OUTCLR, 1 << bit)
            assert level(cpu, gpio) == 0, gpio


def test_an_output_configured_the_way_nordics_sdk_does_reads_zero():
    """`nrf_gpio_cfg_output` writes DIR = output with INPUT = disconnect, so
    a pin set up by any SDK, Zephyr or Arduino `pinMode(OUTPUT)` drives OUT
    and reads 0 from IN. Reading OUT here instead would be a plausible answer
    the part does not give."""
    with chip() as cpu:
        for gpio in PINS:
            base, bit = nrf52840.port_of(gpio)
            cpu.write_word(cnf(gpio), CONNECTED_OUTPUT | PIN_CNF_RESET)
            cpu.write_word(base + nrf52840.GPIO_OUTSET, 1 << bit)
            assert cpu.read_word(base + nrf52840.GPIO_DIR) >> bit & 1 == 1
            assert level(cpu, gpio) == 0, gpio


def test_a_connected_input_reads_the_level_it_is_driven_to():
    with chip() as cpu:
        for gpio in PINS:
            cpu.write_word(cnf(gpio), CONNECTED_INPUT)
        nrf52840.drive_gpio(cpu, {PINS[0]: True, PINS[1]: False})
        assert (level(cpu, PINS[0]), level(cpu, PINS[1])) == (1, 0)
        nrf52840.drive_gpio(cpu, {PINS[0]: False, PINS[1]: True})
        assert (level(cpu, PINS[0]), level(cpu, PINS[1])) == (0, 1)


def test_an_undriven_input_reads_its_pull():
    """Pull-up reads 1; pull-down and no pull read 0. A level driven from
    outside beats either pull."""
    with chip() as cpu:
        for gpio in PINS:
            cpu.write_word(cnf(gpio), PULL_UP)
            assert level(cpu, gpio) == 1, gpio
            nrf52840.drive_gpio(cpu, {gpio: False})
            assert level(cpu, gpio) == 0, gpio
            nrf52840.drive_gpio(cpu, {})
            cpu.write_word(cnf(gpio), PULL_DOWN)
            assert level(cpu, gpio) == 0, gpio
            cpu.write_word(cnf(gpio), CONNECTED_INPUT)
            assert level(cpu, gpio) == 0, gpio


def test_a_drive_is_a_whole_statement_of_what_is_driven():
    """A pin a later call leaves out is no longer driven, so it falls back to
    its pull -- including a pin on the other port."""
    with chip() as cpu:
        for gpio in PINS:
            cpu.write_word(cnf(gpio), PULL_UP)
        nrf52840.drive_gpio(cpu, {gpio: False for gpio in PINS})
        assert [level(cpu, gpio) for gpio in PINS] == [0, 0]
        nrf52840.drive_gpio(cpu, {PINS[0]: False})
        assert [level(cpu, gpio) for gpio in PINS] == [0, 1]


def test_driving_a_pin_the_part_does_not_have_is_refused():
    """P1 stops at P1.15. A pin past it is a typo, and is refused by name
    rather than wrapped onto another pin or dropped."""
    with chip() as cpu:
        with pytest.raises(ValueError, match="48"):
            nrf52840.drive_gpio(cpu, {48: True})


def test_in_is_read_only():
    """The PS gives IN as read-only: a store to it changes nothing."""
    with chip() as cpu:
        gpio = PINS[0]
        base, _ = nrf52840.port_of(gpio)
        cpu.write_word(cnf(gpio), PULL_UP)
        before = cpu.read_word(base + nrf52840.GPIO_IN)
        cpu.write_word(base + nrf52840.GPIO_IN, 0)
        assert cpu.read_word(base + nrf52840.GPIO_IN) == before
