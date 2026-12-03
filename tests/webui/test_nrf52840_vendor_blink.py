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
# - FICR's TEMP calibration words and TEMP's coefficient registers, which
#   errata 66's workaround in `SystemInit` copies one into the other;
# - POWER's USBREGSTATUS, DCDCEN, DCDCEN0 and the INTENSET/INTENCLR pair,
#   through TinyUSB's `usb_hardware_init` and nrfx_power
#   (adafruit/Adafruit_TinyUSB_Arduino e58ed11, `Adafruit_TinyUSB_nrf.cpp`).
#   USBD itself is touched only once VBUS is seen.
#
# **Every address and value below is written out here.** The POWER offsets
# are the nRF52840 PS v1.7 section 5.3.7's, cross-checked against
# `NRF_POWER_Type` in the MDK's nrf52840.h. The TEMP words are the PS's FICR
# TEMP and TEMP register tables as Nordic's own `nrf52840.svd` (MDK, Seeed
# core 667f05f) gives them. None is read from `webui/boards/nrf52840.py`, so
# a wrong offset there fails here.
#
# Nothing here ran on silicon, and none of it claims a vendor image runs:
# OH-279's ticket lists what that still needs.

import pytest

from core.cortexm0 import abi
from tests.webui.test_nrf52840_peripherals import chip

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

# FICR TEMP, 17 words from 0x10000404: A0-A5, B0-B5, T0-T4, read-only, each
# at the reset value the svd prints. TEMP, at 0x4000C000: the same 17 in the
# same order, RW, A0-A5 from 0x520, B0-B5 from 0x540, T0-T4 from 0x560. Each
# coefficient is a field of the word: A 12 bits, B 14 bits, T 8 bits.
FICR_TEMP = dict(zip(range(0x1000_0404, 0x1000_0448, 4), (
    0xFFFFF320, 0xFFFFF343, 0xFFFFF35D, 0xFFFFF400, 0xFFFFF452, 0xFFFFF37B,
    0xFFFF3FCC, 0xFFFF3F98, 0xFFFF3F98, 0xFFFF0012, 0xFFFF004D, 0xFFFF3E10,
    0xFFFFFFE2, 0xFFFFFF00, 0xFFFFFF14, 0xFFFFFF19, 0xFFFFFF50,
)))
TEMP_COEFFICIENTS = (
    [(0x4000_C520 + 4 * n, 0xFFF) for n in range(6)]
    + [(0x4000_C540 + 4 * n, 0x3FFF) for n in range(6)]
    + [(0x4000_C560 + 4 * n, 0xFF) for n in range(5)]
)
TEMP_RESET = (
    0x326, 0x348, 0x3AA, 0x40E, 0x4BD, 0x5A3,
    0x3FEF, 0x3FBE, 0x3FBE, 0x012, 0x124, 0x27C,
    0xE2, 0x00, 0x19, 0x3C, 0x50,
)
assert len(FICR_TEMP) == len(TEMP_COEFFICIENTS) == len(TEMP_RESET) == 17

# TEMP's measurement: TEMP.TEMP and EVENTS_DATARDY. Not on the errata path.
TEMP_TEMP = 0x4000_C508
TEMP_EVENTS_DATARDY = 0x4000_C100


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


# --- errata 66: FICR TEMP into TEMP -----------------------------------------


def test_ficr_temp_reads_its_calibration_words_and_takes_no_write():
    """Errata 66's workaround reads all 17. They are FICR, so read-only,
    and each reads the value the svd prints for it."""
    with chip() as cpu:
        for address, value in FICR_TEMP.items():
            assert cpu.read_word(address) == value, hex(address)
            cpu.write_word(address, 0)
            assert cpu.read_word(address) == value, f"{address:#x} took a write"


def test_the_temp_coefficients_reset_to_their_printed_values():
    """Before the workaround runs, each TEMP coefficient reads its reset
    value: the linearity errata 66 replaces."""
    with chip() as cpu:
        for (address, field), value in zip(TEMP_COEFFICIENTS, TEMP_RESET):
            assert cpu.read_word(address) & field == value, hex(address)


def test_errata_66_copies_each_ficr_word_into_its_temp_coefficient():
    """What `SystemInit` does at this revision: `NRF_TEMP->A0 =
    NRF_FICR->TEMP.A0` and so on through T4. Afterwards each coefficient's
    field holds the calibration value. Only the field is asserted: the part
    keeps those bits alone, and the module says what it keeps above them."""
    with chip() as cpu:
        for (address, field), ficr in zip(TEMP_COEFFICIENTS, FICR_TEMP):
            cpu.write_word(address, cpu.read_word(ficr))
        for (address, field), value in zip(TEMP_COEFFICIENTS, FICR_TEMP.values()):
            assert cpu.read_word(address) & field == value & field, hex(address)


def test_what_the_errata_path_does_not_reach_still_faults_by_address():
    """0xF0000FE0 and 0xF0000FE8 are the ROM-table words the MDK reads only
    when FICR 0x130 is erased, which it is not here. TEMP.TEMP and
    EVENTS_DATARDY are TEMP's measurement, which nothing on the way to
    `setup()` starts and which depends on a die temperature this model does
    not keep. Each faults at its own address rather than reading a made-up
    value."""
    with chip() as cpu:
        for address in (0xF000_0FE0, 0xF000_0FE8, TEMP_TEMP, TEMP_EVENTS_DATARDY):
            with pytest.raises(abi.MemoryFault) as caught:
                cpu.read_word(address)
            assert f"{address:08x}" in str(caught.value), caught.value
