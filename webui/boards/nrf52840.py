#!/usr/bin/env python3
# OpenHardware - the nRF52840 as a set of registers over the Cortex-M core.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Describe an nRF52840 to a `core.cortexm0` CPU running the Armv7E-M profile.

The first board on the Cortex-M4 interpreter (OH-64), and the board OH-50 left
out on purpose: until the interpreter existed, writing this file would have
made two boards report runnable while an image on either stopped at its first
wide instruction. It lands with the interpreter and not before it.

**The core is `cortexm0` and the profile is what makes it an M4.** There is
one Cortex-M core in this repository with two profiles, Armv6-M and Armv7E-M,
because the M4's instruction set is a superset of the M0+'s and two copies of
every narrow encoding would be two things to keep right. `install` selects the
profile, so the board -- not the loader -- decides which architecture a part
is, the same way `rp2350.py` decides which RISC-V extensions it has.

## Where these numbers come from

The nRF52840 Product Specification v1.7 (Nordic Semiconductor), for the memory
map and the GPIO register table in section 6.9.2; Zephyr's board files and
Seeed's Arduino variant for which pins the board wires to what. Both packages
are fetched by `tools/import_pindefs.py` and cited by revision in the
generated block below.

## What is modelled, and what is not

Flash, RAM and both GPIO ports, plus the registers a vendor image reaches
before `main` (OH-273):

- CLOCK's start tasks and their events, and the CLOCK registers that
  errata 36's workaround and Seeed's `init()` write;
- POWER's RESETREAS, and the USB supply, DC/DC and interrupt-enable
  registers TinyUSB reaches with no cable attached (OH-279);
- the NVMC's READY and CONFIG registers;
- the FICR words that describe the part and its flash, the two the
  errata checks read, and the TEMP calibration words errata 66 reads;
- TEMP's coefficient registers, which errata 66's workaround writes;
- the UICR configuration words.

`install_clock`, `install_nvm` and `install_temp` list each one with its
PS section.
`tests/webui/nrf52840/premain.bin` makes those accesses and then lights an LED.

**Nothing else is modelled**: no RADIO, no UARTE, no RTC, no TIMER, no USBD,
no temperature measurement, and no clock status registers. An image that
touches any of them faults at a named address. It does not get a zero that
it then acts on, and this repository ranks that loud stop above a plausible
wrong value. A vendor
Arduino image still stops before its first LED toggle: its FreeRTOS tick
needs RTC1, and its scheduler the process stack. With no cable its USB
stack reaches no USBD register. OH-279 lists the rest.
"""

from __future__ import annotations

import typing

from core.cortexm0 import abi

#: Code flash: 1 MB at zero, PS v1.7 section 4.2 (memory map, `Flash`). The
#: vector table is read from here at reset, as on the SAMD21 and unlike the
#: RP2040, so there is no boot ROM to stand in for.
FLASH = 0x00000000
FLASH_SIZE = 1024 * 1024

#: What an erased NOR cell reads, as `samd21.py` argues at its own constant:
#: an image shorter than flash is followed by erased flash, not by zeros, and
#: zero is `movs r0, r0` -- a jump past the end of an image would run rather
#: than fault.
FLASH_ERASED = 0xFF

#: Data RAM: 256 KB at 0x20000000, PS v1.7 section 4.2 (`Data RAM`). The part
#: also maps the same RAM at 0x00800000 as `Code RAM` for execution over the
#: I-bus; that alias is not modelled, because no image here executes from it
#: and a second window onto one store is a second thing to get right.
SRAM = 0x20000000
SRAM_SIZE = 256 * 1024

#: Where `core.cortexm0.machine` looks for a vector table: flash is at zero
#: and there is no bootloader in this model, so the image's own table is the
#: one the core reads at reset. A vendor image built for Seeed's UF2
#: bootloader is linked at 0x27000 instead and would need that offset here,
#: which is a claim nothing has tested yet and so is not made.
VECTOR_TABLE_OFFSETS: tuple[int, ...] = (0,)

#: The two GPIO ports, PS v1.7 section 6.9.2's instance table: `P0` at
#: 0x50000000 with 32 pins and `P1` at 0x50000300 with 16. On a XIAO, D6 to
#: D10 are on P1, so a board that modelled P0 alone would answer for half
#: its header.
P0 = 0x50000000
P1 = 0x50000300
PORTS: dict[int, int] = {P0: 32, P1: 16}

#: Register offsets within a port, PS v1.7 section 6.9.2's register table.
GPIO_OUT = 0x504
GPIO_OUTSET = 0x508
GPIO_OUTCLR = 0x50C
GPIO_IN = 0x510
GPIO_DIR = 0x514
GPIO_DIRSET = 0x518
GPIO_DIRCLR = 0x51C
GPIO_PIN_CNF = 0x700

#: `PIN_CNF[n].DIR`, bit 0. The PS says of `DIR` that its field for pin n is
#: "the same" as `PIN_CNF[n].DIR` -- one bit with two addresses -- which is
#: what `install_port` hands to `map_field`.
PIN_CNF_DIR = 1 << 0

#: `PIN_CNF[n]`'s reset value, PS v1.7 section 6.9.2: an input with its
#: buffer disconnected (`INPUT`, bit 1, set) and no pull.
PIN_CNF_RESET = 0x0000_0002

#: `PIN_CNF[n].INPUT`, bit 1: set disconnects the input buffer, so the pin's
#: bit of IN reads 0. Clear is "connect".
PIN_CNF_INPUT = 1 << 1

#: `PIN_CNF[n].PULL`, bits 2-3: 0 none, 1 pull-down, 3 pull-up.
PIN_CNF_PULL = 0b11 << 2
PIN_CNF_PULLUP = 3 << 2

# --- BEGIN HEADER: generated by `python tools/import_pindefs.py --write-headers`; do not edit by hand ---
#: Header label -> GPIO number: the pin `pin_states` reads a level
#: through and `PIN_NAMES` spells. Read out of the board-support
#: packages, never typed here:
#:     zephyr boards/seeed/xiao_ble/seeed_xiao_connector.dtsi @ 0a2e408
#:     seeed-nrf52 variants/Seeed_XIAO_nRF52840/variant.h, variants/Seeed_XIAO_nRF52840/variant.cpp @ 667f05f
#: for XIAO-nRF52840-DIP, XIAO-nRF52840-SMD. A row is here only where every
#: package that defines it names the same pin; a row only one package
#: defines is that package's.
#: `NFC1`, `NFC2` are pads of XIAO-nRF52840-SMD alone; no other file here
#: has a pad for them.
#: `LED_RED`, `LED_GREEN`, `LED_BLUE` have no pad: they are the board's own
#: LED, which the Arduino variant above defines and the header does not
#: carry.
#: `tests/rules/test_import_pindefs.py` holds this block equal to what the
#: generator emits from the fetched packages.
HEADER: dict[str, int] = {
    "D0": 2,
    "D1": 3,
    "D2": 28,
    "D3": 29,
    "D4": 4,
    "D5": 5,
    "D6": 43,
    "D7": 44,
    "D8": 45,
    "D9": 46,
    "D10": 47,
    "LED_RED": 26,
    "LED_GREEN": 30,
    "LED_BLUE": 6,
    "NFC1": 9,
    "NFC2": 10,
}
# --- END HEADER ---

#: The board's RGB LED: label -> GPIO number, all three on P0.
#:
#: **Picked out of `HEADER` rather than typed**, because the generator puts
#: them there: they are `on_board` labels in `tools/import_pindefs.py`, as
#: the C5's, C6's and RP2040's `LED` is, and `pin_states` answers under
#: `HEADER` -- `webui.api.level_keys` takes HEADER's keys as the names it
#: answers under, and this table sitting beside `HEADER` instead was a key
#: set that check named (OH-64). No pad carries them, so `webui.api.pin_view`
#: shows each as an on-board pin with no position, which is what an LED
#: soldered beside the chip is.
#:
#: Two packages, one answer, though the generator reads only the second:
#: Zephyr's `boards/seeed/xiao_ble/xiao_ble_common.dtsi` @ 0a2e408 gives
#: `led0` "Red LED" `&gpio0 26`, `led1` "Green LED" `&gpio0 30` and `led2`
#: "Blue LED" `&gpio0 6`; Seeed's `variant.h` @ 667f05f writes `LED_RED (11)`,
#: `LED_GREEN (13)` and `LED_BLUE (12)`, which its `variant.cpp` maps to 26,
#: 30 and 6 under the comments `LED RED`, `LED GREEN`, `LED BLUE`.
#:
#: **They disagree about polarity and this table does not need to decide.**
#: Zephyr marks all three `GPIO_ACTIVE_LOW`, and Seeed's `initVariant` turns
#: them off by driving each one HIGH -- while the same variant's `variant.h`
#: says `LED_STATE_ON (1)`. `pin_states` reports the pin's level, never
#: whether the LED is lit, so the dispute stays in this comment and out of
#: every answer the board gives; the blink test asserts levels for the same
#: reason.
LEDS: dict[str, int] = {
    label: HEADER[label] for label in ("LED_RED", "LED_GREEN", "LED_BLUE")
}

#: Label -> the pin as Nordic spells it, `D6` -> `P1.11`, derived from
#: `HEADER` so the two cannot disagree. Two digits after the point because
#: that is the form both board files' `chip_pin` carry and the form
#: Seeed's own variant comments use.
PIN_NAMES: dict[str, str] = {
    label: f"P{gpio // 32}.{gpio % 32:02d}" for label, gpio in HEADER.items()
}

#: CLOCK, PS v1.7 section 5.4.3, and POWER, section 5.3.7. The two are one
#: peripheral ID and share one base address, and none of their offsets
#: collide.
CLOCK = 0x40000000
POWER = 0x40000000
CLOCK_TASKS_HFCLKSTART = 0x000
CLOCK_TASKS_LFCLKSTART = 0x008
CLOCK_EVENTS_HFCLKSTARTED = 0x100
CLOCK_EVENTS_LFCLKSTARTED = 0x104
CLOCK_EVENTS_DONE = 0x10C
CLOCK_EVENTS_CTTO = 0x110
CLOCK_LFCLKSRC = 0x518
CLOCK_CTIV = 0x538
POWER_RESETREAS = 0x400
POWER_INTENSET = 0x304
POWER_INTENCLR = 0x308
POWER_USBREGSTATUS = 0x438
POWER_DCDCEN = 0x578
POWER_DCDCEN0 = 0x580

#: NVMC, PS v1.7 section 4.3.9.
NVMC = 0x4001E000
NVMC_READY = 0x400
NVMC_READYNEXT = 0x408
NVMC_CONFIG = 0x504

#: FICR, PS v1.7 section 4.4.1: offset -> the value this part reads. The
#: register table prints CODEPAGESIZE and CODESIZE as 0xFFFFFFFF because
#: the factory programs them. Section 4.2.2 gives the values: flash "is
#: divided into 256 pages of 4 kB each". INFO.PART's reset value is
#: printed in its own table. 0x130 and 0x134 are not in the PS;
#: `install_nvm` says where they come from.
FICR = 0x10000000
FICR_VALUES: dict[int, int] = {
    0x010: 4096,                    # CODEPAGESIZE
    0x014: FLASH_SIZE // 4096,      # CODESIZE, in pages
    0x100: 0x52840,                 # INFO.PART
    0x130: 0x08,                    # errata part code; see install_nvm
    0x134: 0x03,                    # errata revision, a judgement; see install_nvm
}

#: UICR, PS v1.7 section 4.5.1: PSELRESET[0], PSELRESET[1], APPROTECT,
#: NFCPINS, DEBUGCTRL and REGOUT0. These are the configuration words startup
#: code reads, and each resets to 0xFFFFFFFF, the value of erased flash.
UICR = 0x10001000
UICR_CONFIG = (0x200, 0x204, 0x208, 0x20C, 0x210, 0x304)
UICR_ERASED = 0xFFFFFFFF

#: FICR TEMP, PS v1.7 section 4.4.1: 17 read-only calibration words from
#: 0x10000404, A0-A5, B0-B5, T0-T4, each at the `resetValue` Nordic's own
#: `nrf52840.svd` (MDK, Seeed core 667f05f) prints. These are calibration
#: words, so a real die's may differ from them; `install_nvm` says why
#: they are mapped anyway.
FICR_TEMP = 0x404
FICR_TEMP_VALUES = (
    0xFFFFF320, 0xFFFFF343, 0xFFFFF35D, 0xFFFFF400, 0xFFFFF452, 0xFFFFF37B,
    0xFFFF3FCC, 0xFFFF3F98, 0xFFFF3F98, 0xFFFF0012, 0xFFFF004D, 0xFFFF3E10,
    0xFFFFFFE2, 0xFFFFFF00, 0xFFFFFF14, 0xFFFFFF19, 0xFFFFFF50,
)

#: TEMP, PS v1.7's TEMP register table: the piecewise-linear coefficients,
#: RW, as offset -> reset value, from the same svd. A0-A5 from 0x520, B0-B5
#: from 0x540, T0-T4 from 0x560, in FICR TEMP's order.
TEMP = 0x4000C000
TEMP_COEFFICIENTS = dict(zip(
    [0x520 + 4 * n for n in range(6)]
    + [0x540 + 4 * n for n in range(6)]
    + [0x560 + 4 * n for n in range(5)],
    (0x326, 0x348, 0x3AA, 0x40E, 0x4BD, 0x5A3,
     0x3FEF, 0x3FBE, 0x3FBE, 0x012, 0x124, 0x27C,
     0xE2, 0x00, 0x19, 0x3C, 0x50),
))


class Cpu(typing.Protocol):
    """What this module needs of a core: the mapping calls it uses.

    `map_field` is the one no other board uses, and it exists for this one:
    see `install_port`.
    """

    def set_profile(self, profile: int) -> None: ...
    def add_region(self, base: int, size: int, *, executable: bool = ...,
                   fill: int = ...) -> None: ...
    def map_register(self, address: int, value: int = 0) -> None: ...
    def map_alias(self, address: int, target: int, op: str, *,
                  readable: bool = ...) -> None: ...
    def map_field(self, address: int, target: int, shift: int) -> None: ...
    def map_constant(self, address: int, value: int) -> None: ...
    def map_input(self, address: int, *, out: int, enable: int, pad_base: int,
                  pad_stride: int, pads: int, connect_mask: int,
                  connect_value: int, pull_mask: int,
                  pull_up_value: int) -> None: ...
    def drive_input(self, address: int, *, driven: int, levels: int) -> None: ...
    def read_word(self, address: int) -> int: ...
    def write_word(self, address: int, value: int) -> None: ...


def port_of(gpio: int) -> tuple[int, int]:
    """`(port base, bit)` for a flat GPIO number, P1.n being 32 + n."""
    base = P0 if gpio < 32 else P1
    bit = gpio % 32
    if gpio < 0 or bit >= PORTS[base]:
        raise ValueError(f"GPIO {gpio}: an nRF52840 has P0.00-P0.31 and P1.00-P1.15")
    return base, bit


def install_memory(cpu: Cpu) -> None:
    """Flash at zero, erased; RAM at 0x20000000, zeroed and executable.

    RAM is executable because a Cortex-M4 executes from it over the system
    bus, and zero-filled for the reason `rp2040.py` gives: its power-on
    contents are undefined, so any fill invents a fact and zero is the one
    every other board here invents.
    """
    cpu.add_region(FLASH, FLASH_SIZE, executable=True, fill=FLASH_ERASED)
    cpu.add_region(SRAM, SRAM_SIZE, executable=True, fill=0x00)


def install_port(cpu: Cpu) -> None:
    """Both GPIO ports: OUT and DIR, their SET and CLR windows, PIN_CNF and IN.

    **`OUTSET`, `OUTCLR`, `DIRSET` and `DIRCLR` read back**, so they are
    readable aliases: the PS's register table says reading `OUTSET` or
    `OUTCLR` returns the value of `OUT`, and the same of the DIR pair.

    **`PIN_CNF[n]` is a word of its own whose bit 0 is `DIR`'s bit n.** That
    is the one thing on this chip the core could not say before OH-64, and it
    is not decoration: Nordic's `nrf_gpio_cfg_output` -- and so every SDK,
    Zephyr and Arduino `pinMode` -- configures an output by writing PIN_CNF
    and never touches `DIRSET`. A model storing PIN_CNF as a plain register
    would leave `DIR` clear, and every pin a vendor image drove would report
    `input`. `map_field` stores the rest of the word (INPUT, PULL, DRIVE,
    SENSE) and keeps bit 0 the same bit as DIR's, in both directions, so a
    later `DIRCLR` is seen through PIN_CNF as well.

    **`PIN_CNF[n]` resets to 0x00000002** (OH-274): an input with its buffer
    disconnected. The field starts at zero, so the reset value is written
    through it once, which leaves DIR -- 0 at reset -- where it was.

    **`IN` reads each pin's input buffer** (OH-274), computed when it is read
    and never stored, because a stored word would answer wrongly to firmware
    that drives a pin and reads it back. Per pin, in this order: a buffer
    `PIN_CNF[n].INPUT` disconnects reads 0 -- which is how Nordic's
    `nrf_gpio_cfg_output` leaves every output it configures; an output reads
    OUT; a pin `drive_gpio` drives reads that level; a pull-up reads 1; and
    anything else reads 0. IN is read-only, and a store to it is dropped.

    **What this does not model is the open-drain drives.** With `DRIVE` set
    to S0D1, H0D1, D0S1 or D0H1, a pin whose OUT selects its disconnected
    side is not driven, and on the part IN reads the outside or the pull.
    Here an output always reads OUT.
    """
    for base, pins in PORTS.items():
        cpu.map_register(base + GPIO_OUT, 0)
        cpu.map_alias(base + GPIO_OUTSET, base + GPIO_OUT, "set")
        cpu.map_alias(base + GPIO_OUTCLR, base + GPIO_OUT, "clear")
        cpu.map_register(base + GPIO_DIR, 0)
        cpu.map_alias(base + GPIO_DIRSET, base + GPIO_DIR, "set")
        cpu.map_alias(base + GPIO_DIRCLR, base + GPIO_DIR, "clear")
        for pin in range(pins):
            cnf = base + GPIO_PIN_CNF + 4 * pin
            cpu.map_field(cnf, base + GPIO_DIR, pin)
            cpu.write_word(cnf, PIN_CNF_RESET)
        cpu.map_input(base + GPIO_IN, out=base + GPIO_OUT,
                      enable=base + GPIO_DIR, pad_base=base + GPIO_PIN_CNF,
                      pad_stride=4, pads=(1 << pins) - 1,
                      connect_mask=PIN_CNF_INPUT, connect_value=0,
                      pull_mask=PIN_CNF_PULL, pull_up_value=PIN_CNF_PULLUP)


def drive_gpio(cpu: Cpu, levels: typing.Mapping[int, bool]) -> None:
    """Hold the GPIOs in `levels` at those levels from outside the chip.

    A whole statement, not an edit: every pin left out of `levels` -- on
    either port -- is no longer driven and reads its pull, as `IN` says in
    `install_port`. A GPIO the part does not have is refused by `port_of`.

    Named `drive_gpio` and not `drive_pins` because `webui/api.py` offers a
    board's `drive_pins` to the page, and the page bench needs a supply and
    pad voltages this board does not state yet.
    """
    driven = dict.fromkeys(PORTS, 0)
    high = dict.fromkeys(PORTS, 0)
    for gpio, level in levels.items():
        base, bit = port_of(gpio)
        driven[base] |= 1 << bit
        if level:
            high[base] |= 1 << bit
    for base in PORTS:
        cpu.drive_input(base + GPIO_IN, driven=driven[base], levels=high[base])


def install_clock(cpu: Cpu) -> None:
    """The CLOCK and POWER registers that vendor startup code and TinyUSB touch.

    **A task raises its event at once.** TASKS_HFCLKSTART and
    TASKS_LFCLKSTART are write-only, so they read as zero. A write ORs into
    EVENTS_HFCLKSTARTED or EVENTS_LFCLKSTARTED, which firmware clears by
    writing 0. On the part the crystal takes time to start. Here the event
    is up by the next instruction, since this core keeps no cycle time
    (`map_counter` gives the reason). A driver polls the event and moves on
    once it is set, and that poll is what OH-273 found stalling.

    EVENTS_DONE, EVENTS_CTTO, CTIV and LFCLKSRC are RW and reset to 0. They
    are the registers that errata 36's workaround and Seeed's `init()`
    write.

    **RESETREAS is a constant zero.** Section 5.3.7.11 gives 0 as a reset
    from the on-chip reset generator, a power-on reset. A field is cleared
    by writing 1. This model has no other reset source, so no write can
    leave a field reading 1, and a constant is exact.

    **POWER's USB registers are the no-cable ones** (OH-279). TinyUSB's
    `usb_hardware_init` (adafruit/Adafruit_TinyUSB_Arduino e58ed11,
    `Adafruit_TinyUSB_nrf.cpp`) reads USBREGSTATUS and goes on to USBD only
    if VBUSDETECT is set; on the way it calls nrfx_power, which writes
    DCDCEN0 and DCDCEN and then INTENCLR and INTENSET with the three USB
    event bits. Section 5.3.7 gives USBREGSTATUS as read-only, VBUSDETECT
    bit 0 and OUTPUTRDY bit 1, and nothing is plugged into this board, so
    it is a constant 0. DCDCEN and DCDCEN0 are RW, reset 0. The USB events
    themselves stay unmapped: with no cable nothing raises them and nothing
    reads them.

    **INTENSET and INTENCLR are one mask that CLOCK and POWER share**, at
    the shared base address: CLOCK owns bits 0, 1, 3, 4, 10 and 11 and
    POWER bits 2, 5 to 9. A 1 written to INTENSET sets a bit, a 1 written
    to INTENCLR clears it, and both read the mask, reset 0. Nothing is
    raised by it: this core has no NVIC, so an enabled interrupt is stored
    and never taken. A write to a bit neither peripheral defines is stored
    too, where the part would ignore it; no driver here writes one.

    **HFCLKSTAT and LFCLKSTAT are left unmapped.** Their STATE says whether
    a clock is running, and that depends on timing this model does not keep.
    A read of either faults at its address.
    """
    for task, event in ((CLOCK_TASKS_HFCLKSTART, CLOCK_EVENTS_HFCLKSTARTED),
                        (CLOCK_TASKS_LFCLKSTART, CLOCK_EVENTS_LFCLKSTARTED)):
        cpu.map_register(CLOCK + event, 0)
        cpu.map_alias(CLOCK + task, CLOCK + event, "set", readable=False)
    for offset in (CLOCK_EVENTS_DONE, CLOCK_EVENTS_CTTO, CLOCK_LFCLKSRC, CLOCK_CTIV):
        cpu.map_register(CLOCK + offset, 0)
    cpu.map_constant(POWER + POWER_RESETREAS, 0)
    cpu.map_constant(POWER + POWER_USBREGSTATUS, 0)
    cpu.map_register(POWER + POWER_DCDCEN, 0)
    cpu.map_register(POWER + POWER_DCDCEN0, 0)
    cpu.map_alias(CLOCK + POWER_INTENSET, CLOCK + POWER_INTENSET, "set")
    cpu.map_alias(CLOCK + POWER_INTENCLR, CLOCK + POWER_INTENSET, "clear")


def install_nvm(cpu: Cpu) -> None:
    """The NVMC's status and CONFIG registers, plus the FICR and UICR words
    that startup code reads.

    READY and READYNEXT are constant 1, because nothing here makes the NVMC
    busy. CONFIG reads back what was written. **Programming is not
    modelled**: a store to a UICR word is ignored, as a write to any
    constant is. No image here programs UICR. Seeed's `SystemInit` would do
    so only under CONFIG_NFCT_PINS_AS_GPIOS or CONFIG_GPIO_AS_PINRESET, and
    it follows the write with a reset that this model does not have either.

    FICR is read-only on the part, so its words are constants. DEVICEID,
    DEVICEADDR and the rest are different on every chip, and they stay
    unmapped. A made-up serial number is exactly the plausible wrong value
    this repository avoids.

    **The errata checks read FICR 0x130 and 0x134, which the PS does not
    list.** Each check in Nordic's MDK `nrf52_erratas.h` (Seeed core
    667f05f) reads them unless 0x130 is erased, and only then falls back to
    the ROM-table words at 0xF0000FE0 and 0xF0000FE8, which stay unmapped.
    0x130 = 0x08 is the code that file accepts as an nRF52840, which agrees
    with INFO.PART. Seeed does not state the XIAO's silicon revision, so
    0x134 = 0x03 is a judgement, as `BOARD_MASK` is: it is the newest
    nRF52840 revision that file names, and revisions 1 to 3 give the same
    answer for every erratum `SystemInit` checks (36, 66, 98, 103, 115, 120
    and 136). Only revision 0 differs, and its workarounds write addresses
    the PS does not document. A value the file does not list was refused:
    it has no `default:` case, so every workaround would silently turn off.
    Revisit this when USBD is modelled, since errata 186, 189 and 192 do
    differ between revisions. At revision 3 errata 66 runs and reads FICR
    TEMP. **Its words are the svd's printed values, a judgement as 0x134
    is**: they are factory calibration, and nothing read says whether a
    real die's equal them, so errata 66 loads nominal coefficients and not
    any one die's. Unlike DEVICEID, no image here acts on them -- they only
    shape a temperature reading this model does not make -- and leaving
    them unmapped would stop every vendor image in `SystemInit`.
    `install_temp` says where they go.
    """
    cpu.map_constant(NVMC + NVMC_READY, 1)
    cpu.map_constant(NVMC + NVMC_READYNEXT, 1)
    cpu.map_register(NVMC + NVMC_CONFIG, 0)
    for offset, value in FICR_VALUES.items():
        cpu.map_constant(FICR + offset, value)
    for offset in UICR_CONFIG:
        cpu.map_constant(UICR + offset, UICR_ERASED)
    for index, value in enumerate(FICR_TEMP_VALUES):
        cpu.map_constant(FICR + FICR_TEMP + 4 * index, value)


def install_temp(cpu: Cpu) -> None:
    """TEMP's coefficient registers, which errata 66's workaround writes.

    At this part's revision `SystemInit` copies each FICR TEMP word into the
    TEMP register of the same name (Nordic MDK `system_nrf52840.c`, Seeed
    core 667f05f), and `SystemInit` reads none of them back. Each is RW at
    the reset value its table prints.

    **A coefficient keeps the whole word written**, where the part keeps
    only its field -- A 12 bits, B 14, T 8 -- and reads zeros above it. So
    after the workaround A0 reads 0xFFFFF320 here and 0x320 on the part.
    No core primitive stores a masked word with a reset value; OH-316 asks
    for one.

    **The measurement is left unmapped**: TASKS_START, EVENTS_DATARDY and
    TEMP.TEMP. The reading is the die's temperature, which this model does
    not keep, and a constant would be the plausible wrong value. An access
    to any of the three faults at its address.
    """
    for offset, value in TEMP_COEFFICIENTS.items():
        cpu.map_register(TEMP + offset, value)


def pin_states(cpu: Cpu) -> dict[str, str]:
    """`"high"`, `"low"` or `"input"` for every header pin and each LED.

    `DIR` decides before `OUT`, as in every other board here: a pin that is
    not an output has no driven level, and reporting OUT for it would be the
    value the driver would use if it were enabled. The LEDs are reported by
    level and not as lit or dark -- see `LEDS` for why the polarity is a
    comment rather than an answer.
    """
    states: dict[str, str] = {}
    for label, gpio in HEADER.items():
        base, bit = port_of(gpio)
        mask = 1 << bit
        if not cpu.read_word(base + GPIO_DIR) & mask:
            states[label] = "input"
        else:
            states[label] = "high" if cpu.read_word(base + GPIO_OUT) & mask else "low"
    return states


def install(cpu: Cpu) -> None:
    """Select the Armv7E-M profile, then every region and register above.

    **The profile first**, because it is what this chip is: `machine.blank`
    leaves whatever profile the core last had, and an nRF52840 that ran as an
    Armv6-M part would refuse its first wide instruction with the processor
    untouched -- correct for an M0+, and wrong for this part.

    Same precondition as every board here: no region may already cover this
    map, so a caller with memory of its own must `clear_regions()` first.
    """
    cpu.set_profile(abi.PROFILE_V7EM)
    install_memory(cpu)
    install_port(cpu)
    install_clock(cpu)
    install_nvm(cpu)
    install_temp(cpu)
