# OpenHardware - the ESP32-H2 as regions and registers over the RV32 core.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Describe an ESP32-H2 to a `core.riscv32` CPU.

Its registers are `esp32h2_regs.py`, generated from Espressif's SVD file by
`tools/import_svd.py`. What happens at them is `esp32_riscv.py`. This file is
the rest: what the manual and the datasheet say and no register file does.

"TRM" is the ESP32-H2 Technical Reference Manual v1.2, and "datasheet" the
ESP32-H2 Series Datasheet v1.3.

**No firmware has run on it.** `tests/webui/test_esp32h2_board.py` runs
hand-encoded instructions, which is not a compiled sketch, so the ESP32-H2 is
not in `catalogue.FIRMWARE_VERIFIED`, and no board carries it yet. How the I2C
controller ends a transfer that is not acknowledged is the shared module's
reading of the ESP32-C3's manual, and nothing here has checked it on this part.
"""

from __future__ import annotations

import typing

from webui.boards import esp32_riscv, esp32h2_regs

if typing.TYPE_CHECKING:
    from webui.boards.esp32c6 import Cpu

#: The datasheet's first page: "Clock speed: up to 96 MHz", which is six
#: instructions to a SYSTIMER tick.
CPU_HZ = 96_000_000

#: ESP32-H2 pads: GPIO -> (reset drive, reset code). TRM Table 6.13-1, "IO MUX
#: Functions List", p.236, whose `Reset` column's codes pp.236-237 define;
#: the drive is Register 6.20 `IO_MUX_GPIOn_REG`'s FUN_DRV, pp.255-256.
#:
#: **GPIO6, 7 and 15 to 21 are not there.** The table has no row for them, and
#: that is what decides: `soc_caps.h:211` says `SOC_GPIO_PIN_COUNT 28`, and the
#: SVD has a pad register for each of the 28, absent or not.
PADS: dict[int, tuple[int, str]] = {
    0: (2, "0"), 1: (2, "0"), 2: (2, "1"), 3: (2, "1"), 4: (2, "1*"), 5: (2, "1"),
    8: (2, "1"), 9: (2, "3"), 10: (2, "0"), 11: (2, "0"), 12: (2, "0"), 13: (2, "0"),
    14: (2, "0"), 22: (2, "0"), 23: (2, "3"), 24: (2, "4"), 25: (2, "1"),
    26: (3, "1"), 27: (3, "3*"),
}

CHIP = esp32_riscv.Esp32Riscv(
    name="ESP32-H2",
    isa="RV32IMAC",
    regs=esp32h2_regs,
    # 320 KB, 0x40800000 to 0x4084FFFF: TRM 4.3.3, pp.144-146, and `soc.h:160-163`.
    sram_size=0x50000,
    cpu_hz=CPU_HZ,
    pads=PADS,
    # TRM Table 40.5-1, p.1236, and `adc_channel.h:10-22`.
    adc_channels={1: 0, 2: 1, 3: 2, 4: 3, 5: 4},
)

#: What `webui/api.py` reads and calls on a board's description.
IROM = esp32_riscv.IROM
GPIO = esp32h2_regs.GPIO
GPIO_OUT = esp32h2_regs.GPIO_OUT
GPIO_ENABLE = esp32h2_regs.GPIO_ENABLE

#: What a pad set as an output is, as `esp32c6.py`'s `SUPPLY` puts it and by its
#: arithmetic: this part's Table 5-3 states the C6's currents and levels.
SUPPLY: dict[str, object] = {
    "chip": "ESP32-H2",
    "volts": 3.3,
    "source_ohms": 33.0,
    "sink_ohms": 35.4,
    # The two USB pads reset at FUN_DRV 3, ~40 mA; every other at 2, ~20 mA.
    "pad_ohms": {gpio: (16.5, 17.7) for gpio, (drive, _code) in PADS.items() if drive == 3},
    "typical": True,
    "rated_amps": None,
    "absolute_amps": None,
    "input_high_volts": 2.475,
    "input_low_volts": 0.825,
    "cited": {
        "volts": (
            "the 3.3 V typical of datasheet v1.3 Table 5-2, `Recommended "
            "Operating Conditions`, p.53, for VDDPST1 and VDDPST2, the I/O "
            "supplies. A board that runs them lower has its own answer"
        ),
        "source_ohms": (
            "derived: (3.3 - 0.8 * 3.3) / 0.020, for a pad that resets at "
            "~20 mA. Datasheet v1.3 Table 5-3, `DC Characteristics (3.3 V, "
            "25 C)`, pp.53-54: IOH typ 40 mA at VDD = 3.3 V, VOH >= 2.64 V, "
            "PAD_DRIVER = 3. TRM v1.2 Register 6.20, `IO_MUX_GPIOn_REG`, "
            "pp.255-256: FUN_DRV 3 is ~40 mA and 2 is ~20 mA. TYPICAL, not a bound"
        ),
        "pad_ohms": (
            "source_ohms' and sink_ohms' arithmetic at ~40 mA, which GPIO26 "
            "and 27 reset to: 0.66 / 0.040 and 0.495 / 0.028. TYPICAL, not a bound"
        ),
        "sink_ohms": (
            "derived: 0.495 / (0.028 / 2), rounded to 0.1 ohm. Same table: "
            "IOL typ 28 mA at VDD = 3.3 V, VOL = 0.495 V, PAD_DRIVER = 3, "
            "halved for a ~20 mA pad as the source current is -- an "
            "assumption, since the TRM gives one strength per field value and "
            "does not say sourcing or sinking. TYPICAL, not a bound"
        ),
        "typical": (
            "Table 5-3 note 2, p.54: `VOH and VOL are measured using "
            "high-impedance load`, so no output voltage is guaranteed at any "
            "current, and IOH and IOL are stated only in the Typ column"
        ),
        "rated_amps": (
            "there is not one. Table 5-3 gives IOH and IOL as typical currents "
            "at a test point, which is not a rating, and no other table states "
            "a per-pin current"
        ),
        "absolute_amps": (
            "there is not one per pin. Table 5-1, `Absolute Maximum Ratings`, "
            "p.53, gives `Cumulative IO output current` 1300 mA -- every pin "
            "together, not one"
        ),
        "input_high_volts": (
            "0.75 * 3.3: Table 5-3, VIH `High-level input voltage` min 0.75 x VDD"
        ),
        "input_low_volts": (
            "0.25 * 3.3: Table 5-3, VIL `Low-level input voltage` max 0.25 x VDD"
        ),
    },
}


def install(cpu: Cpu) -> None:
    """Every region and register this chip is modelled with."""
    esp32_riscv.install(cpu, CHIP)


def uart0_output(cpu: Cpu) -> bytes:
    """Every byte UART0 has transmitted, oldest first."""
    return esp32_riscv.uart0_output(cpu, CHIP)


def drive_pins(cpu: Cpu, levels: typing.Mapping[int, bool]) -> None:
    """What the outside drives onto the pins: GPIO -> high (True) or low."""
    esp32_riscv.drive_pins(cpu, CHIP, levels)


def hold_volts(cpu: Cpu, volts: typing.Mapping[int, float]) -> None:
    """What the outside holds each pin at, GPIO -> volts."""
    esp32_riscv.hold_volts(cpu, CHIP, volts)


def check_bus(bus: typing.Sequence[tuple[int, int, typing.Any]]) -> None:
    """`ValueError` for a device wired to a pad this part does not have."""
    esp32_riscv.check_bus(CHIP, bus)


def hold_bus(cpu: Cpu, bus: typing.Sequence[tuple[int, int, typing.Any]]) -> None:
    """What is wired to the I2C pins, `(sda_gpio, scl_gpio, device)` each."""
    esp32_riscv.hold_bus(cpu, CHIP, bus)


def unrouted_level(cpu: Cpu, gpio: int) -> str | None:
    """`"unknown"` where a peripheral drives `gpio`'s pad, else None."""
    return esp32_riscv.unrouted_level(cpu, CHIP, gpio)
