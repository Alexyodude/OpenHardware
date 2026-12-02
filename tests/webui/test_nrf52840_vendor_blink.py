# OpenHardware - the nRF52840 registers a vendor Arduino image reaches on its
# way to its first LED toggle, past the ones premain.bin touches (OH-279).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# Seeed's Arduino core runs Nordic's `SystemInit`, then starts FreeRTOS, and
# its loop task brings up TinyUSB before `setup()`. With no cable attached
# that path reaches:
#
# - FICR 0x130 and 0x134, which every errata check in `SystemInit` reads
#   first (Nordic MDK `nrf52_erratas.h`, Seeed core 667f05f);
# - POWER's USBREGSTATUS, DCDCEN, DCDCEN0 and the INTENSET/INTENCLR pair,
#   through TinyUSB's `usb_hardware_init` and nrfx_power
#   (adafruit/Adafruit_TinyUSB_Arduino e58ed11, `Adafruit_TinyUSB_nrf.cpp`).
#   USBD itself is touched only once VBUS is seen.
#
# **Every address and value below is written out here.** The POWER offsets
# are the nRF52840 PS v1.7 section 5.3.7's, cross-checked against
# `NRF_POWER_Type` in the MDK's nrf52840.h. None is read from
# `webui/boards/nrf52840.py`, so a wrong offset there fails here.
#
# Nothing here ran on silicon, and none of it claims a vendor image runs:
# OH-279's ticket lists what that still needs.

import pytest

from core.cortexm0 import abi
from webui.boards import nrf52840

# PS v1.7 section 5.3.7, POWER at 0x40000000 (the same base as CLOCK).
INTENSET = 0x4000_0304
INTENCLR = 0x4000_0308
USBREGSTATUS = 0x4000_0438
DCDCEN = 0x4000_0578
DCDCEN0 = 0x4000_0580

# INTENSET bits. POWER's: USBDETECTED 7, USBREMOVED 8, USBPWRRDY 9, the mask
# nrfx_power's usbevt_enable and usbevt_uninit write. CLOCK's: HFCLKSTARTED 0.
USB_EVENTS = (1 << 7) | (1 << 8) | (1 << 9)
HFCLKSTARTED = 1 << 0

# FICR words the errata checks read. Not in the PS; see the module.
ERRATA_PART = 0x1000_0130
ERRATA_REVISION = 0x1000_0134


def chip() -> abi.Cpu:
    """A bare core with the board installed and nothing loaded."""
    cpu = abi.Cpu()
    nrf52840.install(cpu)
    return cpu


# --- POWER, as TinyUSB reaches it with no cable -----------------------------


def test_with_no_cable_usbregstatus_reads_zero_and_takes_no_write():
    """USBREGSTATUS is read-only: VBUSDETECT is bit 0 and OUTPUTRDY bit 1.
    Nothing is plugged into this board, so both read 0, and TinyUSB's
    `usb_hardware_init` then leaves USBD alone."""
    with chip() as cpu:
        assert cpu.read_word(USBREGSTATUS) == 0
        cpu.write_word(USBREGSTATUS, 0b11)
        assert cpu.read_word(USBREGSTATUS) == 0, "USBREGSTATUS took a write"


def test_the_dcdc_enables_reset_to_zero_and_read_back():
    """DCDCEN and DCDCEN0 are RW and reset to 0. `nrfx_power_init` writes
    both."""
    with chip() as cpu:
        for address in (DCDCEN, DCDCEN0):
            assert cpu.read_word(address) == 0, hex(address)
            cpu.write_word(address, 1)
            assert cpu.read_word(address) == 1, hex(address)
            cpu.write_word(address, 0)
            assert cpu.read_word(address) == 0, hex(address)


def test_intenset_and_intenclr_are_one_mask_shared_with_clock():
    """Writing 1 to an INTENSET bit enables that interrupt and writing 1 to
    the same INTENCLR bit disables it; a 0 does nothing; both read the
    current mask. CLOCK and POWER share the register, so clearing POWER's
    USB bits leaves CLOCK's HFCLKSTARTED bit as it was."""
    with chip() as cpu:
        assert cpu.read_word(INTENSET) == 0
        assert cpu.read_word(INTENCLR) == 0
        cpu.write_word(INTENSET, USB_EVENTS)
        assert cpu.read_word(INTENSET) == USB_EVENTS
        assert cpu.read_word(INTENCLR) == USB_EVENTS
        cpu.write_word(INTENSET, HFCLKSTARTED)
        assert cpu.read_word(INTENSET) == USB_EVENTS | HFCLKSTARTED, "a set cleared"
        cpu.write_word(INTENCLR, 0)
        assert cpu.read_word(INTENSET) == USB_EVENTS | HFCLKSTARTED, "a 0 cleared"
        cpu.write_word(INTENCLR, USB_EVENTS)
        assert cpu.read_word(INTENSET) == HFCLKSTARTED
        assert cpu.read_word(INTENCLR) == HFCLKSTARTED


# --- the errata part-ID words -----------------------------------------------


def test_the_errata_checks_read_an_nrf52840_at_revision_3():
    """Every check in the MDK's nrf52_erratas.h reads FICR 0x130 and 0x134
    unless 0x130 is erased. 0x08 is the nRF52840's part code there, and
    0x03 is the revision the module chose and says why. Both are FICR, so
    read-only."""
    with chip() as cpu:
        assert cpu.read_word(ERRATA_PART) == 0x08
        assert cpu.read_word(ERRATA_REVISION) == 0x03
        cpu.write_word(ERRATA_PART, 0xFFFF_FFFF)
        assert cpu.read_word(ERRATA_PART) == 0x08, "FICR took a write"


def test_what_the_errata_path_does_not_reach_still_faults_by_address():
    """0xF0000FE0 and 0xF0000FE8 are the ROM-table words the MDK reads only
    when FICR 0x130 is erased, which it is not here. 0x10000404 is FICR
    TEMP.A0, the first word errata 66's workaround reads at this revision;
    its calibration values are not modelled yet. Each faults at its own
    address rather than reading a made-up value."""
    with chip() as cpu:
        for address in (0xF000_0FE0, 0xF000_0FE8, 0x1000_0404):
            with pytest.raises(abi.MemoryFault) as caught:
                cpu.read_word(address)
            assert f"{address:08x}" in str(caught.value), caught.value
