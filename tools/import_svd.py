#!/usr/bin/env python3
# OpenHardware - a chip's register facts, read out of its maker's SVD file.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Read Espressif's SVD files into the register constants a board module uses.

    python tools/import_svd.py --fetch                      # once: the pinned files
    python tools/import_svd.py --compare ESP32-C6 ESP32-H2  # which blocks are the same
    python tools/import_svd.py --write                      # webui/boards/*_regs.py
    python tools/import_svd.py --check                      # is the tracked file current

An SVD file is a machine-readable list of a chip's registers: addresses, bit
fields and reset values. `espressif/svd` is Apache-2.0; the files are fetched
into `third_party/svd/`, which is git-ignored, and only the integers `WANTED`
names reach a tracked file.

**An SVD is one source and not the last word.** ESP-IDF's register headers are
the second, and the two disagree about resets the emulator depends on. So
`--write` needs an ESP-IDF checkout as well, `emit` refuses a reset the header
contradicts, and `OVERRIDES` is the only way past that refusal: it states the
value to use and where it was read.

What no SVD carries is not here: signal numbers, I2C command codes, pads,
analogue facts, and which register clears which. `webui/boards/esp32_riscv.py`
cites those one at a time.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import os
import pathlib
import re
import sys
import textwrap
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Mapping

REPO = pathlib.Path(__file__).resolve().parents[1]
CACHE = REPO / "third_party" / "svd"

SKIPPED = 3

COMMIT = "be20aa1"


@dataclasses.dataclass(frozen=True)
class Source:
    """One chip's pinned file."""

    chip: str
    url: str
    sha256: str


SOURCES: dict[str, Source] = {
    source.chip: source for source in (
        Source("ESP32-C6",
               f"https://raw.githubusercontent.com/espressif/svd/{COMMIT}/svd/esp32c6.svd",
               "519b374c472483b170d6e5b479e48c07675c18af5bf2613c61eff888dc0fc8cd"),
        Source("ESP32-H2",
               f"https://raw.githubusercontent.com/espressif/svd/{COMMIT}/svd/esp32h2.svd",
               "78b63a839a7968e178a61495a024857cb93f12c8b80c74fd70470c3e8671080a"),
    )
}

#: The chips whose facts are generated, and the file each is written to. The
#: C6 is read for `--compare` and for the test that holds this reader to the
#: constants `esp32c6.py` states by hand.
GENERATED: dict[str, pathlib.Path] = {
    "ESP32-H2": REPO / "webui" / "boards" / "esp32h2_regs.py",
}


@dataclasses.dataclass(frozen=True)
class Field:
    name: str
    lsb: int
    width: int

    @property
    def mask(self) -> int:
        return ((1 << self.width) - 1) << self.lsb


@dataclasses.dataclass(frozen=True)
class Register:
    name: str
    offset: int
    reset: int
    fields: tuple[Field, ...]

    def field(self, name: str) -> Field:
        for field in self.fields:
            if field.name == name:
                return field
        raise SvdError(f"register {self.name} has no field {name}")


@dataclasses.dataclass(frozen=True)
class Block:
    name: str
    base: int
    registers: tuple[Register, ...]

    def register(self, name: str) -> Register:
        for register in self.registers:
            if register.name == name:
                return register
        raise SvdError(f"block {self.name} has no register {name}")


class SvdError(ValueError):
    """The file, or a fact in it, is not one this reader will use."""


# ---- reading ---------------------------------------------------------------

def _number(text: str) -> int:
    return int(text.strip(), 0)


def _names(element: ET.Element) -> list[str]:
    """The names a register expands to: one, or one per `dim` element."""
    name = element.findtext("name", "")
    if element.find("dim") is None:
        return [name]
    count = _number(element.findtext("dim", ""))
    index = element.findtext("dimIndex")
    if index is None:
        labels = [str(n) for n in range(count)]
    elif re.fullmatch(r"\d+-\d+", index):
        first, last = map(int, index.split("-"))
        labels = [str(n) for n in range(first, last + 1)]
    else:
        labels = [label.strip() for label in index.split(",")]
    if len(labels) != count or "%s" not in name:
        raise SvdError(f"register {name}: dim {count} does not fit dimIndex {index}")
    return [name.replace("%s", label) for label in labels]


def _registers(peripheral: ET.Element, default_reset: int) -> tuple[Register, ...]:
    registers = []
    for element in peripheral.iterfind("registers/register"):
        fields = tuple(
            Field(field.findtext("name", ""),
                  _number(field.findtext("bitOffset", "")),
                  _number(field.findtext("bitWidth", "")))
            for field in element.iterfind("fields/field"))
        reset = element.findtext("resetValue")
        offset = _number(element.findtext("addressOffset", ""))
        step = _number(element.findtext("dimIncrement", "0"))
        for number, name in enumerate(_names(element)):
            registers.append(Register(
                name, offset + number * step,
                default_reset if reset is None else _number(reset), fields))
    return tuple(registers)


def read_svd(text: str) -> dict[str, Block]:
    """Every peripheral in an SVD file, `dim` arrays expanded and
    `derivedFrom` resolved.

    A file with a DOCTYPE is refused before it is parsed: that is where XML
    entities are declared, and no SVD needs one. So is a `<cluster>`, a
    `derivedFrom` below a peripheral, a peripheral's own `resetValue`, or a
    derived peripheral with registers of its own or a derived parent, which
    Espressif's files do not use and this reader would otherwise drop without a
    word.
    """
    if "<!DOCTYPE" in text.upper():
        raise SvdError("an SVD with a DOCTYPE is refused: it can declare entities")
    root = ET.fromstring(text)
    default_reset = _number(root.findtext("resetValue", "0"))
    elements = {element.findtext("name", ""): element
                for element in root.iterfind("peripherals/peripheral")}
    blocks = {}
    for name, element in elements.items():
        if element.find("resetValue") is not None:
            raise SvdError(f"peripheral {name} sets a resetValue for its registers, "
                           "which is not read here")
        if element.find(".//cluster") is not None:
            raise SvdError(f"peripheral {name} uses <cluster>, which is not read here")
        if element.find(".//*[@derivedFrom]") is not None:
            raise SvdError(f"peripheral {name} has a derivedFrom inside it, "
                           "which is not read here")
        origin = element
        if element.get("derivedFrom") is not None:
            origin = elements[element.get("derivedFrom", "")]
            if element.find("registers") is not None or origin.get("derivedFrom") is not None:
                raise SvdError(f"peripheral {name} adds registers to the one it derives "
                               "from, or derives from a derived one, which is not read here")
        blocks[name] = Block(name, _number(element.findtext("baseAddress", "")),
                             _registers(origin, default_reset))
    return blocks


# ---- comparing -------------------------------------------------------------

def differences(a: Block, b: Block) -> list[str]:
    """What differs between two chips' versions of a block, one line each:
    a register only one has, and a differing offset, reset or field.

    The base address is not in the list. Two chips can carry one block at two
    addresses, and the caller has both bases to print.
    """
    found = []
    mine = {register.name: register for register in a.registers}
    theirs = {register.name: register for register in b.registers}
    for name in mine.keys() | theirs.keys():
        if name not in theirs:
            found.append(f"{name}: only in the first")
        elif name not in mine:
            found.append(f"{name}: only in the second")
        else:
            one, other = mine[name], theirs[name]
            if one.offset != other.offset:
                found.append(f"{name}: offset {one.offset:#x} against {other.offset:#x}")
            if one.reset != other.reset:
                found.append(f"{name}: reset {one.reset:#x} against {other.reset:#x}")
            if set(one.fields) != set(other.fields):
                changed = sorted({f.name for f in set(one.fields) ^ set(other.fields)})
                found.append(f"{name}: fields {', '.join(changed)}")
    return sorted(found)


# ---- the constants ---------------------------------------------------------

#: Our name -> the block, the register and the field it is read from. What is
#: read follows from the name and the field:
#:
#:     X_AT_RESET  the register's whole reset value
#:     X_STRIDE    the distance from that array element to the next
#:     X_SHIFT     the field's lowest bit
#:     X_MASK      the field's mask moved down to bit 0
#:     otherwise   the field's mask in place, or the register's offset where no
#:                 field is named, or the block's base where no register is
#:
#: `esp32c6.py` states every one of these names by hand, and
#: `tests/rules/test_import_svd.py` holds this table to it on the C6's file.
WANTED: dict[str, tuple[str, str, str | None]] = {
    "GPIO": ("GPIO", "", None),
    "GPIO_OUT": ("GPIO", "OUT", None),
    "GPIO_OUT_W1TS": ("GPIO", "OUT_W1TS", None),
    "GPIO_OUT_W1TC": ("GPIO", "OUT_W1TC", None),
    "GPIO_ENABLE": ("GPIO", "ENABLE", None),
    "GPIO_ENABLE_W1TS": ("GPIO", "ENABLE_W1TS", None),
    "GPIO_ENABLE_W1TC": ("GPIO", "ENABLE_W1TC", None),
    "GPIO_IN": ("GPIO", "IN", None),
    "GPIO_PIN0": ("GPIO", "PIN0", None),
    "GPIO_PIN_STRIDE": ("GPIO", "PIN0", None),
    "GPIO_PIN_AT_RESET": ("GPIO", "PIN0", None),
    "GPIO_FUNC_IN_SEL_CFG0": ("GPIO", "FUNC0_IN_SEL_CFG", None),
    "GPIO_FUNC_IN_SEL_MASK": ("GPIO", "FUNC0_IN_SEL_CFG", "IN_SEL"),
    "GPIO_SIG_IN_SEL": ("GPIO", "FUNC0_IN_SEL_CFG", "SEL"),
    "GPIO_IN_SEL_I2C_AT_RESET": ("GPIO", "FUNC45_IN_SEL_CFG", None),
    "GPIO_FUNC_OUT_SEL_CFG0": ("GPIO", "FUNC0_OUT_SEL_CFG", None),
    "GPIO_FUNC_OUT_SEL_MASK": ("GPIO", "FUNC0_OUT_SEL_CFG", "OUT_SEL"),
    "IO_MUX": ("IO_MUX", "", None),
    "IO_MUX_GPIO0": ("IO_MUX", "GPIO0", None),
    "IO_MUX_STRIDE": ("IO_MUX", "GPIO0", None),
    "IO_MUX_FUN_PD": ("IO_MUX", "GPIO0", "FUN_WPD"),
    "IO_MUX_FUN_PU": ("IO_MUX", "GPIO0", "FUN_WPU"),
    "IO_MUX_FUN_IE": ("IO_MUX", "GPIO0", "FUN_IE"),
    "IO_MUX_FUN_DRV_SHIFT": ("IO_MUX", "GPIO0", "FUN_DRV"),
    "IO_MUX_MCU_SEL_SHIFT": ("IO_MUX", "GPIO0", "MCU_SEL"),
    "IO_MUX_MCU_SEL_MASK": ("IO_MUX", "GPIO0", "MCU_SEL"),
    "UART0": ("UART0", "", None),
    "UART_FIFO": ("UART0", "FIFO", None),
    "UART_CLK_CONF": ("UART0", "CLK_CONF", None),
    "UART_TX_SCLK_EN": ("UART0", "CLK_CONF", "TX_SCLK_EN"),
    "UART_CLK_CONF_AT_RESET": ("UART0", "CLK_CONF", None),
    "SYSTIMER": ("SYSTIMER", "", None),
    "SYSTIMER_CONF": ("SYSTIMER", "CONF", None),
    "SYSTIMER_CONF_AT_RESET": ("SYSTIMER", "CONF", None),
    "SYSTIMER_TIMER_UNIT0_WORK_EN": ("SYSTIMER", "CONF", "TIMER_UNIT0_WORK_EN"),
    "SYSTIMER_UNIT0_OP": ("SYSTIMER", "UNIT0_OP", None),
    "SYSTIMER_TIMER_UNIT0_UPDATE": ("SYSTIMER", "UNIT0_OP", "TIMER_UNIT0_UPDATE"),
    "SYSTIMER_TIMER_UNIT0_VALUE_VALID": (
        "SYSTIMER", "UNIT0_OP", "TIMER_UNIT0_VALUE_VALID"),
    "SYSTIMER_UNIT0_VALUE_HI": ("SYSTIMER", "UNIT0_VALUE_HI", None),
    "SYSTIMER_TIMER_UNIT0_VALUE_HI": (
        "SYSTIMER", "UNIT0_VALUE_HI", "TIMER_UNIT0_VALUE_HI"),
    "SYSTIMER_UNIT0_VALUE_LO": ("SYSTIMER", "UNIT0_VALUE_LO", None),
    "APB_SARADC": ("APB_SARADC", "", None),
    "APB_SARADC_CTRL": ("APB_SARADC", "CTRL", None),
    "APB_SARADC_CTRL_AT_RESET": ("APB_SARADC", "CTRL", None),
    "APB_SARADC_ONETIME_SAMPLE": ("APB_SARADC", "ONETIME_SAMPLE", None),
    "ONETIME_SAMPLE_AT_RESET": ("APB_SARADC", "ONETIME_SAMPLE", None),
    "ONETIME_SAR1": ("APB_SARADC", "ONETIME_SAMPLE", "SARADC1_ONETIME_SAMPLE"),
    "ONETIME_SAR2": ("APB_SARADC", "ONETIME_SAMPLE", "SARADC2_ONETIME_SAMPLE"),
    "ONETIME_START": ("APB_SARADC", "ONETIME_SAMPLE", "SARADC_ONETIME_START"),
    "ONETIME_CHANNEL_SHIFT": ("APB_SARADC", "ONETIME_SAMPLE", "SARADC_ONETIME_CHANNEL"),
    "ONETIME_ATTEN_SHIFT": ("APB_SARADC", "ONETIME_SAMPLE", "SARADC_ONETIME_ATTEN"),
    "APB_SARADC_SAR1_DATA": ("APB_SARADC", "SAR1DATA_STATUS", None),
    "APB_SARADC_INT_RAW": ("APB_SARADC", "INT_RAW", None),
    "ADC1_DONE": ("APB_SARADC", "INT_RAW", "APB_SARADC1_DONE_INT_RAW"),
    "APB_SARADC_INT_CLR": ("APB_SARADC", "INT_CLR", None),
    "PCR": ("PCR", "", None),
    "PCR_I2C_CONF": ("PCR", "I2C0_CONF", None),
    "PCR_I2C_CONF_AT_RESET": ("PCR", "I2C0_CONF", None),
    "PCR_I2C_SCLK_CONF": ("PCR", "I2C0_SCLK_CONF", None),
    "PCR_I2C_SCLK_CONF_AT_RESET": ("PCR", "I2C0_SCLK_CONF", None),
    "PCR_I2C_SCLK_EN": ("PCR", "I2C0_SCLK_CONF", "I2C0_SCLK_EN"),
    "PCR_SARADC_CONF": ("PCR", "SARADC_CONF", None),
    "PCR_SARADC_CONF_AT_RESET": ("PCR", "SARADC_CONF", None),
    "PCR_SARADC_CLKM_CONF": ("PCR", "SARADC_CLKM_CONF", None),
    "PCR_SARADC_CLKM_CONF_AT_RESET": ("PCR", "SARADC_CLKM_CONF", None),
    "PCR_SARADC_CLKM_EN": ("PCR", "SARADC_CLKM_CONF", "SARADC_CLKM_EN"),
    "I2C": ("I2C0", "", None),
    "I2C_CTR": ("I2C0", "CTR", None),
    "I2C_CTR_AT_RESET": ("I2C0", "CTR", None),
    "I2C_MS_MODE": ("I2C0", "CTR", "MS_MODE"),
    "I2C_TRANS_START": ("I2C0", "CTR", "TRANS_START"),
    "I2C_CONF_UPGATE": ("I2C0", "CTR", "CONF_UPGATE"),
    "I2C_FSM_RST": ("I2C0", "CTR", "FSM_RST"),
    "I2C_FIFO_CONF": ("I2C0", "FIFO_CONF", None),
    "I2C_FIFO_CONF_AT_RESET": ("I2C0", "FIFO_CONF", None),
    "I2C_DATA": ("I2C0", "DATA", None),
    "I2C_INT_RAW": ("I2C0", "INT_RAW", None),
    "I2C_INT_RAW_AT_RESET": ("I2C0", "INT_RAW", None),
    "I2C_INT_NACK": ("I2C0", "INT_RAW", "NACK_INT_RAW"),
    "I2C_INT_TRANS_COMPLETE": ("I2C0", "INT_RAW", "TRANS_COMPLETE_INT_RAW"),
    "I2C_INT_CLR": ("I2C0", "INT_CLR", None),
    "I2C_CLK_CONF": ("I2C0", "CLK_CONF", None),
    "I2C_CLK_CONF_AT_RESET": ("I2C0", "CLK_CONF", None),
    "I2C_COMD0": ("I2C0", "COMD0", None),
    "I2C_COMD_DONE": ("I2C0", "COMD0", "COMMAND_DONE"),
}

#: Where one chip's file spells a register or field another way.
RENAMED: dict[tuple[str, str], tuple[str, str, str | None]] = {
    ("ESP32-C6", "PCR_I2C_SCLK_CONF"): ("PCR", "I2C_SCLK_CONF", None),
    ("ESP32-C6", "PCR_I2C_SCLK_CONF_AT_RESET"): ("PCR", "I2C_SCLK_CONF", None),
    ("ESP32-C6", "PCR_I2C_SCLK_EN"): ("PCR", "I2C_SCLK_CONF", "I2C_SCLK_EN"),
}

#: Where the SVD's reset is wrong: the value used instead, and its source.
OVERRIDES: dict[tuple[str, str], tuple[int, str]] = {
    ("ESP32-H2", "GPIO_IN_SEL_I2C_AT_RESET"): (
        56, ("ESP-IDF v5.5 components/soc/esp32h2/register/soc/gpio_reg.h:2785 and "
            ":2812 give 56 for signals 45 and 46; the SVD states one reset, 60, for "
            "all 128 signals")),
    ("ESP32-C6", "GPIO_IN_SEL_I2C_AT_RESET"): (
        56, ("ESP-IDF v5.5 components/soc/esp32c6/register/soc/gpio_reg.h gives 56 "
            "for signals 45 and 46; the SVD states one reset, 60, for all 128")),
    ("ESP32-C6", "UART_CLK_CONF_AT_RESET"): (
        0x03000000, ("ESP-IDF v5.5 components/soc/esp32c6/register/soc/uart_reg.h:1477 "
                    "has only the four enable and reset bits; the SVD carries the "
                    "ESP32-C3's divider and source fields, which this chip moved to PCR")),
}


def value(chip: str, name: str, blocks: Mapping[str, Block]) -> int:
    """What the SVD says `name` is, by the rule `WANTED` states."""
    block_name, register_name, field_name = RENAMED.get((chip, name), WANTED[name])
    block = blocks[block_name]
    if not register_name:
        return block.base
    register = block.register(register_name)
    if name.endswith("_AT_RESET"):
        return register.reset
    if name.endswith("_STRIDE"):
        return block.register(register_name[:-1] + "1").offset - register.offset
    if field_name is None:
        return register.offset
    field = register.field(field_name)
    if name.endswith("_SHIFT"):
        return field.lsb
    return field.mask >> field.lsb if name.endswith("_MASK") else field.mask


# ---- the second source -----------------------------------------------------

#: Block -> the ESP-IDF header that describes it, and its macros' prefix.
HEADERS: dict[str, tuple[str, str]] = {
    "GPIO": ("gpio_reg.h", "GPIO_"),
    "UART0": ("uart_reg.h", "UART_"),
    "SYSTIMER": ("systimer_reg.h", "SYSTIMER_"),
    "APB_SARADC": ("apb_saradc_reg.h", "APB_SARADC_"),
    "PCR": ("pcr_reg.h", "PCR_"),
    "I2C0": ("i2c_reg.h", "I2C_"),
}


def idf_root(chip: str) -> pathlib.Path | None:
    """An ESP-IDF checkout that has `chip`'s register headers, or None.
    `docs/esp-idf-reference.md` says how to get one."""
    named = os.environ.get("ESP_IDF_ROOT")
    candidates = [pathlib.Path(named)] if named else []
    candidates += [REPO.parent / "esp-idf-reference", REPO.parent / "esp-idf"]
    return next((root for root in candidates if header_dir(root, chip).is_dir()), None)


def header_dir(root: pathlib.Path, chip: str) -> pathlib.Path:
    return (root / "components" / "soc" / chip.lower().replace("-", "")
            / "register" / "soc")


def header_reset(header: str, macro: str) -> int:
    """The reset value of register `macro` in an ESP-IDF register header,
    composed from the `default:` of each field its comments list."""
    match = re.search(rf"^#define {macro}(?:\(i\))? .*?(?=^#define \w+_REG\b|\Z)",
                      header, re.MULTILINE | re.DOTALL)
    if match is None:
        raise SvdError(f"the header has no {macro}")
    fields = re.findall(r"bitpos: \[(?:\d+:)?(\d+)\];\s*default: (\d+);", match[0])
    if not fields:
        raise SvdError(f"the header lists no fields under {macro}")
    return sum(int(default) << int(lsb) for lsb, default in fields)


def header_resets(chip: str, root: pathlib.Path) -> dict[str, int]:
    """Every `_AT_RESET` name in `WANTED`, as ESP-IDF's headers have it: for a
    chip in `GENERATED`, whose headers name each register as its SVD does."""
    resets = {}
    for name, (block, register, _field) in WANTED.items():
        if name.endswith("_AT_RESET"):
            file, prefix = HEADERS[block]
            header = (header_dir(root, chip) / file).read_text(encoding="utf-8")
            resets[name] = header_reset(header, f"{prefix}{register}_REG")
            if register == "FUNC45_IN_SEL_CFG":
                # One name serves SCL (45) and SDA (46), so both must agree.
                sda = header_reset(header, f"{prefix}FUNC46_IN_SEL_CFG_REG")
                if sda != resets[name]:
                    raise SvdError(f"{name} is one value, but the header resets signal 45 "
                                   f"to {resets[name]:#x} and signal 46 to {sda:#x}")
    return resets


# ---- writing ---------------------------------------------------------------

def emit(chip: str, blocks: Mapping[str, Block],
         resets: Mapping[str, int] | None = None) -> str:
    """The text of `chip`'s generated module: every `WANTED` name.

    `resets` is `header_resets`'. A reset it contradicts raises `SvdError`,
    the SVD's own and an override's alike.
    """
    source = SOURCES[chip]
    lines = [
        f"# OpenHardware - the {chip}'s register facts. Generated: do not edit.",
        "#",
        "# SPDX-License-Identifier: MIT",
        "# Copyright (c) 2026 the OpenHardware authors. See LICENSE.",
        f'"""The {chip}\'s register addresses, fields and resets.',
        "",
        "Written by `python tools/import_svd.py --write`; `--check` says whether it is",
        "current. The numbers are read from Espressif's own register description,",
        f"espressif/svd at {COMMIT}, Apache-2.0:",
        "",
        f"    {source.url}",
        f"    sha256 {source.sha256}",
        '"""',
    ]
    last = None
    for name in WANTED:
        block = WANTED[name][0]
        if block != last:
            lines += ["", f"# {block}"]
            last = block
        number = value(chip, name, blocks)
        if (chip, name) in OVERRIDES:
            stated, number = number, OVERRIDES[chip, name][0]
            lines += textwrap.wrap(
                f"Not the SVD's {stated:#x}: {OVERRIDES[chip, name][1]}.", 79,
                initial_indent="# ", subsequent_indent="# ")
        header = (resets or {}).get(name, number)
        if header != number:
            raise SvdError(
                f"{chip} {name}: {number:#x} here and {header:#x} in ESP-IDF's header. "
                "Read both, then state the right one in OVERRIDES with its source")
        lines.append(f"{name} = {number:#x}")
    return "\n".join(lines) + "\n"


# ---- the command -----------------------------------------------------------

def cached(chip: str) -> pathlib.Path:
    return CACHE / f"{COMMIT}-{SOURCES[chip].url.rsplit('/', 1)[1]}"


def load(chip: str) -> dict[str, Block]:
    """`chip`'s pinned file, its digest checked, read."""
    data = cached(chip).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCES[chip].sha256:
        raise SvdError(f"{cached(chip)} has sha256 {digest}, and it is pinned at "
                       f"{SOURCES[chip].sha256}. Delete it and --fetch again")
    return read_svd(data.decode("utf-8"))


def fetch(chip: str) -> None:
    path = cached(chip)
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".part")
        with urllib.request.urlopen(SOURCES[chip].url, timeout=60) as response:
            partial.write_bytes(response.read())
        partial.replace(path)
    load(chip)
    print(f"{chip}: {path}")


def compare(first: str, second: str) -> None:
    mine, theirs = load(first), load(second)
    for name in mine:
        if name not in theirs:
            continue
        a, b = mine[name], theirs[name]
        found = differences(a, b)
        base = f"{a.base:#x}" if a.base == b.base else f"{a.base:#x} against {b.base:#x}"
        print(f"{name}: {'the same block' if not found else f'{len(found)} differences'}"
              f", at {base}")
        for line in found:
            print(f"    {line}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--fetch", action="store_true", help="fetch the pinned files")
    what.add_argument("--compare", nargs=2, metavar="CHIP", choices=sorted(SOURCES))
    what.add_argument("--write", action="store_true", help="write the generated modules")
    what.add_argument("--check", action="store_true", help="hold them to the SVD")
    args = parser.parse_args(argv)

    if args.fetch:
        for chip in SOURCES:
            fetch(chip)
        return 0
    for chip in args.compare or GENERATED:
        if not cached(chip).is_file():
            print(f"SKIPPED: no {cached(chip)}; run python tools/import_svd.py --fetch")
            return SKIPPED
    if args.compare:
        compare(*args.compare)
        return 0

    stale = 0
    for chip, path in GENERATED.items():
        root = idf_root(chip)
        if args.write and root is None:
            print(f"SKIPPED: --write holds each reset to ESP-IDF's headers, and no "
                  f"checkout has {header_dir(pathlib.Path(), chip)}; see "
                  "docs/esp-idf-reference.md")
            return SKIPPED
        text = emit(chip, load(chip), header_resets(chip, root) if root else None)
        if args.write:
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"{chip}: wrote {path}")
        elif not path.is_file() or path.read_text(encoding="utf-8") != text:
            stale = 1
            print(f"{chip}: {path} is not what the SVD gives; run "
                  "python tools/import_svd.py --write")
        else:
            print(f"{chip}: {path} is current"
                  + ("" if root else "; no ESP-IDF checkout, so no reset was cross-checked"))
    return stale


if __name__ == "__main__":
    sys.exit(main())
