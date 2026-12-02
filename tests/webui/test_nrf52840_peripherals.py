# OpenHardware - the nRF52840 peripherals a vendor image reaches before main.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `test_nrf52840_board.py` runs a bare-metal blink that touches only GPIO.
# This file runs `nrf52840/premain.bin`, which first makes the accesses that
# Nordic's `SystemInit` and Seeed's `init()` make to CLOCK, POWER, NVMC, FICR
# and UICR, waits for both clocks the way a clock driver does, and then
# lights LED_RED (OH-273).
#
# **Every address and value below is written out from the nRF52840 Product
# Specification v1.7.** None is read from `webui/boards/nrf52840.py`, so a
# wrong offset in that module fails here and does not just repeat itself.
#
# Every oracle is the PS as read, as `rules/conformance-fixtures.md` section 7
# allows. Nothing here ran on silicon. The test does not claim that a
# vendor-built image runs; the ticket that took over OH-273's Done-when lists
# what that still needs.

import pathlib
import subprocess
import tempfile

import pytest

from core.cortexm0 import abi
from tests.webui.test_nrf52840_board import BOARDS, FLAGS, SCRIPT, compiler
from webui import api
from webui.boards import nrf52840

HERE = pathlib.Path(__file__).resolve().parent
IMAGE = HERE / "nrf52840" / "premain.bin"
SOURCE = HERE / "nrf52840" / "premain.c"

#: The image runs straight through except for its waits, which on this model
#: end after one pass each. It runs about 70 instructions, so this budget is
#: slack and says nothing about timing.
BUDGET = 400

# PS v1.7 section 5.4.3, CLOCK at 0x40000000.
TASKS_HFCLKSTART = 0x4000_0000
TASKS_LFCLKSTART = 0x4000_0008
EVENTS_HFCLKSTARTED = 0x4000_0100
EVENTS_LFCLKSTARTED = 0x4000_0104
EVENTS_DONE = 0x4000_010C
EVENTS_CTTO = 0x4000_0110
HFCLKSTAT = 0x4000_040C
LFCLKSRC = 0x4000_0518
CTIV = 0x4000_0538
# PS v1.7 section 5.3.7.11. POWER shares CLOCK's base address.
RESETREAS = 0x4000_0400
# PS v1.7 section 4.3.9, NVMC at 0x4001E000.
NVMC_READY = 0x4001_E400
NVMC_READYNEXT = 0x4001_E408
NVMC_CONFIG = 0x4001_E504
# PS v1.7 section 4.4.1, FICR at 0x10000000.
FICR_CODEPAGESIZE = 0x1000_0010
FICR_CODESIZE = 0x1000_0014
FICR_DEVICEID0 = 0x1000_0060
FICR_INFO_PART = 0x1000_0100
# PS v1.7 section 4.5.1, UICR at 0x10001000: PSELRESET[0..1], APPROTECT,
# NFCPINS, DEBUGCTRL, REGOUT0.
UICR_CONFIG_WORDS = (0x1000_1200, 0x1000_1204, 0x1000_1208, 0x1000_120C,
                     0x1000_1210, 0x1000_1304)


def chip() -> abi.Cpu:
    """A bare core with the board installed and nothing loaded."""
    cpu = abi.Cpu()
    nrf52840.install(cpu)
    return cpu


# --- the headline -----------------------------------------------------------


def test_an_image_that_starts_the_clocks_before_main_lights_its_led():
    """The evidence for OH-273.

    LED_RED reads `input` until the image reaches `main`. Its PIN_CNF write
    then makes the pin an output, which reads `low` because OUT resets to
    zero. OUTSET makes it `high`, and OUTCLR lights it. Before this ticket
    the image's first instruction to touch CLOCK raised MemoryFault at
    0x4000010c. With a TASKS write that did not raise its event, the image
    would have stalled at the HFCLKSTARTED poll and LED_RED would never
    have moved.
    """
    for board in BOARDS:
        with api.load_firmware(board, IMAGE.read_bytes(), base=nrf52840.FLASH) as session:
            seen = []
            for _ in range(BUDGET):
                session.step()
                view = api.pin_view(session.runtime, session.cpu, board)
                state = next(p["state"] for p in view["pads"] if p["label"] == "LED_RED")
                if not seen or state != seen[-1]:
                    seen.append(state)
            assert seen == ["input", "low", "high", "low"], (board, seen)
            assert session.status == "running", (board, session.detail)
            # Both waits ended because their events were raised, not because
            # the image skipped them.
            assert session.cpu.read_word(EVENTS_HFCLKSTARTED) == 1
            assert session.cpu.read_word(EVENTS_LFCLKSTARTED) == 1


def test_the_committed_premain_matches_its_source():
    """Skipped where no toolchain exists, like the other compiled fixtures.
    The image links with `blink.ld` because the two images share a memory
    layout."""
    tools = compiler()
    if tools is None:
        pytest.skip("no arm-none-eabi toolchain on PATH or in ~/.platformio")
    gcc, objcopy = tools
    with tempfile.TemporaryDirectory() as work:
        elf, rebuilt = pathlib.Path(work) / "premain.elf", pathlib.Path(work) / "premain.bin"
        subprocess.run([str(gcc), *FLAGS, "-T", str(SCRIPT), "-o", str(elf), str(SOURCE)],
                       check=True, capture_output=True)
        subprocess.run([str(objcopy), "-O", "binary", str(elf), str(rebuilt)],
                       check=True, capture_output=True)
        assert rebuilt.read_bytes() == IMAGE.read_bytes()


# --- CLOCK, PS v1.7 section 5.4 ----------------------------------------------


def test_a_clock_task_raises_its_event_and_reads_as_zero():
    """Section 5.4.3: TASKS_* registers are write-only "Trigger 1".
    EVENTS_HFCLKSTARTED and EVENTS_LFCLKSTARTED are RW, reset to 0, and
    firmware clears each by writing 0."""
    with chip() as cpu:
        for task, event in ((TASKS_HFCLKSTART, EVENTS_HFCLKSTARTED),
                            (TASKS_LFCLKSTART, EVENTS_LFCLKSTARTED)):
            assert cpu.read_word(event) == 0
            cpu.write_word(task, 0)
            assert cpu.read_word(event) == 0, "a zero written to a task triggered it"
            cpu.write_word(task, 1)
            assert cpu.read_word(event) == 1
            assert cpu.read_word(task) == 0, "a task register read back"
            cpu.write_word(event, 0)
            assert cpu.read_word(event) == 0


def test_the_clock_registers_start_up_code_writes_read_back():
    """Errata 36's workaround in `SystemInit` clears EVENTS_DONE,
    EVENTS_CTTO and CTIV, and Seeed's `init()` writes LFCLKSRC. Section 5.4.3
    gives all four as RW with reset value 0."""
    with chip() as cpu:
        for address, value in ((EVENTS_DONE, 1), (EVENTS_CTTO, 1), (CTIV, 0x7F),
                               (LFCLKSRC, 0x0003_0001)):
            assert cpu.read_word(address) == 0, hex(address)
            cpu.write_word(address, value)
            assert cpu.read_word(address) == value, hex(address)


# --- POWER, NVMC, FICR, UICR ------------------------------------------------


def test_resetreas_reads_a_power_on_reset_and_a_write_cannot_set_it():
    """Section 5.3.7.11: RESETREAS resets to 0, which means "reset from the
    on-chip reset generator", a power-on reset. Its fields are cleared by
    writing 1. This model has no other reset source, so no write can make
    a field read 1."""
    with chip() as cpu:
        assert cpu.read_word(RESETREAS) == 0
        cpu.write_word(RESETREAS, 0x000F_000F)
        assert cpu.read_word(RESETREAS) == 0


def test_the_nvmc_is_ready_and_config_reads_back():
    """Section 4.3.9: READY and READYNEXT are read-only, reset 1. Nothing here
    makes the NVMC busy, so they stay 1. CONFIG is RW, reset 0 (Ren)."""
    with chip() as cpu:
        assert cpu.read_word(NVMC_READY) == 1
        assert cpu.read_word(NVMC_READYNEXT) == 1
        assert cpu.read_word(NVMC_CONFIG) == 0
        cpu.write_word(NVMC_CONFIG, 1)
        assert cpu.read_word(NVMC_CONFIG) == 1
        cpu.write_word(NVMC_READY, 0)
        assert cpu.read_word(NVMC_READY) == 1, "READY is read-only"


def test_ficr_answers_the_part_and_its_flash_geometry():
    """Section 4.4.1.8 gives INFO.PART's reset value as 0x00052840. CODEPAGESIZE
    and CODESIZE are factory values the register table prints as 0xFFFFFFFF.
    Section 4.2.2 gives them: "256 pages of 4 kB each". FICR is read-only."""
    with chip() as cpu:
        assert cpu.read_word(FICR_INFO_PART) == 0x52840
        assert cpu.read_word(FICR_CODEPAGESIZE) == 4096
        assert cpu.read_word(FICR_CODESIZE) == 256
        cpu.write_word(FICR_INFO_PART, 0)
        assert cpu.read_word(FICR_INFO_PART) == 0x52840, "FICR took a write"


def test_the_uicr_configuration_words_read_erased():
    """Section 4.5.1: each configuration word resets to 0xFFFFFFFF, the value
    of erased flash. Section 4.3.4 says the same: "After erasing UICR, all
    bits in UICR are set to 1". No bootloader in this model wrote to UICR."""
    with chip() as cpu:
        for address in UICR_CONFIG_WORDS:
            assert cpu.read_word(address) == 0xFFFF_FFFF, hex(address)


def test_what_is_not_modelled_still_faults_by_address():
    """HFCLKSTAT's STATE would depend on clock timing this model does not
    keep. DEVICEID is different on every chip. 0xF0000FE0 is the part-ID
    word the errata checks fall back to when FICR 0x130 is erased; it is
    not in the PS, and 0x130 is not erased here (OH-279). Each of the three
    raises MemoryFault at its own address. A made-up value would be read
    without complaint."""
    with chip() as cpu:
        for address in (HFCLKSTAT, FICR_DEVICEID0, 0xF000_0FE0):
            with pytest.raises(abi.MemoryFault) as caught:
                cpu.read_word(address)
            assert f"{address:08x}" in str(caught.value), caught.value
