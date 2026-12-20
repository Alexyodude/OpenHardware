#!/usr/bin/env python3
# OpenHardware - recover the label -> chip pin map that a board's CAD does not carry.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Say which MCU pin each silkscreen label on a board actually reaches.

`tools/import_kicad_board.py` got the geometry exactly right and left the
electrics blank on purpose, and said so:

    **`pin`: always null.** That field is the *simulator's* pin index [...]
    Writing a plausible number would be the exact failure
    `rules/conformance-fixtures.md` exists to stop: a config that looks valid
    and wires the circuit wrongly.

Every generated board file used to repeat the consequence in its own
`assumption` field -- *a pad with pin null draws and refuses a wire* -- and
since OH-160 this tool writes those fields itself, so what they now say is
`assumption_for` below. This is the other half of that join. A footprint knows
pad 7 sits at 30.4 x 20.8 and is silkscreened `D6`. It cannot know that `D6`
reaches GPIO0 on a XIAO RP2040 and GPIO21 on a XIAO ESP32-C3 -- same label,
same connector position, different wire.

## Where the mapping lives

Not in the CAD. In the board-support packages, one small file per board:

    zephyr          boards/seeed/<board>/seeed_xiao_connector.dtsi
    arduino-pico    variants/seeed_xiao_rp2040/pins_arduino.h
    arduino-esp32   variants/XIAO_ESP32C3/pins_arduino.h
    seeed-nrf52     variants/Seeed_XIAO_nRF52840/variant.{h,cpp}
    seeed-samd      variants/XIAO_m0/variant.{h,cpp}
    silabs-arduino  variants/xiao_mg24/{pins_arduino.h,arduino_variant.cpp}

Nothing is vendored. `--fetch` clones each blobless and sparse into
`third_party/bsp/`, which is git-ignored, the same fetch-don't-vendor trade
`tools/get_board_sources.py` makes for the CAD -- and which
`tools/get_seeed_hardware.sh` argued for before it was retired. What is extracted is a pin
number -- a fact about a piece of hardware, not an expression of the package
that recorded it -- and every report names the file and the short revision it
came from, so the claim can be checked rather than believed.

## The three traps

**A label is not a number.** On the RP2040 and ESP32 cores an Arduino pin
number *is* the GPIO: `static const uint8_t D6 = (0u);` means GPIO0. On the
nRF52840, SAMD21 and EFR32MG24 cores it is an index into the core's own table:
`static const uint8_t D6 = 6;` means `g_ADigitalPinMap[6]`, which is 43, which
is P1.11. A reader that took the first form for the second would emit `D6 -> 6`
for a XIAO nRF52840 and look entirely successful doing it. Hence two readers,
`read_flat_pins` and `read_indexed_pins`, and a per-board choice between them.

**Packages disagree, and disagreement is data.** `agree()` returns a pin only
when every package covering the board names the same one; otherwise the pad
stays null and the report records each rival claim beside its file. Averaging,
or preferring a package, would silently pick a winner. Measured on the
revisions `--list` prints, nothing currently disagrees -- worth knowing, and
not the same as the mechanism being untested.

**A pad no package covers stays null.** `3V3_OUT`, `VBUS`, `GND`, `EN`, `PAD`
and the SWD pads are not GPIOs, and `SAMD11_SWDIO` belongs to the other chip
on the board. The existing null is honest and this tool leaves it alone.

## Why only `D<n>`, and extras by name

A board-support package defines far more than pads: `SDA`, `PIN_SPI0_SCK`,
`LED_BUILTIN`, `PIN_VBAT`. Most are alternate functions of a pin already named
`D<n>`, so sweeping them in adds nothing. Some are worse than nothing:
`PIN_VBAT` on the XIAO nRF52840 is P0.31, the GPIO that *senses* the battery
pad through a divider -- it is not the pad silkscreened `VBAT`, and writing it
there would wire a battery terminal to an ADC input. So the readers keep
`D<n>`, and every other label is opted into by name in `BOARDS`, one board at
a time. Today that is `NFC1` and `NFC2` on the XIAO nRF52840, which genuinely
are P0.09 and P0.10.

## Where the answer goes (OH-160)

From OH-26 (2026-08-25) to OH-160 the report above was written and nothing
read it: `webui/api.py` fills a pad's `chip_pin` from the board MODULE's
`PIN_NAMES`, and only `atmega328p.py` and `samd21.py` had one. So the same
resolution now lands in two places, both generated, and a test holds them
equal:

**The board module.** `--write-headers` rewrites a `HEADER` block between two
markers in every `webui/boards/<chip>.py` that carries them -- label -> GPIO
number, with the packages and revisions it was read from in the block's own
comment. The module derives `PIN_NAMES` from it and reads levels through it,
which is the shape `samd21.py` established by hand: one table, so a label
cannot mean one pin in a register read and another in a tooltip. The block is
emitted only for chips whose vendor publishes a flat number; SAMD21's `PA02`
has none, so its module keeps its own `(group, bit)` table and this generator
refuses to write one.

**The board file.** `--write-boards` adds `chip_pin` and `chip_index` to every
pad of every registered `webui/boards/*.json`, a `why_null` on every pad that
resolves to nothing, a `pin_source` on every pad that resolves (`own`: read from
files about this board; `family`: only from other boards carrying the same
part, OH-173), and a `pindefs` object naming the packages. **`pin` stays
null**, because that field means something else: `webui/pinmap.py` defines it
as the rcontrol pin index of a PICSimLab board, 1..99, and no PICSimLab board
exists for any XIAO. Writing a GPIO number there would be a different fact in
a field that already has one -- and on a XIAO RP2040 `D6` is GPIO0, which that
field's own validator refuses.

`tools/import_board.py` regenerates the geometry from the vendor's CAD and
writes `pin: null` and a fresh `assumption` of its own; run `--write-boards`
after it, and `test_the_committed_board_files_match_the_generator` names the
file that was not.

## Usage

    python tools/import_pindefs.py --fetch                # ~70 MB, git-ignored
    python tools/import_pindefs.py --list                 # boards and sources
    python tools/import_pindefs.py XIAO-RP2040-DIP        # one board's report
    python tools/import_pindefs.py --all -o pindefs.json  # every board
    python tools/import_pindefs.py --all --summary        # counts, computed
    python tools/import_pindefs.py --emit-header ESP32-C3 # the module block
    python tools/import_pindefs.py --write-headers        # into every marked module
    python tools/import_pindefs.py --write-boards         # into every board file
    python tools/import_pindefs.py --pico-variants        # arduino-pico, three ways (OH-181)
"""

from __future__ import annotations

import argparse
import collections
import dataclasses
import functools
import hashlib
import json
import pathlib
import re
import shlex
import subprocess
import sys
import textwrap
import typing

try:
    from tools import board_manifest, board_sources, eagle, kicad
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from tools import board_manifest, board_sources, eagle, kicad

REPO = pathlib.Path(__file__).resolve().parents[1]
BSP_DIR = REPO / "third_party" / "bsp"
BOARDS_DIR = REPO / "webui" / "boards"


class PindefError(Exception):
    """A board-support package could not be turned into a label -> pin map."""


# --------------------------------------------------------------------------
# What a pin is
# --------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class ChipPin:
    """One pin of the MCU, as the chip's own documentation names it.

    `name` is the answer: `GPIO0`, `P1.11`, `PA02`, `PC0`.

    `index` is a flat integer, and is present only where the chip's own vendor
    publishes one. RP2040, RP2350 and the ESP32 parts number their GPIOs flat.
    The nRF52840 Arduino core publishes the 32-per-port encoding its own API
    takes. SAMD21, EFR32MG24 and the nRF54L parts have no flat numbering at
    all -- an nRF54L15's P0 is five pins wide, so 32-per-port arithmetic would
    produce a number appearing in no Nordic document -- and there `index`
    stays None rather than being invented.
    """

    name: str
    index: int | None = None


PinNaming = typing.Callable[[str, int], ChipPin]

_GPIO_BANK = re.compile(r"^gpio(\d+)$")
_PORT_LETTER = re.compile(r"^(?:gpio|port)([a-z])$")


def flat_gpio(controller: str, offset: int) -> ChipPin:
    """RP2040, RP2350, ESP32: one flat GPIO space, 32 per Zephyr bank.

    `&gpio0 26` is GPIO26; `&gpio1 11` on an ESP32-S3 is GPIO43, which is
    exactly what arduino-esp32 writes for `D6`.
    """
    bank = _GPIO_BANK.match(controller)
    if not bank:
        raise PindefError(f"expected a numbered gpio controller, got {controller!r}")
    number = int(bank.group(1)) * 32 + offset
    return ChipPin(f"GPIO{number}", number)


def nordic_flat_pin(controller: str, offset: int) -> ChipPin:
    """nRF52840: `&gpio1 11` is P1.11, and its Arduino core calls that pin 43."""
    bank = _GPIO_BANK.match(controller)
    if not bank:
        raise PindefError(f"expected a numbered gpio controller, got {controller!r}")
    port = int(bank.group(1))
    return ChipPin(f"P{port}.{offset:02d}", port * 32 + offset)


def nordic_port_pin(controller: str, offset: int) -> ChipPin:
    """nRF54L15 and nRF54LM20A: `&gpio2 8` is P2.08, and there it stops.

    No flat index. These parts' ports are not 32 pins wide -- P0 on an
    nRF54L15 has five -- so the arithmetic that is right for the nRF52840
    would be a fabrication here.
    """
    bank = _GPIO_BANK.match(controller)
    if not bank:
        raise PindefError(f"expected a numbered gpio controller, got {controller!r}")
    return ChipPin(f"P{int(bank.group(1))}.{offset:02d}")


def microchip_port_pin(controller: str, offset: int) -> ChipPin:
    """SAMD21: `&porta 2` is PA02, zero-padded as Microchip writes it."""
    port = _PORT_LETTER.match(controller)
    if not port:
        raise PindefError(f"expected a lettered port controller, got {controller!r}")
    return ChipPin(f"P{port.group(1).upper()}{offset:02d}")


def silabs_port_pin(controller: str, offset: int) -> ChipPin:
    """EFR32MG24: `&gpioc 0` is PC0, unpadded as Silicon Labs writes it."""
    port = _PORT_LETTER.match(controller)
    if not port:
        raise PindefError(f"expected a lettered port controller, got {controller!r}")
    return ChipPin(f"P{port.group(1).upper()}{offset}")


# --------------------------------------------------------------------------
# Reading Zephyr
# --------------------------------------------------------------------------

#: `gpio-map-mask` and `gpio-map-pass-thru` are not matched: each is followed
#: by `-`, not by `=`, so the first hit is the nexus itself.
_GPIO_MAP = re.compile(r"gpio-map\s*=\s*(.*?);", re.S)

#: `<0 0 &gpio0 26 0>,  /* D0 */` -- cell, flags, controller, offset, flags,
#: and the trailing comment each row is annotated with.
_MAP_ENTRY = re.compile(
    r"<\s*(\d+)\s+\d+\s+&([A-Za-z0-9_]+)\s+(\d+)\s+\w+\s*>\s*[,;]?"
    r"(?:[ \t]*/\*\s*(\S+)[^*]*\*/)?"
)


def read_zephyr_connector(texts: tuple[str, ...], *, naming: PinNaming) -> dict[str, ChipPin]:
    """Read a `seeed_xiao_connector.dtsi` gpio nexus into label -> pin.

    The `seeed,xiao-gpio` binding makes the first cell the XIAO connector
    index, so `D<cell>` is definitional rather than read out of the comment.
    The comment is still checked against it: every board file annotates every
    row, and a file disagreeing with itself is worth stopping on.
    """
    (text,) = texts
    block = _GPIO_MAP.search(text)
    if not block:
        raise PindefError(
            f"no `gpio-map = ...;` in a {len(text)}-byte connector file; "
            f"it starts {text[:80]!r}"
        )
    pins: dict[str, ChipPin] = {}
    for cell, controller, offset, comment in _MAP_ENTRY.findall(block.group(1)):
        label = f"D{cell}"
        if comment and comment != label:
            raise PindefError(
                f"connector cell {cell} is commented {comment!r}; the "
                f"seeed,xiao-gpio binding makes cell 0 the D number, so this "
                f"file disagrees with itself"
            )
        pins[label] = naming(controller, int(offset))
    if not pins:
        raise PindefError(f"gpio-map parsed to no entries: {block.group(1)[:120]!r}")
    return pins


# --------------------------------------------------------------------------
# Reading Arduino cores
# --------------------------------------------------------------------------

_C_DEFINE = re.compile(
    r"^[ \t]*#define[ \t]+([A-Za-z_]\w*)[ \t]+\(?\s*(\d+)\s*[uUlL]*\s*\)?[ \t]*(?://.*)?$",
    re.M,
)
_C_CONST = re.compile(
    r"^[ \t]*static[ \t]+const[ \t]+uint8_t[ \t]+([A-Za-z_]\w*)\s*=\s*"
    r"\(?\s*(\d+)\s*[uUlL]*\s*\)?\s*;",
    re.M,
)

_D_LABEL = re.compile(r"^D\d+$")


def read_c_pin_constants(text: str) -> dict[str, int]:
    """Every integer pin constant in a `pins_arduino.h` or `variant.h`.

    The two spellings in use are `#define D0 (0u)` and
    `static const uint8_t D0 = (26u);`. A constant defined in terms of another
    constant -- `#define PIN_LED (LED_RED)` -- is not resolved and not
    returned; nothing this tool needs is written that way.
    """
    found: dict[str, int] = {}
    for pattern in (_C_DEFINE, _C_CONST):
        for name, value in pattern.findall(text):
            found.setdefault(name, int(value))
    return found


def select_labels(constants: dict[str, int], extras: tuple[str, ...]) -> dict[str, int]:
    """Keep `D<n>`, plus exactly the extras a board's registry entry names.

    The module docstring argues why this is an allowlist and not a sweep:
    `PIN_VBAT` on a XIAO nRF52840 is the ADC that senses the battery pad, not
    the pad.
    """
    wanted = {label: value for label, value in constants.items() if _D_LABEL.match(label)}
    for extra in extras:
        # Three spellings, because the packages use all three for one thing:
        # seeed-nrf52 writes `PIN_NFC1`, arduino-pico `PIN_LED`, and
        # arduino-esp32 `LED_BUILTIN` -- Arduino's own name for the board LED,
        # which arduino-pico defines too but as an alias of `PIN_LED`, and an
        # alias is not a number, so on that core it is the `PIN_` spelling
        # that carries the value.
        spellings = (extra, f"PIN_{extra}", f"{extra}_BUILTIN")
        for spelling in spellings:
            if spelling in constants:
                wanted[extra] = constants[spelling]
                break
        else:
            raise PindefError(
                f"{extra!r} is registered as an extra label, but the file "
                f"defines none of {list(spellings)} as an integer. It defines "
                f"{sorted(constants)[:12]}..."
            )
    if not wanted:
        raise PindefError(
            f"no D<n> constants among the {len(constants)} found: "
            f"{sorted(constants)[:12]}..."
        )
    return wanted


def read_flat_pins(texts: tuple[str, ...], *, extras: tuple[str, ...] = ()) -> dict[str, ChipPin]:
    """arduino-pico and arduino-esp32: the Arduino pin number *is* the GPIO."""
    (text,) = texts
    return {
        label: ChipPin(f"GPIO{number}", number)
        for label, number in select_labels(read_c_pin_constants(text), extras).items()
    }


def read_chip_pins(
    texts: tuple[str, ...], *, labels: tuple[str, ...]
) -> dict[str, ChipPin]:
    """Labels the SILICON fixes, read from every variant of the same chip.

    **The one reader that looks outside the board's own package files, and the
    reason it is safe is the reason it exists.** `MTMS` on an ESP32-S3 is an
    IO_MUX function of the part: no board can move it, and Seeed's own
    `XIAO_ESP32S3` variant does not name it because a board variant lists what
    the BOARD chose. So the evidence is every variant of that chip, and the
    agreement between them is the check.

    Measured 2026-09-06 across every variant `boards.txt` maps to a chip:

        esp32s3   MTMS 42  MTDI 41  MTDO 40  MTCK 39   5 variants, agree
                  USB_DN 19  USB_DP 20                 5 variants, agree
        esp32     MTMS 14  MTDI 12  MTDO 15  MTCK 13   2 variants, agree

    **What this test does NOT establish, and a review was right to press it.**
    Unanimity does not separate a pin the silicon fixes from a pin every board
    in the sample happens to wire alike. Measured across the same 158 esp32s3
    variants: `RST_LoRa` is 12 in all nine that define it, `DIO0` is 14 in all
    ten, and `WS_LCD_R5` is 42 in all seven -- the same number as `MTMS`.
    Those are Heltec's and Waveshare's board wiring, unanimous because
    same-vendor variants copy one another.

    So the agreement is a CONSISTENCY CHECK and not a proof. What keeps the
    six labels below correct is that they were checked against the part's
    IO_MUX table and then opted in BY NAME: nothing is swept in by pattern,
    and the allowlist is the safeguard. This function's job is to catch a
    typo or a revision that moved one of them, which it does.

    **The five are not five independent statements, and a first draft of this
    comment said they were.** It claimed the files "share no text". Measured:
    `XIAO_ESP32S3_Plus` and `uPesy_esp32s3_basic` share 27 of the smaller
    file's 67 non-blank lines, and three of the five write the JTAG block
    character-identically as `static const uint8_t MTCK = 39;`. So it is two
    distinct spellings across five files, and one of the five is Seeed's own
    sibling board, which is not independent evidence about a XIAO at all.

    What is worth leaning on is narrower: `esp32s3usbotg` is Espressif's own
    development kit, so one of the two spellings comes from the company that
    makes the silicon. That is the strongest thing here. **OH-26's first trap is the opposite
    case**: `D6` is GPIO0 on an RP2040 and GPIO21 on an ESP32-C3, which is two
    chips, and a label a board chooses would show exactly the scatter these do
    not show.

    **A disagreement raises rather than resolving to a majority.** For a pin
    the silicon fixes there is no such thing as two right answers, so variants
    that differ mean the label is not silicon-fixed after all and the caller
    has opted in the wrong one. Every label here is named explicitly for that
    reason -- nothing is swept in by pattern.
    """
    #: Below this, "they all agree" is a sentence about one file. A single
    #: variant defining a label used to resolve it outright, which is not
    #: agreement at all -- 742 of this chip's 926 unanimous labels are defined
    #: by exactly one variant.
    minimum = 3
    seen: dict[str, dict[int, int]] = {}
    for text in texts:
        for label, number in read_c_pin_constants(text).items():
            if label in labels:
                seen.setdefault(label, {})
                seen[label][number] = seen[label].get(number, 0) + 1
    pins: dict[str, ChipPin] = {}
    for label, counts in seen.items():
        if sum(counts.values()) < minimum:
            raise PindefError(
                f"{label} is defined by only {sum(counts.values())} variant(s) "
                f"of this chip; below {minimum} there is no agreement to read, "
                f"and a label opted in here is one somebody has checked "
                f"against the part's own pin table"
            )
        if len(counts) > 1:
            raise PindefError(
                f"{label} is opted in as a pin the silicon fixes, but the "
                f"variants of this chip disagree: {dict(sorted(counts.items()))} "
                f"(value -> how many variants). A pin a board can move is not "
                f"one this reader may answer for"
            )
        (number,) = counts
        pins[label] = ChipPin(f"GPIO{number}", number)
    return pins


#: A net name that carries the pin beside the label. Seeed write these four
#: ways in one directory -- `GPIO4{slash}MTMS`, `Boot{slash}GPIO28`,
#: `MTMS_GPIO2_ADC1_CH1`, `P1.02{slash}NFC1` -- so the pin is found as a token
#: rather than by position, and `{slash}` is KiCad's escape for `/`.
#: `(net 3 "NAME")` in KiCad 8 and `(net "NAME")` in KiCad 10, which Seeed
#: used for the nRF54LM20A. One expression rather than a version check,
#: because the number is the only difference and nothing here wants it.
_NET_NAME = re.compile(r'\(net (?:\d+ )?"([^"]*)"\)')

#: What a pad function looks like when it names a pin of the part: Espressif
#: and Raspberry Pi number flatly, Silicon Labs and STMicroelectronics by port
#: and pin (ST's run to port H, since Seeed's STM32C5 puts `D8` on `PE2`),
#: Nordic by port and bit.
#:
#: **Anchored at the start and not at both ends**, because Nordic's newer
#: footprints append the ball: the nRF54LM20A writes `P1.01/NFC1_J6` and
#: `P0.00_K3` where the nRF54L15 writes `P1.01`. A pattern anchored at both
#: ends matched neither, so `read_seeed_traced` on that file returned nothing
#: at all while citing it as a source -- 2.4 MB read to say nothing, and no
#: test noticing.
#:
#: The start still has to BE the pin: `SWDIO_G2` does not begin with one, so
#: it is refused as it should be. A pad outside the part's numbering --
#: `SWDIO`, `XIN`, `IOVDD` -- has no pin number to report, and that is the
#: distinction this makes.
#:
#: **It is the decision of what may be a `HEADER` row, and it is made where
#: the answer lands** (OH-172 slice 2). `read_seeed_traced` used to apply it
#: and drop the rest, so a pad on the MG24's `RESET` named nothing although
#: its copper says which pin it reaches. The tracer now reports that pin as a
#: caption, and `header_table` and the board file's unnumbered sentence ask
#: this pattern, because no level is read through a pin it does not take.
#: **Failing it says only that the name is no pin spelling read here**, not
#: that the pad is no GPIO: an ESP32's `MTMS` pad is GPIO4. So the board file
#: says what is known -- the footprint's name, with no GPIO number -- and the
#: tracer refuses a caption on a net whose own name carries a pin.
_CHIP_PIN_NAME = re.compile(r"^(GPIO\d+|P[A-H]\d{1,2}|P\d\.\d{1,2})(?:[/_]|$)")

#: A pad function that names a GPIO and another function in one word, as ST's
#: `PH2-BOOT0` does for the STM32C5's boot pad. In ST's naming that is GPIO PH2
#: shared with BOOT0, but nothing here has read ST's pin table for the part, so
#: it is a caption and not taken as `PH2`; `_CHIP_PIN_NAME` does not match it.
_GPIO_JOINED = re.compile(r"^P[A-H][0-9]{1,2}-[A-Za-z]")

_PIN_TOKEN = re.compile(r"^(?:GPIO(\d+)|P(\d)\.(\d+))$")


def read_seeed_net_names(
    texts: tuple[str, ...], *, labels: tuple[str, ...]
) -> dict[str, ChipPin]:
    """Labels the VENDOR names beside their pin, in their own board file.

    **The strongest source in this tree for these pads, and the only one that
    is per board.** Seeed's KiCad projects name a net for what it carries, and
    where a pad is both a header label and a chip pin the name says both:

        GPIO4{slash}MTMS        the C6's MTMS is GPIO4
        MTMS_GPIO2_ADC1_CH1     the C5's MTMS is GPIO2
        P1.02{slash}NFC1        the nRF54L15's NFC1 is P1.02

    The C5 and the C6 disagreeing about MTMS is not a fault: they are
    different chips, which is OH-26's first trap, and this reader answers per
    board so it never has to generalise. That is why it is preferred over
    `arduino_chip`, which infers from a chip's other boards.

    A net is used only when the label appears as a whole token and exactly one
    pin token sits beside it. Two pin tokens, or none, and the label is left
    for another source: `BOOT` on the C6 is a net called simply `BOOT`, which
    names no pin and is correctly not answered here.
    """
    wanted = {label.upper() for label in labels}
    found: dict[str, dict[str, ChipPin]] = {}
    for text in texts:
        for raw in set(_NET_NAME.findall(text)):
            parts = [p for p in re.split(r"\{slash\}|/|_", raw) if p]
            tokens = [p.upper() for p in parts]
            hit = wanted & set(tokens)
            if not hit:
                continue
            pins = [m for m in (_PIN_TOKEN.match(p) for p in parts) if m]
            if len(pins) != 1:
                continue
            gpio, port, bit = pins[0].groups()
            pin = (ChipPin(f"GPIO{gpio}", int(gpio)) if gpio is not None
                   else ChipPin(f"P{port}.{bit}", None))
            for label in hit:
                found.setdefault(label, {})[raw] = pin
    pins: dict[str, ChipPin] = {}
    for label, byname in found.items():
        distinct = {pin for pin in byname.values()}
        if len(distinct) > 1:
            raise PindefError(
                f"{label} appears on {len(byname)} nets naming different pins "
                f"({sorted(byname)}); the board file is saying two things and "
                f"a reader must not choose between them"
            )
        pins[label] = next(iter(distinct))
    return pins


def _footprints(text: str) -> list[tuple[str, dict[str, list[str]]]]:
    """Every footprint as `(value, {net: [pad function, ...]})`.

    Keyed on the value rather than the reference, because a reference is a
    position on a board and a value is the part: `EFR32MG24B220F1536IM48-B`
    says which chip this is and `U5` does not.
    """
    out = []
    for block in re.split(r"\n\t\(footprint ", text)[1:]:
        value = re.search(r'\(property "Value" "([^"]*)"', block)
        by_net: dict[str, list[str]] = {}
        for pad in re.finditer(r'\(pad "[^"]*"[^\n]*(?:\n(?!\t\t\(pad ).*)*', block):
            chunk = pad.group(0)
            function = re.search(r'\(pinfunction "([^"]*)"', chunk)
            net = _NET_NAME.search(chunk)
            if function and net:
                by_net.setdefault(net.group(1), []).append(function.group(1))
        out.append((value.group(1) if value else "", by_net))
    return out


def _last_part(net: str) -> str:
    """The part of a net's name a label is compared with when the label ENDS
    the name: `SWDIO` of `a{slash}SWDIO`, which is how most boards write it."""
    return net.replace("{slash}", "/").rsplit("/", 1)[-1].upper()


def _first_part(net: str) -> str:
    """The part a label is compared with when the label LEADS the name
    (OH-231): Seeed's XIAO STM32C5 writes `D0{slash}A0{slash}PA0` and
    `SWDIO{slash}PA13`, the label, then the functions, then the pin."""
    return net.replace("{slash}", "/").split("/")[0].upper()


def read_seeed_traced(
    texts: tuple[str, ...], *, part: str, labels: tuple[str, ...],
    nets: dict[str, str] | None = None,
) -> dict[str, ChipPin | Traced]:
    """`_follow_nets` for a board whose labels END its net names."""
    return _follow_nets(texts, part=part, labels=labels, nets=nets,
                        compared=_last_part)


def read_seeed_traced_leading(
    texts: tuple[str, ...], *, part: str, labels: tuple[str, ...],
    nets: dict[str, str] | None = None,
) -> dict[str, ChipPin | Traced]:
    """`_follow_nets` for a board whose labels LEAD its net names (OH-231).

    Two thin readers and one body, and not one reader with a flag: the two
    differ in nothing but which part of a net's name is compared with the
    label, so that comparison is the one thing each supplies and the part's
    single match, the refusals, the captions and `nets` are `_follow_nets`'s.
    """
    return _follow_nets(texts, part=part, labels=labels, nets=nets,
                        compared=_first_part)


def _follow_nets(
    texts: tuple[str, ...], *, part: str, labels: tuple[str, ...],
    nets: dict[str, str] | None, compared: typing.Callable[[str], str],
) -> dict[str, ChipPin | Traced]:
    """Follow a pad's net to the board's own MCU and read that pad's function.

    `compared` is the part of a net's name the label is matched against: the
    last (`read_seeed_traced`) or the first (`read_seeed_traced_leading`). The
    pin is read from the MCU's pad on the net either way, never from the name.

    **For labels the net name does not spell out.** Seeed name a net `SWDIO`
    and leave the pin to the footprint, so the answer is one hop away: find
    the net, find the MCU's pad on it, and that pad's own function names the
    pin. On the XIAO MG24 it gives `SWDIO` -> `PA02` and `SWCLK` -> `PA01`,
    ordinary GPIOs of that part.

    **Which footprint is the MCU matters more here than anywhere else on this
    ticket, because these boards carry two.** The MG24 has an
    `ATSAMD11D14A-UUT` beside its `EFR32MG24...`, and that SAMD11 is the
    on-board debugger -- its pads sit on nets with the very same names, and
    its own `PA02` is a different pin of a different chip. Matching the part's
    value string is what keeps the debugger out of a field that means "a pin
    of this board's MCU".

    **A net on exactly one pad of the part, a pad its footprint gives no GPIO
    number, is named by that pad** (OH-172 slice 2): the MG24's
    `~{MG24_RESET}` reaches its `RESET`, so `MG24_EN` gets
    `ChipPin("RESET", None)`, the pad's own function verbatim. It is a
    caption and never a `HEADER` row -- `_CHIP_PIN_NAME` decides that in
    `header_table`. A net on two or more such pads -- the MG24's `GND`, on
    `RFVSS`, `VREFN`, `CREGVSS` and `PAD` -- names none of them, because
    choosing one would be a guess. **No GPIO number is all it says**: an
    ESP32's `MTMS` pad is GPIO4, so a net whose own name carries a pin is
    refused rather than captioned, and so is a label two nets answer
    differently, or a net on a GPIO and another pad.

    **A label that is on no net of the part at all raises instead of
    resolving to nothing.** Those two silences used to be one: the first is
    the silicon saying it has no GPIO number for this pad, the second is a
    citation naming something that is not there, and only the first is a
    fact.

    **`nets` is for a pad whose net is not named for it** (OH-224): label to
    the net its pad lands on, traced from there exactly as a named net is.
    Seeed bring some pads out on underside test points whose nets are named
    for what they carry -- the MG24's `MG24_EN` lands on `~{MG24_RESET}` --
    so no reading of the net names joins the two. The join is by position,
    against the footprint in the other vendor tree, and it is held by
    `test_the_mg24_and_nrf54l15_underside_pads_land_on_the_nets_the_registry_traces`,
    which reads both files; what the pad reaches is still read here, never
    typed. A net named here that reaches no pad of the part raises, as an
    absent named net does, and so does a label given both ways.

    **A pin found by a net from `nets` comes back `Traced`**, carrying that
    net, so the report `board_report` prints cites the net beside the file
    and its digest. A net named for its label says which pad it is by its
    name; a typed one does not, and the board file has no per-pad field to
    say it in.
    """
    nets = nets or {}
    both = sorted(set(labels) & set(nets))
    if both:
        raise PindefError(
            f"{both} given both in `labels` and in `nets`; a label is traced "
            f"by the net named for it or by the net `nets` gives it, and "
            f"following both keeps whichever was read last"
        )
    pins: dict[str, ChipPin | Traced] = {}
    for text in texts:
        matched = [(value, by_net) for value, by_net in _footprints(text)
                   if part in value]
        if not matched:
            raise PindefError(
                f"no footprint in this board file has {part!r} in its value, "
                f"so which of its parts is the MCU is not established and "
                f"nothing may be traced to it"
            )
        # **More than one match is refused, and that is the half that matters.**
        # Refusing zero is easy; a `part` loose enough to catch two footprints
        # is the dangerous case, because these boards carry a second
        # microcontroller on the same nets. `part="A"` on the MG24 matches both
        # the EFR32MG24 and the ATSAMD11, and a last-one-wins loop answered
        # SWCLK with the DEBUGGER's PA03 without a word. Every other reader in
        # this file raises on ambiguity; this one used to resolve quietly.
        if len(matched) > 1:
            raise PindefError(
                f"{part!r} matches {len(matched)} footprints on this board "
                f"({sorted(value for value, _ in matched)}); it must name one "
                f"part, because a board carrying two microcontrollers puts "
                f"them on nets with the same names"
            )
        mine = [by_net for _, by_net in matched]
        for label in (*labels, *nets):
            wanted = label.upper()
            reached = False
            # **Every net's answer, gathered before one is kept** (OH-172
            # slice 2's review). Two nets whose last part is the label's name
            # used to overwrite each other, the last read winning, so a
            # caption could replace a GPIO without a word.
            answers: dict[str, ChipPin] = {}
            for by_net in mine:
                for net, functions in by_net.items():
                    plain = compared(net)
                    if (net != nets[label]) if label in nets else (plain != wanted):
                        continue
                    reached = True
                    named = {match.group(1) for match in
                             (_CHIP_PIN_NAME.match(one) for one in functions)
                             if match}
                    if len(named) > 1:
                        raise PindefError(
                            f"{label} reaches {sorted(named)} on this part, so "
                            f"the board file names more than one pin for one "
                            f"pad and a reader must not choose between them"
                        )
                    if named:
                        one = next(iter(named))
                        # **A GPIO and another pad on one net is refused**, as
                        # `_trace` refuses it. The GPIO used to win, and the
                        # board file never said the other pad was there.
                        others = sorted({fn for fn in functions if not _CHIP_PIN_NAME.match(fn)})
                        if others:
                            raise PindefError(
                                f"{label}'s net {net!r} reaches the {part}'s {one} "
                                f"and also its {others}, so one pad would name a "
                                f"GPIO and drop what sits beside it on the same net"
                            )
                        # **The flat index, where the part has one.** This used
                        # to pass `None` always: right for `PA02` and `P1.01`,
                        # which no vendor numbers flatly, and wrong for
                        # `GPIO9`. `render_header` refuses an entire chip whose
                        # pin has a name and no index, so the C6's BOOT would
                        # have made `--write-headers` raise for every ESP32-C6
                        # board rather than skip one pad. `_PIN_TOKEN` already
                        # knew how to tell the two apart.
                        token = _PIN_TOKEN.match(one)
                        flat = token.group(1) if token else None
                        answers[net] = ChipPin(one, int(flat) if flat is not None else None)
                    elif len(functions) == 1:
                        # One pad, counted as a pad because `_footprints`
                        # keeps no pad number: a pin split into two pads, or a
                        # rail on two `VDD` pads, reads as two and is named by
                        # neither.
                        #
                        # **A pad with no GPIO number is not proved to be no
                        # GPIO** (OH-172 slice 2's review). Espressif name a
                        # strapping or JTAG pad by its function: the C6's net
                        # `GPIO4{slash}MTMS` reaches the pad its footprint
                        # calls `MTMS`, which is GPIO4. Where the net's own
                        # name carries a pin, the label is refused rather than
                        # answered from the name: this reader takes pins from
                        # copper, and `read_seeed_net_names` is the one that
                        # reads names.
                        stated = sorted({word for word in re.split(r"\{slash\}|/|_", net)
                                         if _CHIP_PIN_NAME.match(word)
                                         or _NAMED_GPIO.fullmatch(word)})
                        if stated:
                            raise PindefError(
                                f"{label}'s net {net!r} is named for {stated} and "
                                f"reaches the {part}'s pad {functions[0]!r}, which "
                                f"its footprint gives no GPIO number. This tracer "
                                f"takes a pin from copper and never from a name, and "
                                f"a pad named for its function can be a GPIO -- an "
                                f"ESP32-C6's MTMS is GPIO4 -- so the label is "
                                f"refused: read it off the net names with "
                                f"`seeed_pcb` instead"
                            )
                        answers[net] = ChipPin(functions[0], None)
            if len(set(answers.values())) > 1:
                raise PindefError(
                    f"{label} is answered by more than one net of the {part}, "
                    f"differently: { {net: pin.name for net, pin in sorted(answers.items())} }; "
                    f"the board file is saying two things and a reader must not "
                    f"choose between them"
                )
            if answers:
                net, pin = next(iter(answers.items()))
                pins[label] = (
                    Traced(pin, f"the net {net!r}, joined to this pad by "
                                f"position, reaches the {part}'s {pin.name}")
                    if label in nets else pin)
            # **Two different silences, and only one of them is a fact.**
            # A label that REACHES this part on pads that are not pin names
            # is a fact about the silicon: one such pad is named above as a
            # caption, `SWDIO_G2`, and several resolve to nothing. A label
            # that is on no net of this part at all says nothing about
            # silicon -- it is a citation naming something that is not
            # there, and it used to return the same empty answer as the real
            # fact.
            #
            # Measured on the nRF54LM20A, which asked for four: `SHPHLD` is a
            # pin of the board's nPM1300 and never was on the MCU, and
            # `nRF54_RST`'s net is `~{nRF54_RESET}`. Both were answered
            # correctly in words while still being asked for here, so the
            # request could not fail however wrong it got. The cost is not
            # those two: if a vendor revision renamed `MG24.kicad_pcb`'s
            # `SWDIO` net, the MG24's `PA02` and `PA01` would vanish exactly
            # this quietly and the pads would fall back to a generic null.
            if not reached:
                on = f", given the net {nets[label]!r} in `nets`," if label in nets else ""
                raise PindefError(
                    f"{label!r}{on} is on no net of the {part} footprint in this "
                    f"board file, so there is nothing to trace to. A label "
                    f"traced here must reach this part: a pad that reaches it "
                    f"and is not a GPIO is a fact about the silicon, but a net "
                    f"that is absent is a citation that names nothing"
                )
    return pins


_SYMBOL = re.compile(r'^\t\(symbol "([^"]+)"', re.M)
_SYMBOL_PIN_NAME = re.compile(r'\(name "([^"]*)"')
#: KiCad's second place to put a pin's function. A symbol may publish
#: `(alternate "PA13" ...)` beside a pin whose `(name ...)` is plain, and the
#: sweep below asserts what the board file says about the WHOLE library, so a
#: name it cannot see is a way past the alarm. This file has zero of them
#: today -- measured, which is why nothing resolves from one and why the
#: sweep only has to refuse them.
_SYMBOL_ALTERNATE = re.compile(r'\(alternate "([^"]*)"')


def read_symbol_pin_names(
    texts: tuple[str, ...], *, symbol: str, labels: tuple[str, ...]
) -> dict[str, ChipPin]:
    """A pad whose name in the vendor's schematic symbol also names its pin.

    **The only source there was for the one board nothing else covered.** No
    board-support package this tool fetches covers a STM32C5 XIAO (Seeed's own
    Zephyr board for it, in platform-seeedboards, is unread: OH-231), so every
    one of its 35 pads was null -- and two of them were null while Seeed's own symbol
    library called them `SWDIO/PA13` and `SWCLK/PA14`. A pad reported as "a
    gap in what the vendor has published" when the vendor has published it is
    the report being wrong, not the board being unknowable.

    Two pads of 582 across the catalogue. It reaches nothing another source
    would have: measured over all twenty symbols, `SWDIO/PA13` and
    `SWCLK/PA14` are the only names in the library that name a pin at all.

    **What the other nineteen carry is not `D0` through `D15`**, which is
    what this paragraph said until a review swept them. They run `D0` through
    `D27`, and 51 of their names are not a bare `Dn` -- pads and supplies
    (`3V3_OUT`, `VBUS`, `VBAT`, `BAT`, `VIN`, `EN`, `PAD`), functions
    (`NFC1`, `SHPHLD`, `USER_LED`, `MTMS`, `SWDIO`, `USB_DN`, `MG24_EN`,
    `54L15_TX20`), and on `XIAO-Add-On-Plus` nine pins named `"15"` through
    `"23"`. Nine of the 51 are compounds like `D15/MTMS` whose
    `alternatives()` do include a `Dn`, so "not a bare `Dn`" is the accurate
    form and "not `Dn` at all" was not. The half that is load-bearing is the
    other one, and it is the half that is checked: none of them names a pin.

    Keyed on the LABEL half and not the whole name, because `resolve` matches
    a pad through `alternatives`, which splits `SWDIO/PA13` into its two
    names. A dict keyed `SWDIO/PA13` would have matched no pad at all.

    **Every pin of the symbol is swept, not only the opted-in ones**, and a
    pin naming a pin that nobody opted in is refused. The board file's
    `assumption` used to tell a reader this CAD names a pin beside those pad
    names "and beside no others", and until this swept the whole symbol that
    half of the sentence was a hand-check written into generated prose. The
    sweep is what made it a claim the tool stands behind; the sentence was
    then narrowed twice more, to the spellings actually recognised and to
    THIS symbol rather than the whole library, for the reasons below.

    **The sweep recognises a pin by `_CHIP_PIN_NAME`, and that is the exact
    strength of the alarm.** Its branches are `GPIO\\d+`, `P[A-H]\\d{1,2}` and
    `P\\d\\.\\d{1,2}`. Republish this library naming a pin in one of those and
    the generator stops; name one in any other spelling and it goes past.
    (It stopped at port D until OH-231, when Seeed's own STM32C5 board file
    put `D8` on `PE2`; this sweep is no longer what that board file rests
    on, but it is kept, and tested, as the reader it was.)

    **Retracted from this paragraph, twice over.** It claimed "this same
    STM32 part has ports E through H", then a correction claimed "`P100`
    appears nowhere in this tree". Both were written rather than read, and
    the second was wrong about the first in a way worth keeping:

      - The STM32C5's ports really are unsourced here. `PA13` and `PA14` are
        its only pin names in the tree, and Seeed's document folder has no
        STM32 among its boards. (A draft said "eleven XIAOs". There are
        eleven `SeeedStudio_XIAO_*` directories and one is an expansion
        board, so the count was decoration and wrong in a paragraph whose
        subject is decoration being wrong. The half that carries the
        argument is that none of them is an STM32.)
      - Renesas `Pnnn` was NOT unsourced. `document/SeeedStudio_XIAO_RA4M1/`
        names `BAT_DET_PIN/P105` and `BAT_READ_EN/P400`, and neither matches
        `_CHIP_PIN_NAME`. Only the token `P100` was invented; the example it
        was standing in for was in the repository the whole time.

    The lesson is not "check harder before writing a fact". It is that a
    paragraph justifying a pattern does not need silicon in it at all: the
    gap is a property of the regex, and every part named beside it was
    decoration that had to be verified and twice was not.
    """
    if len(texts) != 1:
        raise PindefError(
            f"this reader takes one symbol library and was given {len(texts)}; "
            f"a pin read from the wrong file is a wrong answer that looks right"
        )
    (text,) = texts
    starts = [(match.group(1), match.start()) for match in _SYMBOL.finditer(text)]
    if not starts:
        raise PindefError(
            "this file has no top-level symbol, so it is not the symbol "
            "library this reader was pointed at"
        )
    mine = [i for i, (name, _) in enumerate(starts) if name == symbol]
    if len(mine) != 1:
        raise PindefError(
            f"{symbol!r} names {len(mine)} of this library's {len(starts)} "
            f"symbols ({sorted(name for name, _ in starts)}); it must name "
            f"exactly one, because a pin read off the wrong board is a wrong "
            f"answer that looks like a right one"
        )
    index = mine[0]
    end = starts[index + 1][1] if index + 1 < len(starts) else len(text)
    body = text[starts[index][1]:end]

    pins: dict[str, ChipPin] = {}
    # Both places KiCad puts a pin's function, because the sweep speaks for
    # the whole symbol. An `(alternate ...)` is never resolved FROM, so a
    # republished library naming a pin there must stop the generator instead
    # of slipping past the sentence the board file emits.
    #
    # **The opt-in exemption applies to `(name ...)` only, and that asymmetry
    # is the point.** A pin name carrying an opted-in label is exempt because
    # the loop below reads it. An ALTERNATE carrying one is read by nothing,
    # so exempting it would leave a third state beside refused and resolved:
    # `(alternate "SWDIO/PA15")` with `SWDIO` opted in used to pass the sweep
    # on the opt-in and then be ignored, returning PA13 with nothing raised.
    unclaimed = [
        name for name in _SYMBOL_PIN_NAME.findall(body)
        if any(_CHIP_PIN_NAME.match(alt) for alt in alternatives(name))
        and not any(alt in labels for alt in alternatives(name))
    ] + [
        name for name in _SYMBOL_ALTERNATE.findall(body)
        if any(_CHIP_PIN_NAME.match(alt) for alt in alternatives(name))
    ]
    if unclaimed:
        raise PindefError(
            f"{symbol} names a pin on {sorted(set(unclaimed))}, which nobody "
            f"opted in; every pin this symbol publishes must be listed, "
            f"because the board file states that the listed pads are the only "
            f"ones in this symbol whose name carries a pin in a spelling this "
            f"tool recognises"
        )
    for name in _SYMBOL_PIN_NAME.findall(body):
        alts = alternatives(name)
        mentioned = [alt for alt in alts if alt in labels]
        if not mentioned:
            continue
        # **A pin naming two opted-in labels is refused, not skipped.** This
        # was `if len(mentioned) != 1: continue`, so `SWDIO/SWCLK/PA13` -- a
        # pin that DOES name a pin, and passes the sweep above because both
        # its labels are opted in -- fell out silently and resolved neither
        # pad. It is the one path where the only-these-pads chain broke
        # quietly, in a function otherwise built entirely from raises.
        if len(mentioned) > 1:
            raise PindefError(
                f"the symbol pin {name!r} carries {sorted(mentioned)}, which "
                f"are two opted-in labels on one pin; which pad it names is "
                f"not for a reader to choose"
            )
        named = {match.group(1) for match in
                 (_CHIP_PIN_NAME.match(alt) for alt in alts) if match}
        if len(named) > 1:
            raise PindefError(
                f"the symbol pin {name!r} names {sorted(named)}, so one pad "
                f"claims more than one pin and a reader must not choose"
            )
        if not named:
            raise PindefError(
                f"the symbol pin {name!r} was opted in as naming its pin and "
                f"does not; a label is listed here because somebody read it"
            )
        # **Last-write-wins is a disagreement averaged**, and the sibling
        # reader refuses exactly this. Two pins named `SWDIO/PA13` and
        # `SWDIO/PA15` would each pass every check above -- one opted-in
        # label, one pin name apiece -- and the second would replace the
        # first with nothing said. `read_seeed_net_names` guards it; this
        # did not, and one file should not hold both rules.
        one = named.pop()
        token = _PIN_TOKEN.match(one)
        pin = ChipPin(one, int(token.group(1)) if token and token.group(1) else None)
        if mentioned[0] in pins and pins[mentioned[0]] != pin:
            raise PindefError(
                f"{symbol} names {mentioned[0]!r} twice, as "
                f"{pins[mentioned[0]].name} and {pin.name}; the symbol is "
                f"saying two things and a reader must not choose between them"
            )
        pins[mentioned[0]] = pin
    return pins


def seeed_symbol(symbol: str, labels: tuple[str, ...]) -> Source:
    """Seeed's schematic symbol library, read for the pads that name a pin."""
    return Source(
        "seeed-xiao",
        ("Seeed Studio XIAO Series Library/Seeed_Studio_XIAO_Series.kicad_sym",),
        functools.partial(read_symbol_pin_names, symbol=symbol, labels=labels),
        root=REPO / "third_party" / "seeed-xiao",
    )


def seeed_pcb_traced(board_file: str, part: str, labels: tuple[str, ...],
                     nets: dict[str, str] | None = None) -> Source:
    """Seeed's own board file, followed one hop from the pad to the MCU:
    from the net named for the label, or from the one `nets` names for it."""
    return Source(
        "seeed-pcb",
        (board_file,),
        functools.partial(read_seeed_traced, part=part, labels=labels, nets=nets),
        root=REPO / "third_party" / "seeed-pcb",
    )


def seeed_xiao_stm32c5(labels: tuple[str, ...],
                       nets: dict[str, str] | None = None) -> Source:
    """The XIAO STM32C5's own KiCad board file, followed from each header
    label's net to the STM32C5A3CG's pad (OH-231).

    Its own package, `seeed-xiao-stm32c5`, because its archive is a row of
    `tools/board_sources.py`, pinned by size and hash, where the shared
    `seeed-pcb` package is a hand-downloaded directory. Both state no licence
    (OH-234). Downloaded by hand like the others: the row's `fetch.url` is
    the zip.
    """
    return Source(
        "seeed-xiao-stm32c5",
        ("XIAO STM32C5.kicad_pcb",),
        functools.partial(read_seeed_traced_leading, part="STM32C5A3CG",
                          labels=labels, nets=nets),
        root=board_sources.source("seeed-xiao-stm32c5").dest(REPO),
    )


@dataclasses.dataclass(frozen=True)
class Traced:
    """What a traced source found for one net: a pin, or None where the net
    reaches only pads its table gives no GPIO, and the path that says so."""

    pin: ChipPin | None
    via: str


#: A GPIO named in a net: `IO8`, `GPIO5`, `io8`, and PCBCUPID's `GPIO-14`
#: and `GPIO_1`. Read in every part of the name `_NET_PARTS` splits.
_NAMED_GPIO = re.compile(r"(?:GPIO|IO)[-_]?(\d+)", re.I)
#: What separates the parts of a net's name: a `/`; a backslash, as Olimex
#: writes `/GPIO2\FSPIQ`; and `{slash}`, KiCad's escape for a `/` inside a
#: name, as SparkFun's `IO23{slash}SDA` and Seeed's nets carry it.
_NET_PARTS = re.compile(r"\{slash\}|[/\\]")
#: A resistor, the one part a trace crosses: a reference `R<n>` and a value
#: that reads as ohms -- `1k`, `4.7k`, `100K`, `0`, `4K7`, `22R`.
_RESISTOR = re.compile(r"R\d+")
_OHMS = re.compile(r"(?:\d+(?:\.\d+)?\s*(?:[kmr]|ohms?|\u03a9)?|\d+[rkm]\d+)", re.I)


class _Part(typing.NamedTuple):
    """A placed part as a trace reads it, from either board format: its
    reference, what it is placed as, and one `(number, net)` per pin."""

    name: str
    package: str
    value: str | None
    pads: tuple[tuple[str, str | None], ...]


def read_eagle_traced(
    texts: tuple[str, ...], *, path: pathlib.Path, select: tuple[str, ...],
    table: board_manifest.PinTable,
) -> dict[str, Traced]:
    """Each header net, traced to its chip in the vendor's own EAGLE board
    file (`path`) and read against the chip's datasheet table (OH-178), by
    the rule `_trace` states. The chip is the one element placed as the
    table's package and value."""
    (text,) = texts
    try:
        board = eagle.read_board(path, text)
        header = [pad.net for name in select for pad in board.element(name).pads]
    except eagle.EagleError as exc:
        raise PindefError(str(exc)) from exc
    parts = [_Part(element.name, element.package, element.value,
                   tuple((pad.number, pad.net) for pad in element.pads))
             for element in board.elements]
    chips = [part for part in parts
             if (part.package, part.value) == (table.package, table.value)]
    if len(chips) != 1:
        raise PindefError(
            f"{len(chips)} elements in {path.name} are placed as package "
            f"{table.package!r}, value {table.value!r}; its pin table is read "
            f"against exactly one"
        )
    return _trace(chips[0], parts, header, table)


def _numbered(pad: kicad.Pad) -> str:
    """A KiCad pad's number, or "" where KiCad gives it none: an aperture,
    on no copper layer (`PAD::IsAperturePad`, pcbnew/pad.h at 7.0.0), or an
    unplated hole."""
    if pad.kind == "np_thru_hole" or not any(layer.endswith(".Cu") for layer in pad.layers):
        return ""
    return pad.number


def read_kicad_traced(
    texts: tuple[str, ...], *, path: pathlib.Path, select: tuple[str, ...],
    table: board_manifest.PinTable,
) -> dict[str, Traced]:
    """The same trace in the vendor's own KiCad board file (OH-192). A
    footprint is a part as an EAGLE element is: named by its reference, and
    placed as its footprint's name, without the library, and its value. The
    chip is the one footprint placed as the table's package and value.

    KiCad joins a footprint's pads to its pins by number, so one number on
    one net is one pin however many pads carry it -- a castellated header's
    hole and half-hole -- and counts as one contact on that net. An
    unnumbered pad is no pin, and nor is a pad KiCad itself numbers nothing:
    one on no copper layer, an aperture, or an unplated hole
    (`PAD::CanHaveNumber`, pcbnew/pad.cpp at 7.0.0). A KiCad 5 file can give
    one a number -- the Olimex ESP32-C6-EVB's module carries eight paste
    apertures numbered `Past` -- and KiCad 7's reader clears it ("At some
    point it was possible to assign a number to aperture pads", pcb_parser.cpp
    at 7.0.0), so one is read here as KiCad reads it, unnumbered (OH-198). A
    header's nets are those of its through-hole pads, the pads
    `tools/import_board.py` reads for the geometry.

    One number on two nets is refused on a footprint the trace can reach --
    the chip, a header, a resistor `R<n>` with two numbered pins -- because
    one pin is on one net, as `tools/import_board.py` refuses it on a
    header. Elsewhere it does not stop the row: such a pad is a contact on
    each of its nets."""
    (text,) = texts
    try:
        board = kicad.read_board(path, text=text)
    except kicad.KicadError as exc:
        # The parser's own words name the file, except where the text is not
        # KiCad's at all.
        raise PindefError(str(exc) if path.name in str(exc) else f"{path.name}: {exc}"
                          ) from exc

    def one_net(placed: kicad.Placement, pads: typing.Iterable[kicad.Pad]) -> None:
        """Refuse a number these pads put on two nets."""
        nets: dict[str, set[str]] = {}
        for pad in pads:
            if _numbered(pad):
                nets.setdefault(pad.number, set()).add(pad.net)
        split = {number: sorted(on) for number, on in nets.items() if len(on) > 1}
        if split:
            raise PindefError(
                f"{path.name}: {placed.reference} numbers pads alike and puts "
                f"them on different nets, {split}; one number is one pin, and "
                f"one pin is on one net"
            )

    parts = [_Part(placed.reference, placed.name, placed.value,
                   tuple(dict.fromkeys((pad.number, pad.net)
                                       for pad in placed.pads if _numbered(pad))))
             for placed in board.placements]
    header = []
    for name in select:
        found = [placed for placed in board.placements if placed.reference == name]
        if len(found) != 1:
            raise PindefError(
                f"{len(found)} footprints in {path.name} have the reference "
                f"{name!r}; a header is read off exactly one"
            )
        through = [pad for pad in found[0].pads if pad.kind == "thru_hole"]
        one_net(found[0], through)
        header += [pad.net for pad in through]
    placed_as = [placed for placed in board.placements
                 if (placed.name, placed.value) == (table.package, table.value)]
    if len(placed_as) != 1:
        raise PindefError(
            f"{len(placed_as)} footprints in {path.name} are placed as "
            f"{table.package!r}, value {table.value!r}; its pin table is read "
            f"against exactly one"
        )
    one_net(placed_as[0], placed_as[0].pads)
    for placed in board.placements:
        if (_RESISTOR.fullmatch(placed.reference)
                and len({pad.number for pad in placed.pads if _numbered(pad)}) == 2):
            one_net(placed, placed.pads)
    (chip,) = [part for part, placed in zip(parts, board.placements, strict=True)
               if placed is placed_as[0]]
    return _trace(chip, parts, header, table)


def _trace(chip: _Part, parts: list[_Part], header: list[str | None],
           table: board_manifest.PinTable) -> dict[str, Traced]:
    """Each header net, traced to `chip` among the board's `parts` and read
    against the chip's datasheet table: the one rule an EAGLE and a KiCad
    board are both read by.

    A net reaches the chip directly, or, where it touches no pad of the
    chip, through one resistor whose other net holds that resistor and one
    chip pad and nothing else: the QT Py's TX, through R4. Any other part
    stops the trace: an LED, a jumper, a capacitor, a switch, a connector. A
    pad numbered past the table's `pins` is on the chip and is no pin of it,
    and a pad the footprint names otherwise than by the page's number -- the
    KB2040's central `P$1` -- is read as the number `footprint_pads` gives.

    A net on one GPIO names it. A net on pads the table gives no GPIO
    (3V3, EN, GND) names none and says which. A net on a pad the table
    does not transcribe, or on a GPIO and another pad, is refused, and so
    is a net whose name carries a GPIO its copper does not reach.
    """
    gpio = dict(table.gpio)
    page = dict(table.footprint_pads)

    def number(pad: str) -> str:
        """The page's number for a footprint pad: its name, unless the table
        says the footprint names that pin otherwise."""
        return page.get(pad, pad)

    # A pad the footprint numbers past the page's count is on the chip and
    # is no pin of it: reached, so no resistor is crossed from it, and named.
    named = {**dict(table.not_gpio), **{
        number(pad): f"not a pin of the part (past the page's {table.pins})"
        for pad, _ in chip.pads
        if number(pad).isdigit() and int(number(pad)) > table.pins}}
    contacts = collections.Counter(net for part in parts for _, net in part.pads if net)

    def pads_on(net: str) -> list[str]:
        return [pad for pad, on in chip.pads if on == net]

    traced: dict[str, Traced] = {}
    for net in dict.fromkeys(net for net in header if net):
        reached, crossed = pads_on(net), []
        for part in parts if not reached else ():
            nets = [on for _, on in part.pads]
            if (len(nets) != 2 or net not in nets or not _RESISTOR.fullmatch(part.name)
                    or not _OHMS.fullmatch((part.value or "").strip())):
                continue
            far = nets[1 - nets.index(net)]
            if contacts[far] == 2 and pads_on(far):
                crossed.append(f"{part.name} ({part.value.strip()})")
                reached += pads_on(far)
        chain = [net, ", ".join(crossed)] if crossed else [net]
        loose = [pad for pad in reached if number(pad) not in gpio and number(pad) not in named]
        if loose:
            raise PindefError(
                f"{net!r} reaches {chip.name} pad {', '.join(loose)}, which the "
                f"table from {table.cite} does not transcribe; a pad left out "
                f"is refused, never read as no GPIO"
            )
        numbered = [gpio[number(pad)] for pad in reached if number(pad) in gpio]
        if numbered and len(reached) > 1:
            raise PindefError(
                f"{net!r} reaches pads {sorted(reached, key=lambda pad: int(number(pad)))} "
                f"of {chip.name}, so one header pad would name more than one pin"
            )
        by_name: dict[str, list[str]] = {}
        for pad in reached:
            by_name.setdefault(f"GPIO{gpio[number(pad)]}" if number(pad) in gpio
                               else named[number(pad)], []).append(pad)
        at = "; ".join(f"pad {pads[0]} = {name}" if len(pads) == 1
                       else f"{len(pads)} pads = {name}" for name, pads in by_name.items())
        stated = sorted({int(found.group(1)) for part in _NET_PARTS.split(net)
                         if (found := _NAMED_GPIO.fullmatch(part.strip()))})
        if stated and stated != numbered:
            raise PindefError(
                f"the net {net!r} is named for "
                f"{', '.join(f'GPIO{n}' for n in stated)} and its copper reaches "
                f"{f'{chip.name} {at}' if reached else f'no pad of {chip.name}'}; "
                f"the board file says two things"
            )
        if reached:
            via = f"{' -> '.join(chain)} -> {chip.name} {at} ({table.cite})"
            pin = ChipPin(f"GPIO{numbered[0]}", numbered[0]) if numbered else None
            traced[net] = Traced(pin, via)
    return traced


def read_indexed_pins(
    texts: tuple[str, ...],
    *,
    read_table: typing.Callable[[str], tuple[ChipPin, ...]],
    extras: tuple[str, ...] = (),
) -> dict[str, ChipPin]:
    """Cores where `D0 = 0` indexes the core's own pin table, not a GPIO.

    Three packages do this and each spells the table differently --
    `g_ADigitalPinMap[]`, `gPinNames[]`, `g_APinDescription[]` -- but the
    indexing is identical, which is why the table reader is a parameter and
    this function is not written out three times.
    """
    labels_text, table_text = texts
    table = read_table(table_text)
    pins: dict[str, ChipPin] = {}
    for label, index in select_labels(read_c_pin_constants(labels_text), extras).items():
        if index >= len(table):
            raise PindefError(f"{label} = {index} indexes past a {len(table)}-entry pin table")
        pins[label] = table[index]
    return pins


_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_LINE_COMMENT = re.compile(r"//[^\n]*")
#: `} ;` with a space is how seeed-samd's variant.cpp closes its array, so the
#: terminator is matched rather than searched for as the literal two bytes.
_ARRAY_END = re.compile(r"\}\s*;")


def _array_body(text: str, declaration: str) -> str:
    """The comment-free contents of a C array initialiser, outer braces excluded."""
    start = text.find(declaration)
    if start < 0:
        raise PindefError(f"no {declaration!r} in a {len(text)}-byte source")
    opened = text.find("{", start)
    end = _ARRAY_END.search(text, opened + 1) if opened >= 0 else None
    if opened < 0 or end is None:
        raise PindefError(
            f"{declaration!r} at offset {start} has no brace-and-semicolon "
            f"body: {text[start:start + 80]!r}"
        )
    return _LINE_COMMENT.sub("", _BLOCK_COMMENT.sub("", text[opened + 1 : end.start()]))


def _entries(body: str) -> list[str]:
    return [token.strip() for token in body.split(",") if token.strip()]


def read_nrf_pin_map(text: str) -> tuple[ChipPin, ...]:
    """`g_ADigitalPinMap[]`: Arduino pin -> nRF absolute pin, 32 per port.

    43 is P1.11. The file's own comments say so too, and are ignored.
    """
    pins = []
    for position, token in enumerate(_entries(_array_body(text, "g_ADigitalPinMap[]"))):
        if not token.isdigit():
            raise PindefError(f"g_ADigitalPinMap entry {position} is {token!r}, not a number")
        number = int(token)
        pins.append(ChipPin(f"P{number // 32}.{number % 32:02d}", number))
    if not pins:
        raise PindefError("g_ADigitalPinMap parsed to no entries")
    return tuple(pins)


_SILABS_PIN = re.compile(r"^P[A-Z]\d+$")


def read_silabs_pin_names(text: str) -> tuple[ChipPin, ...]:
    """`gPinNames[]`: Arduino pin -> an EFR32 port pin, written `PC0`."""
    pins = []
    for position, token in enumerate(_entries(_array_body(text, "gPinNames[]"))):
        if not _SILABS_PIN.match(token):
            raise PindefError(f"gPinNames entry {position} is {token!r}, not a PXn port pin")
        pins.append(ChipPin(token))
    if not pins:
        raise PindefError("gPinNames parsed to no entries")
    return tuple(pins)


_SAMD_ENTRY = re.compile(r"\{([^{}]*)\}")
_SAMD_PORT = re.compile(r"^\s*PORT([A-Z])\s*,\s*(\d+)\s*,")


def read_samd_pin_description(text: str) -> tuple[ChipPin, ...]:
    """`g_APinDescription[]`: Arduino pin -> `{ PORTA, 2, ... }`, written PA02.

    Every brace group must parse. A `NOT_A_PORT` row skipped quietly would
    shift every pin after it by one, which reads as success right up until the
    wire is in the wrong place.
    """
    pins = []
    body = _array_body(text, "g_APinDescription[]")
    for position, group in enumerate(_SAMD_ENTRY.findall(body)):
        entry = _SAMD_PORT.match(group)
        if not entry:
            raise PindefError(
                f"g_APinDescription entry {position} does not start with a "
                f"`PORTx, n,` pair: {group.strip()[:60]!r}"
            )
        pins.append(ChipPin(f"P{entry.group(1)}{int(entry.group(2)):02d}"))
    if not pins:
        raise PindefError(f"g_APinDescription parsed to no entries: {body[:120]!r}")
    return tuple(pins)


# --------------------------------------------------------------------------
# Reading arduino-pico through its preprocessor (OH-181)
# --------------------------------------------------------------------------
#
# **Most arduino-pico boards number no pin in their own file.** A board's
# `pins_arduino.h` sets its bus pins, perhaps some `__PIN_D<n>`, and then
# includes `variants/generic/common.h`, which declares `D<n>` behind
# `#ifdef __PIN_D<n>` and `A<n>` behind a guard on the chip. `read_flat_pins`
# reads one file's text, so it found no `D<n>` in such a file and refused
# it, and it read a `D<n>` under `#if 0` as though it were compiled.
#
# So an arduino-pico variant is read the way its build reads it: by the
# preprocessor, with the flags that board is compiled with. Where no
# preprocessor is installed, a file the preprocessor could not change is
# still read by hand, and any other is refused; `--pico-variants` prints
# what each way resolves across every variant.

#: Where the compiler an arduino-pico recipe names is found: the PlatformIO
#: package that installs it, under `webui/compile.py`'s `PACKAGES`.
_PICO_COMPILERS = {"arm-none-eabi-g++": "toolchain-gccarmnoneeabi"}

#: What of a compile command can change what the preprocessor answers:
#: macro definitions and undefinitions, and the options that set the
#: compiler's own predefined macros -- target, language standard, `-f`
#: features, optimisation. A response file, `@path`, is kept and read.
#: Include paths are not kept; the variant's own directory is the one given.
_PICO_KEPT = ("-D", "-U", "-m", "-f", "-std=", "-O")

#: The translation unit is `#include <pins_arduino.h>` alone, with the
#: variant's directory on the include path. A sketch reaches that file
#: through the core's `Arduino.h`, after pico-sdk's `pico.h` and the core's
#: own headers and an `#undef PICO_RP2350A` (`cores/rp2040/Arduino.h` at the
#: checkout's commit; a test reads it), and none of those is fetched. So a
#: macro the variant's own files test while it is undefined here might be
#: defined there, and each is refused but those in `_UNDEFINED_OK`.
_PICO_UNIT = "#include <pins_arduino.h>\n"

#: What a variant's own files may test while undefined: its own overrides
#: of the pins `common.h` numbers, its LED, its SPI peripheral, and the chip
#: macro of the other chip, which the recipe's flags define for this one.
#: That is every such macro across every variant the preprocessor reads,
#: and `test_every_variant_the_fallback_reads_it_reads_as_the_preprocessor_does`
#: holds that each alternative here is one of them.
_UNDEFINED_OK = (r"__PIN_D\d+", r"__PIN_A\d+", r"PIN_LED", r"__SPI\d+_DEVICE",
                 r"PICO_RP2040", r"PICO_RP2350")

_PROPERTY = re.compile(r"\{([^{}]+)\}")
#: `-dU` writes each macro a conditional tested or the text expanded as a
#: `#define` or, where it was not defined when asked, an `#undef`.
_CONSULTED = re.compile(r"^#(?:define|undef) (\w+)", re.M)
#: A line marker, `# 12 "variants/generic/common.h" 2`, whose file name the
#: preprocessor writes with its backslashes doubled.
_LINE_MARKER = re.compile(r'^# \d+ "((?:[^"\\]|\\.)*)"')
_DIRECTIVE = re.compile(r"^[ \t]*#[ \t]*(\w+)", re.M)
#: `static const uint8_t D0 = (26u);`, any type, any initialiser.
_DECLARATION = re.compile(
    r"\bstatic\s+const\s+[A-Za-z_][\w\s]*?\b([A-Za-z_]\w*)\s*=\s*([^;]*);"
)
#: An integer in as many parentheses as a macro wrapped it in: challenger_
#: 2350_bconnect's `A5 = (PIN_SPI0_SS)` preprocesses to `((17u))`.
_INTEGER = re.compile(r"^[(\s]*(\d+)\s*[uUlL]*[\s)]*$")


def _c_integer(digits: str) -> int | None:
    """A C integer literal's digits as C reads them: a leading 0 is octal,
    so `010` is 8, and `09` is no integer at all."""
    if len(digits) > 1 and digits.startswith("0"):
        return int(digits, 8) if set(digits) <= set("01234567") else None
    return int(digits)


def _split_quoted(command: str) -> list[str]:
    """A command line split as arduino-cli splits a recipe's.

    A port of `SplitQuotedString` in arduino/go-properties-orderedmap's
    strings.go (at 7f62575), which arduino-cli's
    internal/arduino/builder/builder.go (at 9b810c7) calls as
    ``SplitQuotedString(commandLine, `"'`, false)``: split on each single
    space; a quote opens an argument only as its first character and closes
    it only as a word's last; the quotes are dropped and a quote anywhere
    else is kept. So `-DBOARD_NAME="X"` reaches the compiler with its quotes
    and `'-DUSB_MANUFACTURER="L'atelier d'Arnoz"'` is one argument.
    arduino-cli ignores an unclosed quote; here it is refused.
    """
    arguments: list[str] = []
    quote = ""
    held = ""
    for current in command.split(" "):
        if not quote:
            if current[:1] not in ("\"", "'"):
                if current.strip():
                    arguments.append(current)
                continue
            quote, current, held = current[0], current[1:], ""
        if current[-1:] != quote:
            held += current + " "
            continue
        held += current[:-1]
        if held.strip():
            arguments.append(held)
        quote = ""
    if quote:
        raise PindefError(f"no closing {quote} in the command {command[:160]!r}")
    return arguments


@dataclasses.dataclass(frozen=True)
class PicoBuild:
    """What an arduino-pico build of one board gives the preprocessor."""

    #: The `boards.txt` key whose `build.variant` is the variant.
    board: str
    #: `compiler.cpp.cmd`: the compiler the recipe runs on a sketch.
    program: str
    #: The recipe's arguments `_PICO_KEPT` keeps, in its order.
    flags: tuple[str, ...]
    #: Macro flags the recipe builds from a property the package does not
    #: set -- arduino-cli supplies it, as `{runtime.ide.version}` -- and so
    #: left out. `pico_constants` refuses a variant that consults one.
    unset: tuple[str, ...]


def _properties(lines: typing.Iterable[str]) -> dict[str, str]:
    """`key=value` lines, as `boards.txt` and `platform.txt` write them."""
    found: dict[str, str] = {}
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            found[key.strip()] = value.strip()
    return found


def _expand(text: str, properties: dict[str, str]) -> str:
    """`{name}` replaced by its property until nothing changes; an unknown
    name is left as written, as arduino-cli leaves it."""
    for _ in range(32):
        expanded = _PROPERTY.sub(lambda m: properties.get(m.group(1), m.group(0)), text)
        if expanded == text:
            return expanded
        text = expanded
    raise PindefError(f"properties still expanding after 32 rounds: {text[:160]!r}")


def pico_build(checkout: pathlib.Path, variant: str) -> PicoBuild:
    """The flags `platform.txt`'s `recipe.cpp.o.pattern` compiles a sketch
    with, for the one board in `boards.txt` that builds `variant`.

    Properties are the platform's, then the board's over them, then each of
    the board's menus at its FIRST option over those -- the option
    arduino-cli takes for a board named without options.
    """
    table = _properties(
        (checkout / "boards.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    )
    building = sorted(
        key.split(".")[0] for key, value in table.items()
        if key.count(".") == 2 and key.endswith(".build.variant") and value == variant
    )
    if len(building) != 1:
        raise PindefError(
            f"boards.txt builds variants/{variant} for {building or 'no board'}; "
            f"a variant is read with exactly one board's flags"
        )
    (board,) = building
    properties = _properties(
        (checkout / "platform.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    )
    prefix = f"{board}."
    menus: dict[str, str] = {}
    for key, value in table.items():
        if not key.startswith(prefix):
            continue
        rest = key[len(prefix):].split(".")
        if rest[0] != "menu":
            properties[".".join(rest)] = value
        elif len(rest) == 3:
            menus.setdefault(rest[1], rest[2])
    for menu, option in menus.items():
        chosen = f"{prefix}menu.{menu}.{option}."
        properties.update({
            key[len(chosen):]: value for key, value in table.items() if key.startswith(chosen)
        })
    properties["runtime.platform.path"] = checkout.as_posix()
    wanted = ("recipe.cpp.o.pattern", "compiler.cpp.cmd")
    missing = [key for key in wanted if key not in properties]
    if missing:
        raise PindefError(f"platform.txt and boards.txt give {board} no {missing}")
    flags, unset = [], []
    for token in _split_quoted(_expand(properties["recipe.cpp.o.pattern"], properties)):
        if not token.startswith((*_PICO_KEPT, "@")):
            continue
        if not _PROPERTY.search(token):
            flags.append(token)
        elif token.startswith(("-D", "-U")):
            unset.append(token)
        else:
            raise PindefError(
                f"{board}'s compile command passes {token!r}, which names a "
                f"property neither platform.txt nor boards.txt sets"
            )
    return PicoBuild(
        board=board,
        program=_expand(properties["compiler.cpp.cmd"], properties),
        flags=tuple(flags),
        unset=tuple(unset),
    )


def pico_compiler(program: str) -> pathlib.Path | None:
    """The compiler a recipe names, where PlatformIO has installed it."""
    package = _PICO_COMPILERS.get(program)
    if package is None:
        return None
    from webui import compile as webui_compile  # the one place PlatformIO's root is

    for name in (program, f"{program}.exe"):
        path = webui_compile.PACKAGES / package / "bin" / name
        if path.is_file():
            return path
    return None


def _response_file(checkout: pathlib.Path, flag: str) -> list[str]:
    """A recipe's `@file`, as the flags in it that `_PICO_KEPT` keeps.

    arduino-pico's are under `lib/`, which `Package.sparse` does not check
    out, so a file not on disk is read from the checkout's own commit -- which
    a blobless clone fetches the first time it is asked for.
    """
    try:
        relative = pathlib.Path(flag[1:]).relative_to(checkout).as_posix()
    except ValueError as exc:
        raise PindefError(
            f"the recipe reads the response file {flag[1:]!r}, which is not "
            f"under the checkout {checkout}"
        ) from exc
    path = checkout / relative
    if path.is_file():
        text = path.read_text(encoding="utf-8", errors="replace")
    else:
        shown = subprocess.run(
            ["git", "-C", str(checkout), "show", f"HEAD:{relative}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=False,
        )
        if shown.returncode != 0:
            raise PindefError(
                f"the recipe reads {relative}, which is neither on disk nor in "
                f"{checkout}'s commit: git said {shown.stderr.strip()!r}"
            )
        text = shown.stdout
    kept = [token for token in shlex.split(text) if token.startswith(_PICO_KEPT)]
    named = [token for token in kept if _PROPERTY.search(token)]
    if named:
        raise PindefError(f"{relative} passes {named}, which name a property nothing sets")
    return kept


def _pico_integers(declarations: str, macros: str, where: str) -> dict[str, int]:
    """Every integer constant: `static const` declarations out of one text,
    `#define`s out of the other, as `read_c_pin_constants` takes them.

    **A `D<n>` or `A<n>` whose initialiser is not an integer is refused**,
    where `read_c_pin_constants` leaves it out: a pad missing its pin reads
    as a label nobody numbered, which is a different fact. challenger_2350_
    nbiot's `A5 = PIN_SPI0_SS` is why `A<n>` is here too: read by hand it
    went missing where the preprocessor numbers it.
    """
    found = {name: number for name, value in _C_DEFINE.findall(macros)
             if (number := _c_integer(value)) is not None}
    unread = []
    for name, value in _DECLARATION.findall(declarations):
        literal = _INTEGER.match(value.strip())
        number = _c_integer(literal.group(1)) if literal else None
        if number is not None and value.count("(") == value.count(")"):
            found.setdefault(name, number)
        elif _D_LABEL.match(name) or _A_LABEL.match(name):
            unread.append(f"{name} = {value.strip()}")
    if unread:
        raise PindefError(f"{where} declares {unread}, which is not an integer")
    return found


@dataclasses.dataclass(frozen=True)
class Preprocessed:
    """What the preprocessor made of one variant."""

    constants: dict[str, int]
    #: The checkout's files it read, under the checkout, in the order it
    #: opened them: what the numbers came from, and what a claim cites.
    files: tuple[str, ...]
    #: The macros those files tested while undefined, as `-dU` reports them
    #: and as `-Wundef` reports a value `#if` read.
    undefined: tuple[str, ...]


def _read_by_the_preprocessor(checkout: pathlib.Path, text: str) -> tuple[
        tuple[str, ...], tuple[str, ...]]:
    """The checkout's files a `-dU` output's line markers name, and the
    macros it reports tested within them while undefined."""
    root = checkout.resolve()
    files: list[str] = []
    undefined: list[str] = []
    current = None
    for line in text.splitlines():
        marker = _LINE_MARKER.match(line)
        if marker:
            name = re.sub(r"\\(.)", r"\1", marker.group(1))
            current = None
            if not name.startswith("<"):
                try:
                    current = pathlib.Path(name).resolve().relative_to(root).as_posix()
                except ValueError:
                    current = None  # the toolchain's own headers
            if current is not None and current not in files:
                files.append(current)
            continue
        tested = re.fullmatch(r"#undef (\w+)", line)
        if tested and current is not None and tested.group(1) not in undefined:
            undefined.append(tested.group(1))
    return tuple(files), tuple(undefined)


#: `-Wundef`'s warning: `C:/.../pins_arduino.h:3:5: warning: "ARDUINO" is
#: not defined, evaluates to 0 [-Wundef]`. The lazy file match steps over a
#: Windows drive's colon.
_UNDEFINED_VALUE = re.compile(r'^(.+?):\d+:\d+: warning: "(\w+)" is not defined', re.M)


def _undefined_values(checkout: pathlib.Path, warnings: str) -> tuple[str, ...]:
    """The names `-Wundef` says an `#if` in one of the checkout's own files
    read as a value while undefined."""
    root = checkout.resolve()
    found: list[str] = []
    for where, name in _UNDEFINED_VALUE.findall(warnings):
        try:
            pathlib.Path(where).resolve().relative_to(root)
        except ValueError:
            continue  # a toolchain header's own test, not the variant's
        if name not in found:
            found.append(name)
    return tuple(found)


def pico_constants(
    checkout: pathlib.Path, variant: str, build: PicoBuild, compiler: pathlib.Path
) -> Preprocessed:
    """What `#include <pins_arduino.h>` declares and defines, preprocessed
    with the board's flags: the declarations out of `-E -dU`, the macros out
    of `-E -dM`. Refused if the variant consults a macro in `build.unset`,
    whose value this cannot know, or tests one while undefined -- by
    `#ifdef` or as a value in `#if` -- that is not in `_UNDEFINED_OK`."""
    flags: list[str] = []
    for flag in build.flags:
        flags += _response_file(checkout, flag) if flag.startswith("@") else [flag]
    command = [str(compiler), *flags, "-I", str(checkout / "variants" / variant),
               "-x", "c++", "-E"]
    where = f"arduino-pico variants/{variant}/pins_arduino.h as {build.board}"
    texts, warned = [], ""
    # `-Wundef` because `-dU` does not report a name `#if` reads as a VALUE
    # while it is undefined -- `#if ARDUINO >= 100` -- and the warning does.
    for mode in (("-dU", "-Wundef"), ("-dM",)):
        try:
            done = subprocess.run(
                [*command, *mode, "-"], input=_PICO_UNIT, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=60, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise PindefError(
                f"{compiler.name} {mode[0]} took more than {exc.timeout} s on {where}"
            ) from exc
        if done.returncode != 0:
            said = [line for line in done.stderr.splitlines() if "error" in line]
            raise PindefError(
                f"{compiler.name} could not preprocess {where}: "
                f"{said or done.stderr.strip()}"
            )
        texts.append(done.stdout)
        warned = warned or done.stderr
    files, undefined = _read_by_the_preprocessor(checkout, texts[0])
    valued = _undefined_values(checkout, warned)
    undefined = tuple(dict.fromkeys((*undefined, *valued)))
    consulted = set(_CONSULTED.findall(texts[0])) | set(valued)
    for flag in build.unset:
        name = flag[2:].split("=", 1)[0]
        pattern = "".join(r"\w*" if piece.startswith("{") else re.escape(piece)
                          for piece in re.split(r"(\{[^{}]*\})", name))
        tested = sorted(macro for macro in consulted if re.fullmatch(pattern, macro))
        if tested:
            raise PindefError(
                f"{where} consults {tested}, which the build defines with "
                f"{flag!r} from a property arduino-cli supplies and the "
                f"package does not"
            )
    unknown = [macro for macro in undefined
               if not any(re.fullmatch(allowed, macro) for allowed in _UNDEFINED_OK)]
    if unknown:
        raise PindefError(
            f"{where}: {', '.join(files)} test {unknown} while undefined; a sketch "
            f"reaches pins_arduino.h after pico-sdk's pico.h and the core's own "
            f"headers, which are not read here and might define them"
        )
    return Preprocessed(_pico_integers(texts[0], texts[1], where), files, undefined)


def pico_constants_by_hand(text: str, where: str, program: str) -> dict[str, int]:
    """The fallback, where `program`, the recipe's compiler, is not installed.

    A file whose only directives are `#define` and `#pragma` is read by
    hand. Any other -- a conditional, an `#include`, an `#undef` -- makes
    what it declares depend on the preprocessor, so it is refused rather
    than read past.
    """
    code = _LINE_COMMENT.sub("", _BLOCK_COMMENT.sub("", text))
    others = sorted({name for name in _DIRECTIVE.findall(code)
                     if name not in ("define", "pragma")})
    if others:
        package = _PICO_COMPILERS.get(program)
        raise PindefError(
            f"{where} has {', '.join('#' + name for name in others)}, so only "
            f"the preprocessor can say what it declares, and no {program} is "
            f"installed here. "
            + (f"Install it with:\n  pio pkg install --global --tool {package}"
               if package else f"No PlatformIO package for {program} is known here.")
        )
    return _pico_integers(code, code, where)


def read_pico_pins(
    texts: tuple[str, ...],
    *,
    checkout: pathlib.Path,
    variant: str,
    extras: tuple[str, ...] = (),
) -> tuple[dict[str, ChipPin], tuple[str, ...]]:
    """arduino-pico: the Arduino pin number is the GPIO, as `read_flat_pins`
    says, read through the preprocessor where one is installed; and the
    checkout's files the numbers were read from."""
    (text,) = texts
    build = pico_build(checkout, variant)
    compiler = pico_compiler(build.program)
    if compiler is not None:
        read = pico_constants(checkout, variant, build, compiler)
        constants, files = read.constants, read.files
    else:
        files = (f"variants/{variant}/pins_arduino.h",)
        constants = pico_constants_by_hand(text, f"arduino-pico {files[0]}", build.program)
    return {
        label: ChipPin(f"GPIO{number}", number)
        for label, number in select_labels(constants, extras).items()
    }, files


_A_LABEL = re.compile(r"^A\d+$")


@dataclasses.dataclass(frozen=True)
class PicoReading:
    """One arduino-pico variant's `D<n>` and `A<n>`, read three ways; None
    where that way refused it, and `why` says why."""

    variant: str
    #: As a variant was read before OH-181: `read_c_pin_constants` over its
    #: own file's text, past any guard, with no `#include` followed.
    before: dict[str, int]
    by_hand: dict[str, int] | None
    #: None where refused, and where no preprocessor is installed.
    preprocessed: dict[str, int] | None
    why: tuple[str, str]
    #: What the variant's own files tested while undefined, preprocessed.
    undefined: tuple[str, ...] = ()


def _analog_and_digital(constants: dict[str, int]) -> dict[str, int]:
    return {name: value for name, value in constants.items()
            if _D_LABEL.match(name) or _A_LABEL.match(name)}


def survey_pico(checkout: pathlib.Path) -> list[PicoReading]:
    """Every arduino-pico variant, read before OH-181, by hand, and through
    the preprocessor where one is installed."""
    readings = []
    for path in sorted((checkout / "variants").glob("*/pins_arduino.h")):
        variant = path.parent.name
        text = path.read_text(encoding="utf-8", errors="replace")
        before = _analog_and_digital(read_c_pin_constants(text))
        try:
            build = pico_build(checkout, variant)
        except PindefError as exc:
            readings.append(PicoReading(variant, before, None, None, (str(exc), str(exc))))
            continue
        compiler = pico_compiler(build.program)
        try:
            by_hand, why_by_hand = pico_constants_by_hand(text, variant, build.program), ""
        except PindefError as exc:
            by_hand, why_by_hand = None, str(exc).splitlines()[0]
        preprocessed, why, undefined = None, "no preprocessor installed", ()
        if compiler is not None:
            try:
                read = pico_constants(checkout, variant, build, compiler)
                preprocessed, why, undefined = read.constants, "", read.undefined
            except PindefError as exc:
                why = str(exc).splitlines()[0]
        readings.append(PicoReading(
            variant, before,
            None if by_hand is None else _analog_and_digital(by_hand),
            None if preprocessed is None else _analog_and_digital(preprocessed),
            (why_by_hand, why), undefined))
    return readings


def count_pico(readings: list[PicoReading]) -> dict[str, tuple[int, int, int, int | None]]:
    """For each way of reading: how many variants it gives a `D<n>`, an
    `A<n>`, how many it refuses, and how many it gives a label a number the
    preprocessor does not -- None for the preprocessor, which is what the
    others are measured against."""
    counts: dict[str, tuple[int, int, int, int | None]] = {}
    for name, pick in (("before", lambda one: one.before),
                       ("by hand", lambda one: one.by_hand),
                       ("preprocessor", lambda one: one.preprocessed)):
        answers = [(pick(one), one.preprocessed) for one in readings]
        counts[name] = (
            sum(1 for mine, _ in answers if mine and any(map(_D_LABEL.match, mine))),
            sum(1 for mine, _ in answers if mine and any(map(_A_LABEL.match, mine))),
            sum(1 for mine, _ in answers if mine is None),
            None if name == "preprocessor" else sum(
                1 for mine, theirs in answers if mine and theirs is not None
                and any(theirs.get(label) != value for label, value in mine.items())),
        )
    return counts


def summarise_pico(readings: list[PicoReading], checkout: pathlib.Path) -> str:
    """`count_pico`, as the table `--pico-variants` prints."""
    compiler = pico_compiler(pico_build(checkout, readings[0].variant).program)
    lines = [
        f"arduino-pico @ {revision(checkout)}: {len(readings)} variants; "
        f"preprocessor {compiler or 'not installed'}",
        f"{'':26s} {'D<n>':>5s} {'A<n>':>5s} {'refused':>8s} {'wrong':>6s}",
    ]
    names = {"before": "before (the file's text)", "by hand": "by hand (the fallback)",
             "preprocessor": "preprocessor"}
    for name, (digital, analog, refused, wrong) in count_pico(readings).items():
        lines.append(f"{names[name]:26s} {digital:5d} {analog:5d} {refused:8d} "
                     f"{'-' if wrong is None else wrong:>6}")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# The registry: which packages publish which board
# --------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Package:
    """A board-support package checkout under `third_party/bsp/<name>`."""

    name: str
    repository: str
    sparse: tuple[str, ...]
    licence: str
    #: False for a source `--fetch` cannot clone. Seeed publish their board
    #: CAD as a zip behind a wiki page, so it is downloaded by hand into
    #: `third_party/seeed-pcb/` exactly as the Arduino Uno's EAGLE file is --
    #: `tools/get_board_sources.py` prints the URL and refuses to fetch an
    #: https archive itself, for the reason that file gives.
    cloned: bool = True
    #: False for a source that is CAD rather than firmware. **"No
    #: board-support package covers this board" stays true of a board whose
    #: schematic symbol names two of its pins**, and three sentences this tool
    #: generates turn on that fact -- the board file's `derivation`, its
    #: `assumption`, and `NO_PACKAGE_AT_ALL` on each pad. Keying them on
    #: "has no sources at all" was right only while the uncovered board had
    #: none; the moment its symbol library was read, that test would have had
    #: the file claim a core publishes its pins. Keying them on `cloned` would
    #: have worked today by coincidence and rotted, because `cloned` is about
    #: how a file arrives and not about what it is.
    firmware: bool = True
    #: The command that produces this checkout, where `--fetch` is not it.
    #: **`cloned=False` was carrying two meanings and one of them was a lie
    #: to the user.** It is true that `--fetch` clones neither `seeed-pcb`
    #: nor `seeed-xiao`, but only the first is a hand download: the second is
    #: a `git-sparse` source that `tools/get_board_sources.py seeed-xiao`
    #: fetches in one command, which `--list` on that tool prints. Both the
    #: `--fetch` summary and the missing-checkout error said "download by
    #: hand" for it, and the second named `--fetch` as the cure -- a loop,
    #: since `--fetch` skips every `cloned=False` package.
    fetch: str | None = None
    #: Where a board file's pins are read against a chip's datasheet table,
    #: that table.
    pin_table: board_manifest.PinTable | None = None

    def how_to_fetch(self) -> str:
        """What to actually run to get this package, as a sentence."""
        if self.cloned:
            return "run `python tools/import_pindefs.py --fetch` to clone it"
        if self.fetch is not None:
            return f"run `{self.fetch}`"
        return f"download it by hand from {self.repository}"


@dataclasses.dataclass(frozen=True)
class Source:
    """One package's files for one board, and the reader that understands them."""

    package: str
    paths: tuple[str, ...]
    read: typing.Callable[[tuple[str, ...]], dict[str, ChipPin]]
    #: Given the checkout, the files to read instead of `paths`. Only
    #: `arduino_chip` sets it, because only that source cannot know its files
    #: until it has read the package's own board table -- every variant of one
    #: chip, which is a different set at every revision. `paths` is what the
    #: citation names either way, so a file records what it consulted rather
    #: than a list that would rot.
    expand: typing.Callable[[pathlib.Path], tuple[str, ...]] | None = None
    #: Where this source's files live, when they are not a `--fetch` clone
    #: under `third_party/bsp/`. Two packages sit here and they arrive
    #: differently, which this said of only the first:
    #:
    #:   seeed-pcb   board CAD published as a zip on a wiki page rather than
    #:               in a repository, downloaded by hand into
    #:               `third_party/seeed-pcb/` exactly as the Arduino Uno's
    #:               EAGLE file is. `tools/get_board_sources.py` prints the
    #:               URL and refuses to fetch an https archive itself.
    #:   seeed-xiao  a real git checkout, fetched by one command --
    #:               `python tools/get_board_sources.py seeed-xiao` -- into
    #:               `third_party/seeed-xiao/`. Not under `third_party/bsp/`,
    #:               which is the only reason it needs a `root` at all.
    #:
    #: `Package.how_to_fetch` is where that difference is stated to a user;
    #: saying "downloaded by hand" of both is what sent one into a loop.
    root: pathlib.Path | None = None
    #: True where `read` is given the checkout too, as `checkout=`: only
    #: `arduino_pico`, whose preprocessor follows the variant's `#include`s
    #: and reads the package's `boards.txt` and `platform.txt` (OH-181).
    reads_checkout: bool = False
    #: True where the files are about OTHER boards carrying the same part, and
    #: not about this one: only `arduino_chip`, which reads every variant of a
    #: chip. A claim from it carries this as `Claim.family`, and a pad whose
    #: every claim does is `pin_source: "family"` in the board file (OH-173).
    family: bool = False

    def pins(self, checkout: pathlib.Path,
             texts: tuple[str, ...]) -> tuple[dict[str, typing.Any], tuple[str, ...]]:
        """What `read` makes of the files' texts, and the files a claim from
        it cites: `paths`, or, for a reader given the checkout, the files it
        says it read -- `variants/generic/common.h` too, for a variant that
        includes it (OH-181)."""
        if self.reads_checkout:
            return self.read(texts, checkout=checkout)
        return self.read(texts), self.paths


@dataclasses.dataclass(frozen=True)
class Board:
    """A file in `webui/boards/`, its MCU, and everywhere its pins are published."""

    chip: str
    sources: tuple[Source, ...]
    #: Labels with a pin and no pad: the board's own LED, which is on the
    #: board rather than on the header and so has no coordinate in the pad
    #: map. Resolved from the same packages as the pads -- the label must be
    #: opted in as a source's `extras` too, or no package will claim it --
    #: reported under `on_board`, and emitted into the module's `HEADER`, so
    #: that a stock Blink moves something a person can see. `samd21.py` made
    #: the same choice by hand and says why at its `HEADER`.
    on_board: tuple[str, ...] = ()
    #: Labels whose null has a better reason than "no package names it", as
    #: `(label, why)` pairs. **The generic sentence is true and unhelpful**: it
    #: says nobody published a mapping, when for some pads the fact is that
    #: there is no mapping to publish. A dedicated debug pad is not an unread
    #: label, and telling a reader which one they are looking at is the whole
    #: point of `why_null` carrying prose rather than a flag.
    #:
    #: Every reason here cites where it was read. A reason is a claim like any
    #: other and gets no easier ride for being about an absence.
    reasons: tuple[tuple[str, str], ...] = ()
    #: On a board no fetched package covers: what is published for it that this
    #: tool does not read, as a clause the board file's `assumption` appends to
    #: "no board-support package this tool fetches covers this board at all".
    #: Empty says nothing more, and the sentence is then the same for every
    #: such board (OH-231's second review: it had named Seeed in a generic text).
    not_read: str = ""


PACKAGES = {
    package.name: package
    for package in (
        # A git checkout like the BSPs, but fetched by
        # `tools/get_board_sources.py seeed-xiao` into `third_party/seeed-xiao`
        # rather than by `--fetch` into `third_party/bsp/`, so `cloned` is
        # False and its citations carry a digest of the file read.
        Package(
            "seeed-xiao",
            "https://github.com/Seeed-Studio/OSHW-XIAO-Series.git",
            (),
            "MIT, per LICENSE at the repository root",
            cloned=False,
            firmware=False,
            fetch="python tools/get_board_sources.py seeed-xiao",
        ),
        Package(
            "seeed-pcb",
            "https://wiki.seeedstudio.com/ -- each XIAO's own page, as a zip",
            (),
            # No zip carries a LICENSE file; a CC BY-SA logo on some of their
            # schematic sheets is seen and not taken as a grant (OH-234).
            board_sources.NONE_STATED,
            cloned=False,
            firmware=False,
        ),
        Package(
            "seeed-xiao-stm32c5",
            board_sources.source("seeed-xiao-stm32c5").fetch.url,
            (),
            board_sources.source("seeed-xiao-stm32c5").licence.name,
            cloned=False,
            firmware=False,
        ),
        Package(
            "zephyr",
            "https://github.com/zephyrproject-rtos/zephyr.git",
            ("boards/seeed",),
            "Apache-2.0",
        ),
        Package(
            "arduino-pico",
            "https://github.com/earlephilhower/arduino-pico.git",
            ("variants",),
            "LGPL-2.1-or-later",
        ),
        Package(
            "arduino-esp32",
            "https://github.com/espressif/arduino-esp32.git",
            ("variants",),
            "LGPL-2.1-or-later",
        ),
        Package(
            "seeed-samd",
            "https://github.com/Seeed-Studio/ArduinoCore-samd.git",
            ("variants",),
            # No LICENSE at the repository root; the variant files carry the
            # Arduino LLC LGPL-2.1-or-later notice verbatim in their headers.
            "LGPL-2.1-or-later (per-file header)",
        ),
        Package(
            "seeed-nrf52",
            "https://github.com/Seeed-Studio/Adafruit_nRF52_Arduino.git",
            ("variants",),
            "LGPL-2.1-or-later",
        ),
        Package(
            "silabs-arduino",
            "https://github.com/SiliconLabs/arduino.git",
            ("variants",),
            "MIT for Silicon Labs code, LGPL-2.1-or-later where Arduino-derived",
        ),
    )
}


def zephyr_connector(board: str, naming: PinNaming) -> Source:
    return Source(
        "zephyr",
        (f"boards/seeed/{board}/seeed_xiao_connector.dtsi",),
        functools.partial(read_zephyr_connector, naming=naming),
    )


def arduino_flat(package: str, variant: str, extras: tuple[str, ...] = ()) -> Source:
    return Source(
        package,
        (f"variants/{variant}/pins_arduino.h",),
        functools.partial(read_flat_pins, extras=extras),
    )


def arduino_pico(variant: str, extras: tuple[str, ...] = ()) -> Source:
    """arduino-pico's variant for one board, read through the preprocessor:
    `read_pico_pins`."""
    return Source(
        "arduino-pico",
        (f"variants/{variant}/pins_arduino.h",),
        functools.partial(read_pico_pins, variant=variant, extras=extras),
        reads_checkout=True,
    )


def variants_of_chip(checkout: pathlib.Path, chip: str) -> tuple[str, ...]:
    """Every `variants/<v>/pins_arduino.h` the package builds for one chip.

    `boards.txt` is the only in-tree statement of which chip a variant belongs
    to: a board row names both its `build.variant` and its `build.mcu`, and
    several boards share one variant. Sorted so the file a run produces does
    not depend on a directory's order.
    """
    text = (checkout / "boards.txt").read_text(encoding="utf-8", errors="replace")
    variant: dict[str, str] = {}
    mcu: dict[str, str] = {}
    for line in text.splitlines():
        for pattern, into in ((r"([\w.\-]+)\.build\.variant=(.+)", variant),
                              (r"([\w.\-]+)\.build\.mcu=(.+)", mcu)):
            found = re.match(pattern, line.strip())
            if found:
                into[found.group(1)] = found.group(2).strip()
    wanted = {folder for board, folder in variant.items() if mcu.get(board) == chip}
    return tuple(sorted(
        f"variants/{folder}/pins_arduino.h" for folder in wanted
        if (checkout / "variants" / folder / "pins_arduino.h").is_file()
    ))


def arduino_chip(package: str, chip: str, labels: tuple[str, ...]) -> Source:
    """Labels the silicon fixes, from every variant of that chip.

    For pins no board can move and which the board's OWN variant therefore
    does not list. See `read_chip_pins`, which refuses when the variants
    disagree rather than taking a majority.
    """
    return Source(
        package,
        (f"variants/*/pins_arduino.h for every {chip} board in boards.txt",),
        functools.partial(read_chip_pins, labels=labels),
        expand=functools.partial(variants_of_chip, chip=chip),
        family=True,
    )


def seeed_pcb(board_file: str, labels: tuple[str, ...]) -> Source:
    """Seeed's own KiCad board file for one XIAO, read for its net names.

    Per board and per chip at once, which is what makes it the best source
    here: the C5 and the C6 name different pins for `MTMS` and this reader
    never has to know that, because it reads each board's own file.

    Not a `--fetch` clone. Seeed publish the CAD as a zip from a wiki page, so
    it is downloaded by hand into `third_party/seeed-pcb/`, like the Uno's
    EAGLE file. A board whose file is absent raises with the path, the same as
    a stale sparse checkout does.
    """
    return Source(
        "seeed-pcb",
        (board_file,),
        functools.partial(read_seeed_net_names, labels=labels),
        root=REPO / "third_party" / "seeed-pcb",
    )


def arduino_indexed(
    package: str,
    labels: str,
    table: str,
    read_table: typing.Callable[[str], tuple[ChipPin, ...]],
    extras: tuple[str, ...] = (),
) -> Source:
    return Source(
        package,
        (labels, table),
        functools.partial(read_indexed_pins, read_table=read_table, extras=extras),
    )


# DIP and SMD are two footprints of one board, so they take the same sources.
# The SMD files carry more pads, not different pins.
#
# `LED` is opted in where the Arduino variant defines the board's own LED
# with a number: `PIN_LED (17u)` on the XIAO RP2040, `LED_BUILTIN = 27` on
# the C5 and `= 15` on the C6, each in the file named below. The XIAO
# ESP32-C3's variant defines no LED at all -- `webui/boards/esp32c3.py`
# measured that -- so it opts nothing in, and the Zephyr connector files
# never claim one because a connector describes the header. It is an
# `on_board` label on the Board rows, not a pad: see `Board.on_board`.
_RP2040 = (
    zephyr_connector("xiao_rp2040", flat_gpio),
    arduino_pico("seeed_xiao_rp2040", extras=("LED",)),
)
_RP2350 = (
    zephyr_connector("xiao_rp2350", flat_gpio),
    arduino_pico("seeed_xiao_rp2350"),
)
#: The SMD's `EN`, pad 25, lands by position on the underside test point
#: TP4, whose net in Seeed's own board file is '/04 RP2350/RUN' (OH-290);
#: `LANDED_BY_POSITION` in the tests holds that join. The one RP2350 pad on it
#: is `RUN`, outside the GPIO numbering, so it is a caption and no row of
#: rp2350.py's `HEADER`. The SMD's alone: the DIP has no `EN` pad, and would
#: list a source that answered nothing.
_RP2350_SMD = _RP2350 + (
    seeed_pcb_traced("RP2350.kicad_pcb", "RP2350-A", (),
                     nets={"EN": "/04 RP2350/RUN"}),
)
_ESP32C3 = (
    zephyr_connector("xiao_esp32c3", flat_gpio),
    arduino_flat("arduino-esp32", "XIAO_ESP32C3"),
)
#: The SMD footprint's JTAG pads. With `BOOT` they are five pads read from
#: Seeed's own board file for each board (OH-200), the only source wired in
#: for them: no file the two boards read from a board-support package defines
#: any of the five -- not arduino-esp32's
#: `variants/XIAO_ESP32C5/pins_arduino.h` or
#: `variants/XIAO_ESP32C6/pins_arduino.h`, and not Zephyr's
#: `seeed_xiao_connector.dtsi` under `boards/seeed/xiao_esp32c5/` or
#: `boards/seeed/xiao_esp32c6/`. The board file is the board's own, which is
#: the strongest kind there is here (OH-173).
#:
#: **Only source wired in, not only statement.** Zephyr's board DTS for the
#: C5, `boards/seeed/xiao_esp32c5/xiao_esp32c5_hpcore.dts`, puts its
#: `boot_button` on `&gpio0 28` (lines 44-46): GPIO28, which is what the board
#: file's `Boot{slash}GPIO28` names, stated independently. It is recorded as a
#: cross-check and not wired in as a source; no reader here takes a pin from a
#: board DTS's `gpio-keys` node. The C6's board DTS has no boot button.
#: Measured 2026-10-08 at Zephyr 0a2e408 and arduino-esp32 2787dab.
#:
#: **Per board and not per chip**: Seeed's own file puts the C5's MTMS on
#: GPIO2 and the C6's on GPIO4, and the two disagree on every one of the
#: five, which is exactly OH-26's first trap. Each board's tuple below names
#: its own file, so neither can be copied to the other.
#:
#: The DIP footprint carries none of these pads and shares the tuple anyway,
#: as `_S3_FIXED` and the MG24's traced pair already do: a label its file has
#: no pad for resolves nothing there, and the chip's `HEADER` is the union
#: over both files (`header_table`).
_ESP32_JTAG = ("MTMS", "MTDI", "MTDO", "MTCK")
#: `ESP32-C5.kicad_pcb` names all five beside their pin -- `MTMS_GPIO2_ADC1_CH1`,
#: `MTDI_GPIO3_...`, `MTDO_GPIO5_...`, `MTCK_GPIO4_...` and
#: `Boot{slash}GPIO28` -- so one reader of its net names answers them.
#:
#: **EN is traced** (OH-290): the net Seeed names `EN` reaches one pad of the
#: ESP32-C5, which its footprint names `CHIP_PU`, so the SMD's `EN` is
#: captioned with it as the C6's is. Not a GPIO, so no row of the `HEADER`.
_ESP32C5 = (
    zephyr_connector("xiao_esp32c5", flat_gpio),
    arduino_flat("arduino-esp32", "XIAO_ESP32C5", extras=("LED",)),
    seeed_pcb("ESP32-C5.kicad_pcb", _ESP32_JTAG + ("BOOT",)),
    seeed_pcb_traced("ESP32-C5.kicad_pcb", "ESP32-C5", ("EN",)),
)
#: `ESP32-C6.kicad_pcb` names the JTAG four beside their pin --
#: `GPIO4{slash}MTMS` and so on -- and calls the strap's net simply `BOOT`.
#:
#: **So BOOT needs the tracer and not the net names**, which is worth writing
#: down because a first pass here said it was unreadable. The C6 module's own
#: pad on that net is named `GPIO9`, so `seeed_pcb_traced` answers it where
#: `seeed_pcb` cannot -- two readers over one file, and which one a label
#: needs is a property of how the vendor drew that sheet rather than of the
#: label. Each is asked only for what it answers: the net names leave `BOOT`
#: silently, and the tracer reaches the JTAG four on pads named `MTMS` and
#: the like, which are not pin names and so resolve nothing.
#:
#: `EN` reaches the C6's pad its footprint names `CHIP_PU` (OH-290), a
#: caption as the C5's is.
_ESP32C6 = (
    zephyr_connector("xiao_esp32c6", flat_gpio),
    arduino_flat("arduino-esp32", "XIAO_ESP32C6", extras=("LED",)),
    seeed_pcb("ESP32-C6.kicad_pcb", _ESP32_JTAG),
    seeed_pcb_traced("ESP32-C6.kicad_pcb", "ESP32-C6", ("BOOT", "EN")),
)
#: The ESP32-S3's JTAG and USB pads, which are the part's and not the board's
#: (OH-170 US-1). Seeed's own variant names none of them -- it defines
#: `LED_BUILTIN` and stops -- because a board variant lists what the board
#: chose, and a board chooses none of these. `arduino_chip` reads every
#: variant of the chip instead and refuses if they disagree. Measured
#: 2026-09-06: five esp32s3 variants define each of the six, and all five
#: agree on every one -- MTMS 42, MTDI 41, MTDO 40, MTCK 39, USB_DN 19,
#: USB_DP 20. A first draft of this comment said the USB pair rested on a
#: single variant; that came from a scan whose chip detection missed most
#: variants, and re-counting through `variants_of_chip` refuted it.
_S3_FIXED = ("MTMS", "MTDI", "MTDO", "MTCK", "USB_DN", "USB_DP")
_ESP32S3 = (
    zephyr_connector("xiao_esp32s3", flat_gpio),
    arduino_flat("arduino-esp32", "XIAO_ESP32S3"),
    arduino_chip("arduino-esp32", "esp32s3", _S3_FIXED),
)
#: `SWDIO` and `SWCLK` are ordinary GPIOs on this part, and Seeed's own
#: board file is what says which: the net named `SWDIO` reaches the
#: EFR32MG24's pad `PA02` and `SWCLK` reaches `PA01`. Traced rather than
#: read off a net name, because Seeed name these nets for the function and
#: leave the pin to the footprint.
#:
#: **The part is named because this board carries two.** An
#: `ATSAMD11D14A-UUT` sits beside the MG24 as the on-board debugger, its
#: pads are on nets with the same names, and its own `PA02` is a different
#: pin of a different chip. Its pads are `SAMD11_*` on the header and are
#: answered in words below, not with a number.
#:
#: **`MG24_EN` is traced from a net named for what it carries** (OH-224).
#: The SMD footprint's pad lands on the underside test point TP4, whose net
#: is `~{MG24_RESET}`; no net is named for the pad, so the net is named here
#: and the join is held by a test that reads the footprint beside the board
#: file. Traced, it reaches the EFR32MG24's `RESET` pad, which is outside the
#: part's numbering, so the board file names it as a caption (OH-172 slice
#: 2), and a vendor revision that renamed the net stops the run.
_MG24 = (
    zephyr_connector("xiao_mg24", silabs_port_pin),
    seeed_pcb_traced("MG24.kicad_pcb", "EFR32MG24", ("SWDIO", "SWCLK"),
                     nets={"MG24_EN": "~{MG24_RESET}"}),
    arduino_indexed(
        "silabs-arduino",
        "variants/xiao_mg24/pins_arduino.h",
        "variants/xiao_mg24/arduino_variant.cpp",
        read_silabs_pin_names,
    ),
)
# Zephyr still calls the SAMD21 XIAO by its original name, `seeeduino_xiao`.
_SAMD21 = (
    zephyr_connector("seeeduino_xiao", microchip_port_pin),
    arduino_indexed(
        "seeed-samd",
        "variants/XIAO_m0/variant.h",
        "variants/XIAO_m0/variant.cpp",
        read_samd_pin_description,
    ),
)
# Zephyr calls the nRF52840 XIAO `xiao_ble`. NFC1 and NFC2 are opted in by
# name: they really are P0.09 and P0.10, the nRF52840's NFC antenna pins.
#
# So are the board's three LEDs, as the C5, C6 and RP2040 opt in `LED`, and
# under the variant's own three names rather than one: the XIAO nRF52840's
# LED is an RGB part with a pin per colour, and `variant.h` writes
# `LED_RED (11)`, `LED_GREEN (13)` and `LED_BLUE (12)` as Arduino indices
# that `variant.cpp`'s table turns into pins, exactly as it does `D0`.
# `PIN_LED` and `LED_BUILTIN` are aliases of `LED_RED`, and an alias is not a
# number, so neither is read (`read_c_pin_constants`). OH-64's board module
# reads all three, which is why they are here: `pin_states` answers under
# `HEADER`, and a key it answers under that `HEADER` lacks is what
# `webui.api.level_keys` exists to catch.
_NRF52840 = (
    zephyr_connector("xiao_ble", nordic_flat_pin),
    arduino_indexed(
        "seeed-nrf52",
        "variants/Seeed_XIAO_nRF52840/variant.h",
        "variants/Seeed_XIAO_nRF52840/variant.cpp",
        read_nrf_pin_map,
        extras=("NFC1", "NFC2", "LED_RED", "LED_GREEN", "LED_BLUE"),
    ),
)
_NRF52840_LEDS = ("LED_RED", "LED_GREEN", "LED_BLUE")
# One source each: Nordic ships these boards inside nRF Connect rather than as
# an Arduino core, and Zephyr upstream already carries the same connector node.
#: `NFC1` and `NFC2` are GPIOs on this part when the NFC protection bit is
#: clear, and Seeed name them beside their pin -- `P1.02{slash}NFC1`. The
#: SAMD11 debug pads on the same board are NOT here: they belong to a second
#: chip and are OH-170 US-3's question, not this source's.
#:
#: **Underside pads are traced from nets named for what they carry**
#: (OH-224), as the MG24's `MG24_EN` is: each lands on an underside test
#: point by position, and the test that reads the footprint beside the board
#: file holds the net named here. `54L15_TX20` reaches the nRF54L15's P1.08
#: and `54L15_RX20` its P1.09, ordinary GPIOs, read off the footprint's own
#: pad names rather than off the nets'. `nRF54_EN` reaches its `~{RESET}`,
#: outside the numbering, which the board file names as a caption (OH-172
#: slice 2).
#:
#: **`USER_LED` is one of them, and the join is the one its old reason said
#: no file made** (OH-224's review). Seeed's board file calls the net
#: `P2.00{slash}USR_LED` and puts the MCU's own P2.00 pad, a green LED and a
#: test point on it; the pad is spelled `USER_LED` in the symbol library, and
#: until the footprint was read beside the board file nothing joined the two
#: spellings, so the pin was named in words and kept out of `chip_pin`. The
#: pad lands on that test point. Zephyr states the same pin independently,
#: as `led0 = <&gpio2 0>` in `xiao_nrf54l15_common.dtsi`; that is a
#: cross-check, held by a test, and not a source.
#:
#: **The pad Seeed label TX20 is the nRF54L15's receive line, and the label
#: is what disagrees.** Each of these says P1.08 receives:
#:   - Seeed's own board file names P1.08's net `SAMD11_TX`: the on-board
#:     debugger transmits on it.
#:   - silabs-arduino's `variants/xiao_mg24/pins_arduino.h` at 6128e93, line
#:     70, `#define PIN_SERIAL_RX (D11) // PA9`, on the sibling board where
#:     the same debugger's `SAMD11_TX` net is `PA09{slash}A11{slash}D11{slash}SAMD11_TX`.
#:   - Zephyr's `xiao_nrf54l15-pinctrl.dtsi` at 0a2e408 gives `uart20_default`
#:     `UART_RX` on P1.08 and `UART_TX` on P1.09, and puts `bias-pull-up` on
#:     the RX group alone.
#: `chip_pin` is P1.08 regardless, because it states where the pad's copper
#: goes and not which way a signal on it runs.
#:
#: **The nRF54's own debug pads are traced too** (OH-172 slice 2's review),
#: as the nRF54LM20A's are: Seeed name their nets `nRF54_SWDIO` and
#: `nRF54_SWCLK`, each on one pad of the part, `SWDIO` and `SWDCLK`, which
#: its footprint gives no port and bit. They were answered in words by a
#: reason while the same tracer captioned the nRF54LM20A's.
_NRF54L15 = (
    zephyr_connector("xiao_nrf54l15", nordic_port_pin),
    seeed_pcb("nRF54L15.kicad_pcb", ("NFC1", "NFC2")),
    seeed_pcb_traced("nRF54L15.kicad_pcb", "nRF54L15", ("nRF54_SWDIO", "nRF54_SWCLK"), nets={
        "54L15_TX20": "P1.08{slash}SAMD11_TX",
        "54L15_RX20": "P1.09{slash}SAMD11_RX",
        "nRF54_EN": "~{nRF54_RESET}",
        "USER_LED": "P2.00{slash}USR_LED",
    }),
)
#: **The NFC pair is P1.01 and P1.02 here and P1.02 and P1.03 on the
#: nRF54L15**, which is why every one of these reads its own board's file
#: rather than a sibling's. Two Nordic parts one generation apart, two
#: answers, and a family resemblance would have got one of them wrong --
#: OH-26's first trap, met again on parts closer than any it named.
#:
#: The nRF54's own debug pads are traced instead: Seeed name those nets for
#: the function and leave the pin to the footprint. Tracing them establishes
#: that they reach THIS part, on its pads `SWDIO_G2` and `SWDCLK_G1`, outside
#: the `Pn.nn` numbering, and the board file names each as a caption (OH-172
#: slice 2).
#:
#: **`SHPHLD` and `nRF54_RST` were asked for here and could never answer.**
#: `SHPHLD` is a pin of the board's nPM1300, not of the MCU; `nRF54_RST`'s
#: net is `~{nRF54_RESET}` and no net carries the pad's own name. Both are
#: answered by `Board.reasons`, so nothing changes by removing them -- but
#: while they were listed, a traced label that reached nothing was
#: indistinguishable from one that reached a dedicated pad, and
#: `read_seeed_traced` now refuses the first.
_NRF54LM20A = (
    zephyr_connector("xiao_nrf54lm20a", nordic_port_pin),
    seeed_pcb("nRF54LM20A.kicad_pcb", ("NFC1", "NFC2")),
    seeed_pcb_traced(
        "nRF54LM20A.kicad_pcb", "nRF54LM20A",
        ("nRF54_SWDIO", "nRF54_SWCLK"),
    ),
)

#: **A dedicated pad is not an unread label**, and the chip's own footprint in
#: the vendor's board file is what tells the two apart. The RP2350's footprint
#: in `third_party/seeed-pcb/RP2350.kicad_pcb` names thirty pads `GPIO0`
#: through `GPIO29` and names `SWDIO` (pad 25) and `SWDCLK` (pad 24)
#: separately, alongside the supplies, the QSPI flash pins, USB and the
#: crystal. A pin outside the GPIO numbering has no GPIO number to report.
_DEDICATED_DEBUG = (
    "a dedicated debug pad of the {chip}, not a GPIO: {where} names its {which} "
    "pads {gpio} and names this one {label!r} separately, alongside the "
    "supplies and the crystal, so there is no GPIO number for it to have"
)
#: **The three boards Seeed publish no `.kicad_pcb` for.** The RP2350's and
#: both Nordics' debug pads were answered by tracing the vendor's own board
#: file; `third_party/seeed-pcb/` holds none for the RP2040, the SAMD21 or the
#: nRF52840, so there is nothing here to trace and these six pads carried the
#: generic "no package defines this label" instead.
#:
#: What Seeed DO publish for each is a wiki page, fetched into
#: `third_party/seeed-xiao/document/` by the same command as the symbol
#: library, and every one of the three names SWD among the board's
#: interfaces. That is a source, and not having looked at it was the gap.
#:
#: **NOT claimed: that the silicon has no GPIO behind the pad.** The other
#: debug reasons say that because a footprint showed it; nothing here does.
#: It is true of some parts and false of others, and which is a fact about
#: the chip that no file in this tree states.
#:
#: **Also not claimed: that SWD sits outside the header pin count.** Only the
#: nRF52840's page is unambiguous, listing `1xSWD` beside `11xGPIO(PWM)`. The
#: RP2040's and the SAMD21's read either way -- "14 GPIO PINs, on which there
#: are ... 1 SWD Bonding pad interface" can be parsed with SWD inside or
#: outside the fourteen. So the sentence claims only what all three support:
#: the vendor documents the interface and publishes no pin number for it.
_SWD_DOCUMENTED = (
    "the SWD debug interface, which Seeed's own page for this board names: "
    "{where} says {quote!r}. No pin number for it is published anywhere in "
    "this tree -- no board-support package file this tool reads for this "
    "board mentions SWDIO or SWCLK, and Seeed publish no board CAD for this "
    "part as they do for the RP2350 and both nRF54s. NOT claimed: whether "
    "the chip has a GPIO behind this pad, which no file here states"
)
_RP2040_SWD = tuple(
    (label, _SWD_DOCUMENTED.format(
        where="XIAO-RP2040.md", quote="1 SWD Bonding pad interface"))
    for label in ("SWDIO", "SWCLK")
)
_SAMD21_SWD = tuple(
    (label, _SWD_DOCUMENTED.format(
        where="Seeeduino-XIAO.md", quote="1 SWD pad interface"))
    for label in ("SWDIO", "SWCLK")
)
_NRF52840_SWD = tuple(
    (label, _SWD_DOCUMENTED.format(
        where="XIAO_BLE.md", quote="1xSWD"))
    for label in ("SWDIO", "SWCLK")
)
_RP2350_DEBUG = tuple(
    (label, _DEDICATED_DEBUG.format(
        chip="RP2350", where="Seeed's own RP2350.kicad_pcb", which="thirty GPIO",
        gpio="GPIO0 through GPIO29", label=label))
    for label in ("SWDIO", "SWDCLK")
)
#: **BOOT is the flash's chip-select, and the copper says so where the net
#: names did not** (OH-209). OH-170 listed every net in `RP2350.kicad_pcb`,
#: found none called `BOOT`, and stopped. The pad's net is not named for the
#: pad; it is named for what the pad is.
#:
#: The SMD footprint's underside pads are the module's own underside test
#: points, matched by POSITION as OH-200's review matched the C5's and C6's:
#: the module's castellated edge, `MOUDLE14P-XIAO-HALF-HOLE` (U2), stands
#: unturned on the front with its pads 1-14 at the footprint's own x, so the
#: footprint's frame is U2's. In that frame every underside pad of
#: `XIAO-RP2350-SMD.kicad_mod` lands on one back-side `Test Point` within
#: 0.01 mm, and each pad whose label names a signal (`D11`-`D18`, `SWDIO`,
#: `SWDCLK`) lands on that signal's net. BOOT, pad 27, lands on TP2.
#:
#: TP2's net is `/04 RP2350/QSPI_SS`. On it: the RP2350's pad 60, whose
#: function the footprint names `QSPI_SS` apart from its `GPIO0`-`GPIO29`
#: pads; the `/CS` of U5, which the file describes as a 16Mbit SPI memory;
#: and R4 (1K), whose other net holds only the button K1, whose other side
#: is GND. Seeed's schematic, in the same
#: `RP2350.zip` the board file was taken from, prints `BOOT` beside TP2 --
#: the vendor's own label for the join the positions make, and it pairs its
#: other five names there (`3V3`, `GND`, `RUN`, `SWDCLK`, `SWDIO`) with test
#: points on nets carrying those names. Every clause of the reason but the
#: datasheet's is read back out of those files by
#: `test_the_rp2350_smd_boot_pad_is_the_flash_chip_select_in_seeeds_own_board_file`.
#:
#: **A reason and not a chip pin.** `chip_pin` here is a `GPIOn` of the
#: thirty, and QSPI_SS is not one of them. Why a button on that line is the
#: BOOT button is the RP2350 Datasheet's, release 8, fetched from
#: https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf, sha256
#: a638d6780da919162660691bfa02c6dcf7c2a0b6e9f18e2d7519c80b664a2e39: section
#: 5.2.8, "BOOTSEL (USB/UART) boot", has the bootrom sample QSPI CSn shortly
#: after reset and enter BOOTSEL if it is driven low, and the "Check BOOTSEL"
#: step of 5.2.2 calls that "QSPI CSn is low (BOOTSEL button)". Cited, not
#: copied: CC BY-ND. The datasheet explains the wiring; the wiring is read
#: from Seeed's file.
_RP2350_BOOT = (
    ("BOOT",
     "the RP2350's flash chip-select, QSPI_SS, which is outside its GPIO0 "
     "through GPIO29 numbering: in Seeed's own RP2350.kicad_pcb this pad lands "
     "on the underside test point TP2, whose net '/04 RP2350/QSPI_SS' carries "
     "the RP2350's pad 60 'QSPI_SS' and the '/CS' of U5, a 16Mbit SPI "
     "memory, and runs through R4 (1K) to the button K1, whose other side is "
     "GND; Seeed's schematic in the same RP2350.zip, '04 RP2350.kicad_sch', "
     "prints 'BOOT' beside TP2. The RP2350 Datasheet, release 8, section "
     "5.2.8 'BOOTSEL (USB/UART) boot', has the bootrom sample QSPI CSn shortly "
     "after reset and enter BOOTSEL if it is driven low, so this pad is that "
     "strap and there is no GPIO number for it to have"),
)
#: **The C3's EN is the one XIAO SMD EN pad not captioned** (OH-290), and
#: not because its copper is unread: Seeed's `ESP32-C3.kicad_pcb` puts the
#: net `EN` on the ESP32-C3FH4's pad 7, as the C5's and C6's files put theirs
#: on a pad they name `CHIP_PU`. Its footprint names a pin function on none of
#: its pads, so what the file joins the label to is a pad number, and this
#: tool reads no pin from a pad number. No source the C3 boards resolve from
#: reads this file; the digest says which copy the sentence was read from,
#: and `test_the_xiao_esp32_smd_en_pads_say_what_seeeds_own_board_files_join_them_to`
#: reads every clause of it back.
_ESP32C3_EN = (
    ("EN",
     "Seeed's own ESP32-C3.kicad_pcb (sha256:fe4d97040b09) puts the net named "
     "for this label, 'EN', on pad 7 of the ESP32-C3FH4, and names a pin "
     "function on none of that footprint's pads, so the file joins this pad "
     "to a pad number and not to a pin; no pin is read here from a pad "
     "number, where the C5's and C6's own board files name the pad their EN "
     "reaches 'CHIP_PU'"),
)
# The nRF54L15's own debug pads carry no reason since OH-172 slice 2's
# review: `_NRF54L15` traces them, and the board file names each pad.

#: **A pin of the wrong chip is worse than no pin**, so these are answered in
#: words. `chip_pin` means "the pin of THIS board's MCU that this pad
#: reaches", and every label below reaches the on-board debugger instead --
#: an `ATSAMD11D14A-UUT`, which Seeed's own board files name beside the main
#: part. Traced, the MG24's `SAMD11_SWDIO` reaches that chip's `PA31` and
#: `SAMD11_SWCLK` its `PA30`; writing either into `chip_pin` would put a
#: SAMD11 pin in a field the page reads as an MG24 pin, and the page has no
#: way to tell.
_SECOND_CHIP = (
    "this pad reaches the on-board debugger, an ATSAMD11D14A, and not this "
    "board's own MCU; `chip_pin` names a pin of the board's MCU, so a number "
    "here would be a pin of the wrong chip. Seeed's own board file names both "
    "parts, and the debugger's pins are reachable from it if they are ever "
    "wanted under a field that says which chip it means"
)
#: **"Reaches" is a topology claim and only six of these nine were traced.**
#: `SAMD11_SWDIO` and `SAMD11_SWCLK` sit on a net of their own name on the
#: debugger's own footprint, on all three boards that carry them. `SAMD11_EN`
#: and `SAMD11_RST2` sit on no net of that name anywhere in the vendor's
#: file, so where they go has not been read and the sentence must not say.
#:
#: This is the same split `nRF54_RST` already forced: a category claim, that
#: the label is not the board's MCU, is provable from the label and from what
#: `chip_pin` means. A topology claim needs a trace. Saying both in one
#: sentence made three pads assert something nothing had looked up.
_SECOND_CHIP_UNTRACED = (
    "this pad is named for the on-board debugger, an ATSAMD11D14A, and not "
    "for this board's own MCU; `chip_pin` names a pin of the board's MCU, so "
    "a number here would be a pin of the wrong chip. NOT claimed: which pin "
    "it reaches. No net in Seeed's own board file carries this pad's name, "
    "so unlike the SWDIO and SWCLK pads on the same header nothing here was "
    "traced"
)
_SAMD11_TRACED = ("SAMD11_SWDIO", "SAMD11_SWCLK")
_SAMD11_UNTRACED = ("SAMD11_EN", "SAMD11_RST2")
_MG24_DEBUGGER = (
    tuple((label, _SECOND_CHIP) for label in _SAMD11_TRACED)
    + tuple((label, _SECOND_CHIP_UNTRACED) for label in _SAMD11_UNTRACED)
)

#: **D13 and D14 are on the far side of a 0R link** (OH-231). Seeed's
#: `XIAO STM32C5.kicad_pcb` puts each pad's test point (TP7, TP8) on a net of
#: that point and one 0R resistor (R45, R46) and nothing else; the resistor's
#: other end is the net `D13{slash}FDCAN2_RX{slash}PB5`, on the MCU's pad 41
#: (and U3's `RXD_4`), or `D14{slash}FDCAN2_TX{slash}PB13`, on pad 26 (and
#: U3's `TXD_1`). This tracer follows one net and never crosses a part, so the
#: pin is named in the reason and `chip_pin` stays null. D11, D12 and D15 land
#: on nets named for them and are traced as `STM32C5_BOOT` is.
_STM32C5_ZERO_OHM = (
    ("D13", "Seeed's `XIAO STM32C5.kicad_pcb` puts this pad's test point on the "
            "net `Net-(TP7-T)`, which holds only the 0R resistor R45 and no pad "
            "of the STM32C5A3CG; R45's other end is the net "
            "`D13{slash}FDCAN2_RX{slash}PB5`, on the MCU's pad 41, `PB5`. So the "
            "pin is reached through a 0R link and not by this pad's own net, "
            "which is what `chip_pin` records, and it is left null"),
    ("D14", "Seeed's `XIAO STM32C5.kicad_pcb` puts this pad's test point on the "
            "net `Net-(TP8-T)`, which holds only the 0R resistor R46 and no pad "
            "of the STM32C5A3CG; R46's other end is the net "
            "`D14{slash}FDCAN2_TX{slash}PB13`, on the MCU's pad 26, `PB13`. So "
            "the pin is reached through a 0R link and not by this pad's own "
            "net, which is what `chip_pin` records, and it is left null"),
)

#: **The pads that are rails or nothing** (OH-231). Their generic reason said
#: "no board-support package covers this board at all, and the vendor's own CAD
#: does not name a pin beside this pad", which is false of a pad that is ground:
#: each is read from Seeed's board file instead, by the net its pad lands on --
#: except pad 35, the `GND` pad under the module, which lands on no test point
#: and no U10 pad, so it is ground by its label and the reason says so. `NC` is three pads on test
#: points TP16-TP18, each on a net of that one pad (`unconnected-(TP16-T-Pad1)`
#: and so on); `GND` reaches the MCU on `VREF-` and four `VSS` pads; `VBAT`
#: and `VBUS` reach no pad of it; `VOUT_3V3` reaches it on `VREF+` and two
#: `VDD` pads.
_STM32C5_RAILS = (
    ("NC", "Seeed's `XIAO STM32C5.kicad_pcb` puts each of these pads on a test "
           "point (TP16, TP17, TP18) whose net is `unconnected-(TPn-T-Pad1)`, "
           "a net of that one pad, so it is connected to nothing, the MCU "
           "included"),
    ("GND", "the ground rail, not a pin: in Seeed's `XIAO STM32C5.kicad_pcb` the "
            "net `GND` reaches the STM32C5A3CG only on its `VREF-` and `VSS` pads. "
            "Pad 35, under the module, lands on no test point there and is ground "
            "by its label alone, not by a join"),
    ("VBAT", "a supply rail, not a pin: in Seeed's `XIAO STM32C5.kicad_pcb` the "
             "net `VBAT` reaches no pad of the STM32C5A3CG"),
    ("VBUS", "a supply rail, not a pin: in Seeed's `XIAO STM32C5.kicad_pcb` the "
             "net `VBUS` reaches no pad of the STM32C5A3CG"),
    ("VOUT_3V3", "the 3.3 V rail, not a pin: in Seeed's `XIAO STM32C5.kicad_pcb` "
                 "the net `VOUT_3V3` reaches the STM32C5A3CG only on its `VDD` "
                 "and `VREF+` pads"),
)

#: **The STM32C5's USB pair is reached through a series resistor, and the
#: reason says so** (OH-231). Seeed's `XIAO STM32C5.kicad_pcb` puts the
#: underside pad's test point on the net `USB_D-`, which holds the USB-C
#: connector USB1, the ESD diode D5, the 27R resistor R19 and no pad of the
#: STM32C5A3CG; R19's other end is the net `USB_DN`, on the MCU's pad 32,
#: `PA11`. The `D+` side is the same through R18, D6 and `USB_DP` on pad 33,
#: `PA12`. This tracer follows one net and never crosses a part, so the pin is
#: named here and `chip_pin` stays null.
#: `test_the_xiao_stm32c5_reset_and_boot_are_captions_and_the_rest_say_what_they_reach`
#: reads every clause back out of the board file.
_STM32C5_USB = (
    ("USB_D-", "Seeed's `XIAO STM32C5.kicad_pcb` puts this pad's test point on "
               "the net `USB_D-`, which holds the USB-C connector USB1, the ESD "
               "diode D5 and the 27R resistor R19 and no pad of the STM32C5A3CG; "
               "R19's other end is the net `USB_DN`, on the MCU's pad 32, `PA11`. "
               "So the pin is reached through a series resistor and not by this "
               "pad's own net, which is what `chip_pin` records, and it is left null"),
    ("USB_D+", "Seeed's `XIAO STM32C5.kicad_pcb` puts this pad's test point on "
               "the net `USB_D+`, which holds the USB-C connector USB1, the ESD "
               "diode D6 and the 27R resistor R18 and no pad of the STM32C5A3CG; "
               "R18's other end is the net `USB_DP`, on the MCU's pad 33, `PA12`. "
               "So the pin is reached through a series resistor and not by this "
               "pad's own net, which is what `chip_pin` records, and it is left null"),
)

#: **CANH and CANL are the bus side of the CAN FD transceiver, not an MCU pin**
#: (OH-231). Seeed's board file puts each pad's test point on a net whose
#: only active pad is U3's (value `CAN FD`): `CANH` on U3's `CANH_7`, `CANL` on
#: its `CANL_6`. The MCU reaches U3 on the other side, through `D14`'s and
#: `D13`'s nets (`TXD_1`, `RXD_4`).
_STM32C5_CAN = (
    ("CANH", "a pin of the CAN FD transceiver U3, not of the STM32C5A3CG: "
             "Seeed's `XIAO STM32C5.kicad_pcb` puts this pad's test point on a "
             "net whose only IC pad is U3's `CANH_7` (with the jumper JP1), the "
             "bus side of the transceiver. The MCU is on U3's other side, "
             "through the nets of `D14` (`TXD_1`) and `D13` (`RXD_4`)"),
    ("CANL", "a pin of the CAN FD transceiver U3, not of the STM32C5A3CG: "
             "Seeed's `XIAO STM32C5.kicad_pcb` puts this pad's test point on a "
             "net whose only IC pad is U3's `CANL_6` (with the termination "
             "resistors R34, R35 and R37), the bus side of the transceiver. The "
             "MCU is on U3's other side, through the nets of `D14` (`TXD_1`) and "
             "`D13` (`RXD_4`)"),
)

# **The nRF54LM20A's own debug pads carry no reason.** Its footprint names
# them `SWDIO_G2` and `SWDCLK_G1`, outside the `Pn.nn` numbering, and the
# tracer names each as a caption (OH-172 slice 2), which a reason never
# overrides. The RP2350's and the nRF54L15's are not traced, so theirs stay.

#: **Reset, which is neither a GPIO nor a debug pad.** Seeed's own
#: `nRF54LM20A.kicad_pcb` gives the MCU footprint a pad `nRESET_F2` on the net
#: `~{nRF54_RESET}`, apart from all sixty-six of its `Pn.nn` pads. A part's
#: reset is a dedicated pin, so there is no port and bit for this label to
#: name -- the same fact `_DEDICATED_DEBUG` states about SWDIO and SWCLK, and
#: the reason this one said "no package defines this label" instead was that
#: nobody had written it down.
#:
#: **What is NOT claimed here: that this pad is on that net.** No net in that
#: file is called `nRF54_RST`; the nearest, `nRF54_RST_CTL`, runs from the
#: on-board ATSAMD11 debugger's `PA04_A3` to the gate of an LN237N3T5G whose
#: drain sits on `~{nRF54_RESET}`. So the board's reset line is switched
#: rather than driven straight through, and which side of that switch this
#: exposed pad is on has not been read. It does not need to be: the sentence
#: below is about the part's reset being a dedicated pin, which is true either
#: way, and a `why_null` that claimed a trace it had not followed would be the
#: mistake this ticket has already had to correct twice.
_DEDICATED_RESET = (
    "a reset pad of the {chip}, not a GPIO: {where} names that part's reset "
    "{pin!r} on the net {net!r}, apart from all {which} of its pads numbered "
    "{gpio}. A reset is a dedicated pin of the silicon, so there is no GPIO "
    "number for this label to have"
)
_NRF54LM20A_RESET = (
    ("nRF54_RST", _DEDICATED_RESET.format(
        chip="nRF54LM20A", where="Seeed's own nRF54LM20A.kicad_pcb",
        pin="nRESET_F2", net="~{nRF54_RESET}", which="sixty-six",
        gpio="P0.00 through P3.12 by port and bit")),
)

# **Where the pad's own net WAS followed, the reset is a caption** (OH-224,
# OH-172 slice 2). The MG24 and nRF54L15 SMD footprints' `EN` pads land on
# an underside test point each, by position; `seeed_pcb_traced` follows that
# point's net to the part's reset pad, and the board file names that pad as
# `chip_pin`. So neither carries a reason here.

#: **A third chip, and not even a microcontroller.** `SHPHLD` reaches an
#: `nPM1300-CAAA` -- Nordic's power-management IC -- on its `SHPHLD_D4` pad.
#: Ship-hold is that part's own function, so the label names nothing on the
#: board's MCU at all, which is a different answer again from a debugger's
#: pin and from a dedicated debug pad.
_POWER_IC = (
    "this pad reaches the board's power-management IC, an nPM1300, on its "
    "SHPHLD_D4 pin -- not the board's MCU and not its debugger. `chip_pin` "
    "names a pin of the board's MCU, and this label names none. Read from "
    "Seeed's own nRF54LM20A.kicad_pcb, which carries all three parts"
)
_NRF54LM20A_OTHER = (("SHPHLD", _POWER_IC),)

BOARDS = {
    "XIAO-ESP32-C3-DIP": Board("ESP32-C3", _ESP32C3),
    "XIAO-ESP32-C3-DIP-SMD": Board("ESP32-C3", _ESP32C3, reasons=_ESP32C3_EN),
    "XIAO-ESP32-C3-SMD": Board("ESP32-C3", _ESP32C3, reasons=_ESP32C3_EN),
    "XIAO-ESP32-C5-DIP": Board("ESP32-C5", _ESP32C5, on_board=("LED",)),
    "XIAO-ESP32-C5-SMD": Board("ESP32-C5", _ESP32C5, on_board=("LED",)),
    "XIAO-ESP32-C6-DIP": Board("ESP32-C6", _ESP32C6, on_board=("LED",)),
    "XIAO-ESP32-C6-SMD": Board("ESP32-C6", _ESP32C6, on_board=("LED",)),
    "XIAO-ESP32-S3-DIP": Board("ESP32-S3", _ESP32S3),
    "XIAO-ESP32-S3-SMD": Board("ESP32-S3", _ESP32S3),
    "XIAO-ESP32-S3-SMD_PAD": Board("ESP32-S3", _ESP32S3),
    "XIAO-MG24-DIP": Board("EFR32MG24", _MG24),
    "XIAO-MG24-SMD": Board("EFR32MG24", _MG24, reasons=_MG24_DEBUGGER),
    "XIAO-RP2040-DIP": Board("RP2040", _RP2040, on_board=("LED",)),
    "XIAO-RP2040-SMD": Board(
        "RP2040", _RP2040, on_board=("LED",), reasons=_RP2040_SWD
    ),
    "XIAO-RP2350-DIP": Board("RP2350", _RP2350),
    "XIAO-RP2350-SMD": Board(
        "RP2350", _RP2350_SMD, reasons=_RP2350_DEBUG + _RP2350_BOOT
    ),
    "XIAO-SAMD21-DIP": Board("SAMD21", _SAMD21),
    "XIAO-SAMD21-SMD": Board("SAMD21", _SAMD21, reasons=_SAMD21_SWD),
    # The one board no board-support package covers: this tree fetches no
    # firmware for it. Seeed publishes its KiCad project (OH-231), and the
    # header's D0-D10 and the two SWD pads are followed through that board
    # file's copper to the STM32C5A3CG's pads, as are D11, D12 and D15 (nets
    # named for them, on underside test points held by position in
    # `test_the_xiao_stm32c5_underside_pads_land_on_the_nets_the_registry_reads`)
    # and the BOOT and reset pads. D13, D14, USB and CAN are reached through a
    # part, which this tracer never crosses, so they carry reasons.
    "XIAO-STM32C5-SMD": Board(
        "STM32C5",
        (seeed_xiao_stm32c5(
            tuple(f"D{n}" for n in range(13)) + ("D15", "SWDIO", "SWCLK", "STM32C5_BOOT"),
            nets={"STM32C5_RST": "~{STM32C5_RESET}"}),),
        reasons=_STM32C5_ZERO_OHM + _STM32C5_USB + _STM32C5_CAN + _STM32C5_RAILS,
        not_read="Seeed's own Zephyr board for the STM32C5 (platform-seeedboards, "
                 "OH-231) is published and is not read here",
    ),
    "XIAO-nRF52840-DIP": Board("nRF52840", _NRF52840, on_board=_NRF52840_LEDS),
    "XIAO-nRF52840-SMD": Board(
        "nRF52840", _NRF52840, on_board=_NRF52840_LEDS, reasons=_NRF52840_SWD
    ),
    "XIAO-nRF54LM20A-DIP": Board(
        "nRF54LM20A", _NRF54LM20A, reasons=_NRF54LM20A_OTHER
    ),
    "XIAO-nRF54LM20A-SMD": Board(
        "nRF54LM20A", _NRF54LM20A,
        reasons=_MG24_DEBUGGER + _NRF54LM20A_RESET + _NRF54LM20A_OTHER,
    ),
    "XIAO-nRF54l15-DIP": Board("nRF54L15", _NRF54L15),
    "XIAO-nRF54l15-SMD": Board(
        "nRF54L15", _NRF54L15,
        reasons=_MG24_DEBUGGER,
    ),
}


def read_row_pins(texts: tuple[str, ...], *, extras: tuple[str, ...] = ()) -> dict[str, ChipPin]:
    """A row's flat variant, as `read_flat_pins` reads it, except that it
    may number no `D<n>` where the row opts in no label: a row's pins can
    all be its traced copper's, and the Olimex ESP32-C3-DevKit-Lipo's
    variant numbers `TX`, `SDA`, `A0` and the like and no `D<n>` (OH-194).
    Then it names no pad. A file that numbers no pin at all is refused."""
    (text,) = texts
    constants = read_c_pin_constants(text)
    if not constants:
        raise PindefError("the variant numbers no pin at all; it is not a pin table")
    if extras or any(_D_LABEL.match(label) for label in constants):
        return read_flat_pins(texts, extras=extras)
    return {}


def variant_source(entry: board_manifest.Row) -> Source:
    """A row's variant, by the labels the row opts in: through the
    preprocessor for arduino-pico (OH-181), read flat for the others, by
    `read_row_pins`."""
    if entry.package == "arduino-pico":
        return arduino_pico(entry.variant, extras=entry.labels)
    return Source(
        entry.package,
        (f"variants/{entry.variant}/pins_arduino.h",),
        functools.partial(read_row_pins, extras=entry.labels),
    )


#: The reader a row's own CAD is traced by, by the file's suffix.
TRACED_READERS = {".brd": read_eagle_traced, ".kicad_pcb": read_kicad_traced}


def manifest_board(entry: board_manifest.Row) -> Board:
    """A row's board: its variant, by the labels the row opts in, and its own
    CAD traced to its chip (OH-178), registered as the package `entry.source`."""
    sources = [variant_source(entry)]
    if entry.pin_table is not None:
        suffix = pathlib.PurePosixPath(entry.cad).suffix.lower()
        if suffix not in TRACED_READERS:
            raise PindefError(
                f"{entry.board}: {entry.cad} is not traced by anything here; a "
                f"row's own CAD is traced from {sorted(TRACED_READERS)}"
            )
        root = board_sources.source(entry.source).dest(REPO)
        sources.append(Source(
            entry.source,
            (entry.cad,),
            functools.partial(TRACED_READERS[suffix], path=root / entry.cad,
                              select=entry.select, table=entry.pin_table),
            root=root,
        ))
    return Board(entry.chip, tuple(sources), reasons=entry.reasons)


#: Each row's own CAD, a source like `seeed-pcb`: fetched by
#: `tools/get_board_sources.py`, and CAD rather than firmware.
PACKAGES.update({
    entry.source: Package(
        entry.source,
        board_sources.source(entry.source).fetch.url,
        (),
        board_sources.source(entry.source).licence.name,
        cloned=False,
        firmware=False,
        fetch=f"python tools/get_board_sources.py {entry.source}",
        pin_table=entry.pin_table,
    )
    for entry in board_manifest.ROWS if entry.pin_table is not None
})

#: Boards that are rows in `tools/board_manifest.py` (OH-176), each read from
#: the one variant its row names, with the labels its row opts in, and from
#: its own CAD. Registered like any other, and kept out of one thing: a chip
#: module's table, which is keyed by the labels of the other boards of that
#: chip. One chip has one table, and a row brings labels of its own.
MANIFEST: dict[str, Board] = {
    entry.board: manifest_board(entry) for entry in board_manifest.ROWS
}
if set(MANIFEST) & set(BOARDS):
    raise PindefError(
        f"tools/board_manifest.py has a row for {sorted(set(MANIFEST) & set(BOARDS))}, "
        f"which BOARDS already registers; a row may not replace a board"
    )
BOARDS.update(MANIFEST)


# --------------------------------------------------------------------------
# Resolving a board
# --------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Claim:
    """One package's answer for one label, and the file that gave it.

    `pin` is None only for a traced source whose net reaches pads its table
    gives no GPIO: an answer, and one a pin from another source disputes.
    """

    pin: ChipPin | None
    #: `zephyr boards/seeed/xiao_rp2040/seeed_xiao_connector.dtsi @ 0a2e408`,
    #: in the spirit of the `derivation` field already naming a footprint.
    source: str
    #: The `Package` the claim was read from, which a manifest board's file
    #: names per pad as `chip_pin_from`.
    package: str = ""
    #: A traced source's path, `Traced.via`, which `source` ends with.
    via: str = ""
    #: The claim was read from files about other boards carrying the same
    #: part: `Source.family`.
    family: bool = False


@dataclasses.dataclass(frozen=True)
class Resolved:
    """A pad on the board, and everything the packages say about its label."""

    #: The footprint's pad number, or None for an `on_board` pin, which has
    #: a label and a package's claim and nowhere on the board to be.
    pad: str | None
    label: str
    #: The alternative a package recognised. `D9/BOOT` is one pad silkscreened
    #: twice, and it is `D9` that the packages define.
    matched: str | None
    claims: tuple[Claim, ...]


def alternatives(label: str) -> tuple[str, ...]:
    """`D9/BOOT` is one pad wearing two names; try each of them. A KiCad
    net's `/` is written `{slash}`, so SparkFun's `IO23{slash}SDA` is `IO23`
    and `SDA` (OH-194)."""
    return tuple(part.strip() for part in re.split(r"/|\{slash\}", label) if part.strip())


def agree(claims: tuple[Claim, ...]) -> ChipPin | None:
    """The one pin every claim names, or None when they do not all name it.

    A claim naming a pin without numbering it does not contradict one that
    numbers it: Zephyr's `&gpio1 11` says P1.11 and stops, while the nRF52840
    Arduino core's table says P1.11 *and* calls it 43. So names must be equal,
    and indices must be equal or absent. A claim of no pin agrees with nothing.
    """
    if not claims or any(claim.pin is None for claim in claims):
        return None
    names = {claim.pin.name for claim in claims}
    if len(names) != 1:
        return None
    indices = {claim.pin.index for claim in claims if claim.pin.index is not None}
    if len(indices) > 1:
        return None
    return ChipPin(names.pop(), indices.pop() if indices else None)


def _digest(texts: tuple[str, ...]) -> str:
    """The first twelve hex of a sha256 over the files a source read.

    For sources that are not a git checkout. Stable across machines and across
    a re-download of the same file, which a commit id would not be.
    """
    digest = hashlib.sha256()
    for text in texts:
        digest.update(text.encode("utf-8"))
    return digest.hexdigest()[:12]


def revision(checkout: pathlib.Path) -> str:
    """The short commit a package checkout is at, so a claim can be re-read."""
    result = subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise PindefError(
            f"cannot read the revision of {checkout}: git exited "
            f"{result.returncode}, {result.stderr.strip()!r}"
        )
    return result.stdout.strip()


def published_pins(board: Board, bsp_dir: pathlib.Path) -> dict[str, list[Claim]]:
    """Every claim every package covering this board makes, keyed by label."""
    claims: dict[str, list[Claim]] = {}
    for source in board.sources:
        checkout = source.root if source.root is not None else bsp_dir / source.package
        if not checkout.is_dir():
            raise PindefError(
                f"{checkout} is missing; "
                f"{PACKAGES[source.package].how_to_fetch()}"
            )
        texts = []
        # `expand` names files the source could not know until it read the
        # package's own board table; `paths` is still what the citation says,
        # because "every esp32s3 variant at this revision" is the honest
        # description and a list of thirty filenames is not.
        wanted = source.expand(checkout) if source.expand else source.paths
        for relative in wanted:
            path = checkout / relative
            if not path.is_file():
                raise PindefError(
                    f"{path} is missing from the {source.package} checkout at "
                    f"{revision(checkout)}; the sparse-checkout may be stale, "
                    f"or the package may have renamed the variant"
                )
            texts.append(path.read_text(encoding="utf-8", errors="replace"))
        # Every path, not just the first: on the nRF52840, SAMD21 and MG24
        # the labels are in one file and the pin table in another, and the
        # answer is not checkable without both.
        # **The digest is the identifier because neither of these checkouts
        # is one `revision()` can read**, which looks at
        # `third_party/bsp/<name>`. The two `cloned=False` packages are not
        # alike beyond that, and a first draft of this comment described only
        # one of them:
        #
        #   seeed-pcb    a zip extracted into the working tree, with no `.git`
        #                of its own -- so `git rev-parse` there answers with
        #                OpenHardware's OWN head, a revision that says nothing
        #                about the vendor's file and moves every time this
        #                project commits. That is the trap this guards.
        #   seeed-xiao   a real git checkout with its own head (`f07e6ff` when
        #                measured), so the trap above does NOT apply to it.
        #
        # The digest still wins for both: it names the bytes that were read,
        # which is what a reader compares a fresh download against, and it is
        # the same answer whether or not the source happens to carry history.
        stamp = (f"sha256:{_digest(texts)}" if source.root is not None
                 else revision(checkout))
        pins, cited = source.pins(checkout, tuple(texts))
        citation = f"{source.package} {', '.join(cited)} @ {stamp}"
        for label, found in pins.items():
            claims.setdefault(label, []).append(
                Claim(found.pin, f"{citation}: {found.via}", source.package, found.via,
                      source.family)
                if isinstance(found, Traced)
                else Claim(found, citation, source.package, family=source.family))
    return claims


def board_path(name: str, boards_dir: pathlib.Path = BOARDS_DIR) -> pathlib.Path:
    """The board file a registry name stands for, or an error naming both."""
    if name not in BOARDS:
        raise PindefError(f"no registry entry for {name!r}. Known: {sorted(BOARDS)}")
    path = boards_dir / f"{name}.json"
    if not path.is_file():
        raise PindefError(f"{path} does not exist, but {name!r} is in the registry")
    return path


def resolve(
    name: str,
    bsp_dir: pathlib.Path = BSP_DIR,
    boards_dir: pathlib.Path = BOARDS_DIR,
) -> tuple[list[Resolved], list[Resolved]]:
    """Join one board file's pads against what the packages publish.

    Two lists: the pads, in the file's order, and then the board's `on_board`
    labels -- pins with no pad, so `pad` is None on those and `matched` is
    the label itself. Kept apart because a caller counting pads must not
    count the LED as one, and a caller drawing the LED has nowhere to put it.
    """
    pads = json.loads(board_path(name, boards_dir).read_text(encoding="utf-8"))["pads"]
    board = BOARDS[name]
    claims = published_pins(board, bsp_dir)

    resolved = []
    for pad in pads:
        matched = next((alt for alt in alternatives(pad["label"]) if alt in claims), None)
        found = list(claims[matched]) if matched else []
        # A traced source keys its claim by the pad's whole label, which is
        # the net it traced: `IO6/SDA`, where the variant's claim is `SDA`.
        if pad["label"] != matched and pad["label"] in claims:
            found += claims[pad["label"]]
            matched = matched or pad["label"]
        resolved.append(
            Resolved(
                pad=pad["pad"],
                label=pad["label"],
                matched=matched,
                claims=tuple(found),
            )
        )
    on_board = [
        Resolved(
            pad=None,
            label=label,
            matched=label if label in claims else None,
            claims=tuple(claims.get(label, ())),
        )
        for label in board.on_board
    ]
    return resolved, on_board


# --------------------------------------------------------------------------
# The report
# --------------------------------------------------------------------------

DERIVATION = (
    "Generated by tools/import_pindefs.py from the board-support packages "
    "named in each pad's `sources`, at the revisions in `packages`. Nothing "
    "was inferred from the CAD, the silkscreen or a pinout image: a label "
    "resolves only when a package states it, and every pad below carries the "
    "file that stated it."
)

#: The board FILE's version of the sentence: its pads carry no `sources`
#: list, so it points at the command that prints them instead.
BOARD_DERIVATION = (
    "Generated by tools/import_pindefs.py from the board-support packages in "
    "`packages`, at those revisions. Nothing was inferred from the CAD, the "
    "silkscreen or a pinout image: a label resolves only when every package "
    "covering the board that defines it names the same pin, and "
    "`python tools/import_pindefs.py <board>` prints the file that named it."
)

#: And for a board no package covers, where the sentence above would cite an
#: empty list as though something had been read from it. `{why}` is the field
#: a null pad says why in: the board file's `why_null`, and the `reason` of
#: the report `board_report` prints, which printed `DERIVATION` for this
#: board -- "from the board-support packages" where none covers it -- until
#: OH-203.
_UNCOVERED = (
    "Generated by tools/import_pindefs.py, which found no board-support package "
    "covering this board. Anything named in `packages` is a source read anyway "
    "-- the vendor's own CAD rather than firmware -- and resolves a pad only "
    "where it names the pin outright. Every pad it does not reach is null and "
    "says why in its own `{why}`."
)
BOARD_DERIVATION_UNCOVERED = _UNCOVERED.format(why="why_null")
DERIVATION_UNCOVERED = _UNCOVERED.format(why="reason")

#: **How a typed reason is known to cite the vendor's board CAD** (OH-203).
#: `Board.reasons` is prose, `(label, why)`, and nothing beside it says which
#: file a reason read, so this matches the words every such reason in
#: `BOARDS` cites one with -- "Seeed's own" and then a `.kicad_pcb` file's
#: name or "board file" -- and nothing wider. The `_SWD_DOCUMENTED` reasons
#: say "Seeed publish no board CAD for this part" and cite a wiki page; they
#: do not match, and must not. What it finds on a manifest board
#: is never written: `MANIFEST_DERIVATION` names that board's CAD already.
CITES_BOARD_CAD = re.compile(r"Seeed's own (?:\S+\.kicad_pcb|board file)")


def cad_reasons_clause(cited: tuple[str, ...]) -> str:
    """What a covered board's derivation ends with where a null pad's reason
    cites the vendor's own board CAD, and nothing where none does (OH-203).

    `cited` is those pads' labels, from `read_off_cad`. A reason is typed in
    `Board.reasons`, not read from a source in `packages`, so the CAD it cites
    need not be one of them: on the RP2350 SMD it is Seeed's RP2350.kicad_pcb,
    and no pin of that board is read from it.
    """
    if not cited:
        return ""
    return (
        " The reason given for " + ("" if len(cited) == 1 else "each of ")
        + ", ".join(f"`{label}`" for label in cited)
        + " having no `chip_pin` cites the vendor's own board CAD."
    )


def packages_derivation(sentence: str, cited: tuple[str, ...]) -> str:
    """`sentence` -- `DERIVATION` printed, `BOARD_DERIVATION` in the file --
    for a covered board every pin of which a board-support package named.

    Where a null pad's reason cites the vendor's CAD (OH-203), "Nothing was
    inferred from the CAD" is said of `chip_pin` alone, which is the half
    that was true, and `cad_reasons_clause` names those pads. Where none
    does, `sentence` byte for byte.
    """
    if not cited:
        return sentence
    return (
        sentence.replace("Nothing was inferred from the CAD",
                         "No `chip_pin` was inferred from the CAD")
        + cad_reasons_clause(cited)
    )


def board_derivation_with_cad(cad: tuple[str, ...], answered: tuple[str, ...],
                              firmware: tuple[str, ...], cited: tuple[str, ...]) -> str:
    """`BOARD_DERIVATION` for a covered board some of whose pins a source that
    is not firmware named (OH-203).

    That sentence says "from the board-support packages" and "Nothing was
    inferred from the CAD", and it was written onto the XIAO files whose JTAG,
    BOOT, SWD or NFC pads Seeed's own board file answered -- beside a HEADER
    block that says, of the same pads, that the file "is not a board-support
    package". `cad`, `answered`, `firmware` and `cited` are the report's own
    claims and reasons, from `read_off_cad`, and never typed; a covered board
    whose CAD answered nothing has `packages_derivation` instead. The report
    `board_report` prints carries this same sentence, of the same claims.
    """
    return (
        "Generated by tools/import_pindefs.py from the sources in `packages`, at "
        "those revisions, and not every one of them is a board-support package. "
        "The vendor's own CAD among them, "
        + ", ".join(f"`{one}`" for one in cad)
        + ", answered "
        + ", ".join(f"`{label}`" for label in answered)
        # One package on the Nordic boards, Zephyr alone: the noun agrees, as
        # `render_header`'s verb does for its CAD rows.
        + "; the board-support package" + ("" if len(firmware) == 1 else "s") + ", "
        + ", ".join(f"`{one}`" for one in firmware)
        + ", answered every other pad that resolves. Nothing was inferred from "
        "the silkscreen or a pinout image: a label resolves only when every "
        "source in `packages` that defines it names the same pin, and `python "
        "tools/import_pindefs.py <board>` prints the file that named it."
        + cad_reasons_clause(cited)
    )


def read_off_cad(pads: list[dict],
                 on_board: list[dict]) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """What a board's report rests on that is not firmware (OH-203), as
    `(cad, answered, cited)`, read off the claims and reasons it gives.

    `cad` is the sources that are not firmware which named a pin a pad
    resolved to, and `answered` those pads' labels in the file's order -- a
    citation's first word is its package, as `header_table` reads it.
    `cited` is the null pads whose reason cites the vendor's board CAD, by
    `CITES_BOARD_CAD`. `board_report` and `filled_board` both write their
    derivation from these, so the sentence printed above the pads and the
    one in the board file are of the same claims.
    """
    cad: set[str] = set()
    answered: dict[str, None] = {}
    for entry in pads + on_board:
        named = {source.split(" ", 1)[0] for source in entry["sources"]}
        if entry["chip_pin"] is not None and any(not PACKAGES[one].firmware for one in named):
            answered[entry["label"]] = None
            cad.update(one for one in named if not PACKAGES[one].firmware)
    cited = dict.fromkeys(pad["label"] for pad in pads
                          if pad["chip_pin"] is None and CITES_BOARD_CAD.search(pad["reason"]))
    return tuple(sorted(cad)), tuple(answered), tuple(cited)


#: And for a row in `tools/board_manifest.py`, whose own CAD is read too.
MANIFEST_DERIVATION = (
    "Generated by tools/import_pindefs.py from the sources in `packages`, at "
    "those revisions; a board file's `sha256:` is the first twelve hex of the "
    "sha256 of its text, newlines as LF. The board-support package names a "
    "pin by a pad's label. The "
    "vendor's board file names one by copper: the chip pad the pad's net "
    "reaches, directly or through one resistor in series, read against the "
    "datasheet table its `pin_table` cites. A net on pads that table gives no "
    "GPIO says so in `why_null`; one on a pad it does not transcribe, or "
    "named for a GPIO it does not reach, is refused. Each resolved pad's "
    "`chip_pin_from` names the sources that named it; where two disagree the "
    "pad is null and `disputed_by` names them. `python tools/import_pindefs.py "
    "<board>` prints the path each trace took."
)

NOT_PUBLISHED = "no board-support package covering this board defines this label"
#: The same search on a manifest board whose own CAD was traced too, and
#: which found nothing either: `tools/inventory.py` counts it unanswered.
#: "In series" is `read_eagle_traced`'s rule, and the words are its: a net
#: through a resistor into a divider -- the Qwiic Pocket's V_BATT -- does
#: reach the chip, and is not followed.
NOT_TRACED = (
    "no board-support package covering this board defines this label, and in "
    "the vendor's board file this pad's net reaches no pad of the chip, "
    "directly or through one resistor in series, whose other net holds only "
    "that resistor and the chip's pad"
)
DISPUTED ="the packages disagree; recorded rather than averaged, so the pad stays null"

#: The reason on a board no package covers, which is a different fact from
#: `NOT_PUBLISHED` and reads identically if it is not told apart: "no package
#: covering this board defines this label" is vacuously true of all 35 pads of
#: the XIAO STM32C5 and hides that the count of packages covering it is zero.
#: OH-26 searched and found no Zephyr board and no Seeed core for that part;
#: Seeed's own Zephyr board, platform-seeedboards at 57250b6f (OH-231), came
#: later and is not read by this tool. No pad of any board carries this
#: sentence now: the STM32C5's last were given reasons read from its board file.
NO_PACKAGE_AT_ALL = (
    "no board-support package covers this board at all, and the vendor's own "
    "CAD does not name a pin beside this pad; that is a gap in what the vendor "
    "has published, not in this tool"
)


def pad_report(entry: Resolved) -> dict:
    """One pad, as JSON: the answer, or precisely why there is not one."""
    pin = agree(entry.claims)
    report = {
        "pad": entry.pad,
        "label": entry.label,
        "matched": entry.matched,
        "chip_pin": pin.name if pin else None,
        "index": pin.index if pin else None,
        "sources": [claim.source for claim in entry.claims],
    }
    if pin:
        return report
    if not any(claim.pin for claim in entry.claims):
        report["reason"] = NOT_PUBLISHED
        return report
    # A traced claim of no pin is a rival too, listed last as `chip_pin` null.
    rivals: dict[str | None, list[str]] = {}
    for claim in entry.claims:
        rivals.setdefault(claim.pin.name if claim.pin else None, []).append(claim.source)
    report["reason"] = DISPUTED
    report["disputed"] = [
        {"chip_pin": name, "sources": sources} for name, sources in
        sorted(rivals.items(), key=lambda rival: (rival[0] is None, rival[0] or ""))
    ]
    return report


def board_report(
    name: str,
    bsp_dir: pathlib.Path = BSP_DIR,
    boards_dir: pathlib.Path = BOARDS_DIR,
) -> dict:
    """Everything known about one board's pads, and where each claim came from.

    The counts are of pads. An `on_board` pin is listed under its own key and
    counted in neither `resolved` nor `unresolved`, because "11 of 14 pads
    resolve" is a sentence about the header and the LED is not on it.
    """
    board = BOARDS[name]
    entries, on_board = resolve(name, bsp_dir, boards_dir)
    pads = [pad_report(entry) for entry in entries]
    # A pad still null on a board no FIRMWARE package covers is null for ONE
    # reason, and it is not the per-label one `pad_report` can see from a pad
    # alone. The condition is `firmware` and not `board.sources`: this board
    # has a source now -- Seeed's schematic symbols -- and two of its pads
    # resolve from it, while the sentence about board-support packages stays
    # exactly as true of the other thirty-three as it ever was.
    if not any(PACKAGES[source.package].firmware for source in board.sources):
        for pad in pads:
            if pad["chip_pin"] is None:
                pad["reason"] = NO_PACKAGE_AT_ALL
    # OH-173's question -- how is this pin known -- answered in a manifest
    # board's own file: which sources named a pin, which disputed one, and
    # what the trace reached where it named none. The XIAO files are left as
    # they are.
    if name in MANIFEST:
        traced_by = sorted({source.package for source in board.sources
                            if PACKAGES[source.package].pin_table})
        # The file the trace read, as its claims cite it: a traced claim's
        # `source` is that citation and then the path it traced. A disputed
        # pad has no traced claim of its own, so its "no pin" side cites the
        # file as the board's other pads do, not `[]` (OH-202).
        tracing = sorted({claim.source.removesuffix(f": {claim.via}")
                          for one in entries for claim in one.claims
                          if claim.package in traced_by})
        for pad, entry in zip(pads, entries, strict=True):
            named_by = sorted({claim.package for claim in entry.claims})
            if pad["chip_pin"] is not None and traced_by and not set(named_by) & set(traced_by):
                # A row's own copper is traced for every pad, so a pin its
                # variant names on a pad whose net reaches no pad of the chip
                # is the two sources disagreeing, not an answer: SparkFun's
                # `IO23{slash}SDA` renamed `Z{slash}SDA` on a pad wired to
                # nothing would otherwise read GPIO23 from the variant alone
                # (OH-194).
                pad["disputed"] = [
                    {"chip_pin": pad["chip_pin"],
                     "sources": [claim.source for claim in entry.claims]},
                    {"chip_pin": None, "sources": tracing}]
                pad["disputed_by"] = [{"chip_pin": pad["chip_pin"], "chip_pin_from": named_by},
                                      {"chip_pin": None, "chip_pin_from": traced_by}]
                pad.update(chip_pin=None, index=None, reason=DISPUTED)
            elif pad["chip_pin"] is not None:
                pad["chip_pin_from"] = named_by
            elif "disputed" in pad:
                pad["disputed_by"] = [
                    {"chip_pin": rival["chip_pin"], "chip_pin_from": sorted(
                        {claim.package for claim in entry.claims
                         if claim.source in rival["sources"]})}
                    for rival in pad["disputed"]]
            elif traced := [claim.via for claim in entry.claims if claim.pin is None]:
                pad["reason"] = f"no GPIO: the vendor's board file traces {traced[0]}"
            elif not entry.claims and any(PACKAGES[source.package].pin_table
                                          for source in board.sources):
                pad["reason"] = NOT_TRACED
    # A label the registry has a better reason for, applied only where nothing
    # resolved it -- a reason never overrides an answer.
    reasons = dict(board.reasons)
    for pad in pads:
        if pad["chip_pin"] is None and pad["label"] in reasons:
            pad["reason"] = reasons[pad["label"]]
    # OH-173: how strongly a resolved pin is known, in one word. `family` when
    # every claim that named it was read from other boards carrying the same
    # part (`Claim.family`); `own` when any file about this board did. Read
    # last, so a pad the checks above made null carries none, as it carries no
    # `chip_pin_from`; and from the claims, so no pad is listed here by name.
    for pad, entry in zip(pads, entries, strict=True):
        if pad["chip_pin"] is not None:
            pad["pin_source"] = "own" if any(not claim.family for claim in entry.claims) else "family"
    packages = sorted({source.package for source in board.sources})
    on_board_pads = [pad_report(entry) for entry in on_board]
    # **The sentence above the pads is chosen as the board file's is, from
    # the same claims** (OH-203). `DERIVATION` was printed for every board
    # but a manifest row, and said "Nothing was inferred from the CAD" over
    # pads Seeed's own board file named, and "from the board-support
    # packages" over the one board none covers.
    cad, answered, cited = read_off_cad(pads, on_board_pads)
    firmware = tuple(package for package in packages if PACKAGES[package].firmware)
    if name in MANIFEST:
        derivation = MANIFEST_DERIVATION
    elif not firmware:
        derivation = DERIVATION_UNCOVERED
    elif answered:
        derivation = board_derivation_with_cad(cad, answered, firmware, cited)
    else:
        derivation = packages_derivation(DERIVATION, cited)
    return {
        "board": name,
        "chip": board.chip,
        "generated_by": "tools/import_pindefs.py",
        "derivation": derivation,
        "packages": [
            {
                "name": package,
                "repository": PACKAGES[package].repository,
                # Neither `cloned=False` checkout lives under
                # `third_party/bsp/`, which is the only place `revision()`
                # looks, so both are identified by a digest of the bytes read.
                # `seeed-pcb` additionally has no `.git` of its own and would
                # answer OpenHardware's head; `seeed-xiao` does have one. The
                # long form of this is beside `stamp` in `published_pins`.
                # A row's own CAD says `sha256:` so that nobody reads it as a
                # git revision; the XIAO files keep the bare digest.
                #
                # **Each file once**, however many sources read it. Two readers
                # over one board file -- the C6's net names and its traced BOOT
                # (OH-200), the nRF54LM20A's NFC pair and its debug pads -- used
                # to hash the file twice, a digest of bytes nobody downloads and
                # different from the one each pad's citation carries.
                "revision": (revision(bsp_dir / package)
                             if PACKAGES[package].cloned
                             else ("sha256:" if name in MANIFEST else "") + _digest(tuple(
                                 path.read_text(encoding="utf-8", errors="replace")
                                 for path in dict.fromkeys(
                                     source.root / one
                                     for source in board.sources
                                     if source.package == package and source.root
                                     for one in source.paths)))),
                "licence": PACKAGES[package].licence,
                **({"pin_table": {"cite": table.cite, "url": table.url,
                                  "sha256": table.pdf_sha256}}
                   if (table := PACKAGES[package].pin_table) else {}),
            }
            for package in packages
        ],
        "resolved": sum(1 for pad in pads if pad["chip_pin"]),
        "unresolved": sum(1 for pad in pads if not pad["chip_pin"]),
        "disputed": sum(1 for pad in pads if "disputed" in pad),
        "pads": pads,
        "on_board": on_board_pads,
    }


def full_report(
    bsp_dir: pathlib.Path = BSP_DIR,
    boards_dir: pathlib.Path = BOARDS_DIR,
) -> dict:
    """Every board in `webui/boards/`, including the ones with no registry entry.

    **No `derivation` of its own** (OH-203): each board below carries its
    own. The one sentence printed here for all of them was `DERIVATION`, which
    is false of every board some of whose pads rest on the vendor's CAD.
    """
    boards = [board_report(name, bsp_dir, boards_dir) for name in sorted(BOARDS)]
    unregistered = sorted(
        path.stem for path in boards_dir.glob("*.json") if path.stem not in BOARDS
    )
    return {
        "generated_by": "tools/import_pindefs.py",
        "boards": boards,
        # Named, not dropped. The Arduino Uno is here because its pins come
        # from webui/pinmap.py, measured out of PICSimLab's own board.svg, and
        # no board-support package is involved.
        "not_in_registry": unregistered,
        "totals": totals(boards),
    }


def totals(boards: list[dict]) -> dict:
    """The counts, added up. CLAUDE.md: run the generator, do not keep a list."""
    return {
        "boards": len(boards),
        "pads": sum(len(board["pads"]) for board in boards),
        "resolved": sum(board["resolved"] for board in boards),
        "unresolved": sum(board["unresolved"] for board in boards),
        "disputed": sum(board["disputed"] for board in boards),
    }


# --------------------------------------------------------------------------
# The board module's table (OH-160)
# --------------------------------------------------------------------------

#: The two lines a board module carries so that this tool can find where its
#: `HEADER` goes. Both are matched whole; a module with one and not the other,
#: or with two of either, is refused rather than guessed at.
HEADER_BEGIN = (
    "# --- BEGIN HEADER: generated by "
    "`python tools/import_pindefs.py --write-headers`; do not edit by hand ---"
)
HEADER_END = "# --- END HEADER ---"

_D_NUMBER = re.compile(r"^D(\d+)$")


@dataclasses.dataclass(frozen=True)
class HeaderTable:
    """One chip's label -> pin table, and the files it was read out of."""

    chip: str
    #: The board files that contributed, so the block can name them.
    boards: tuple[str, ...]
    #: Label -> pin, in the order the block will print them: `D0` upward,
    #: then the on-board labels, then anything else in the order first seen.
    #: Keyed by the label the PACKAGES define -- `D9`, not the DIP's
    #: `D9/BOOT` -- because that is the name `pin_states` answers under and
    #: `webui.api.header_key` joins a pad label onto it.
    pins: dict[str, ChipPin]
    #: `zephyr boards/seeed/... @ 0a2e408`, one per package file, deduplicated.
    citations: tuple[str, ...]
    #: Labels with no pad, so the block can say which rows are not header.
    on_board: tuple[str, ...]
    #: Rows only a CAD source named -- a vendor's own board file, which is not
    #: a board-support package (`Package.firmware`) -- and every CAD source's
    #: citations, a subset of `citations`. The block lists them apart, so a
    #: row read off the C5's own board file does not sit under a sentence
    #: calling everything above it a board-support package (OH-200).
    cad_rows: tuple[str, ...] = ()
    cad_citations: tuple[str, ...] = ()
    #: Rows a CAD source AND a package both named. The block calls a
    #: `cad_rows` row the CAD's "instead" of a package's, which is false of
    #: these, so it names them apart again (OH-200 review, F4).
    cad_also: tuple[str, ...] = ()
    #: Rows whose pad only some of `boards` carry, and those boards: the C5's
    #: and C6's JTAG and BOOT pads are on the SMD footprint and not the DIP
    #: (OH-200). The table is still the union -- one chip, one table -- and
    #: the block says which file a row's pad is on, so that "`LED` has no
    #: pad" does not leave a reader of the DIP's module believing every other
    #: row is a pad of that file.
    partial: dict[str, tuple[str, ...]] = dataclasses.field(default_factory=dict)


def _label_order(label: str) -> tuple[int, int]:
    number = _D_NUMBER.match(label)
    return (0, int(number.group(1))) if number else (1, 0)


def header_boards(chip: str) -> tuple[str, ...]:
    """The registered boards whose labels key this chip's module table."""
    return tuple(
        name for name, board in sorted(BOARDS.items())
        if board.chip == chip and name not in MANIFEST
    )


def header_table(
    chip: str,
    bsp_dir: pathlib.Path = BSP_DIR,
    boards_dir: pathlib.Path = BOARDS_DIR,
) -> HeaderTable:
    """The union of every registered board file of one chip, and one table.

    DIP and SMD are two footprints of one board, and the SMD file carries
    more pads: the C3's underside `D3/MTDI` is the same GPIO5 as its
    castellated `D3`. So the table is the union over the chip's files, keyed
    by the label the packages define -- and a label that two files send to
    two different pins is refused, because one chip has one table and a
    module cannot carry two.
    """
    names = header_boards(chip)
    if not names:
        raise PindefError(
            f"no registered board has chip {chip!r}; chips: "
            f"{sorted({board.chip for board in BOARDS.values()})}"
        )
    pins: dict[str, ChipPin] = {}
    first_seen: dict[str, str] = {}
    citations: list[str] = []
    on_board: list[str] = []
    # Rows ANY CAD source named, and rows any package named. Not `cad_rows`:
    # that field is the rows only the CAD named, which these two give apart.
    cad_named: set[str] = set()
    package_named: set[str] = set()
    cad_citations: list[str] = []
    carried: dict[str, list[str]] = {}
    for name in names:
        report = board_report(name, bsp_dir, boards_dir)
        # **Whether or not the pad resolves**: `partial` feeds "no other file
        # here has a pad for it", and a pad that is null or disputed on this
        # file is still a pad of it. An unresolved pad may have no `matched`,
        # so it is keyed by every name it wears, the names `resolve` tries.
        for entry in report["pads"]:
            for key in dict.fromkeys((entry["label"], *alternatives(entry["label"]))):
                if name not in carried.get(key, []):
                    carried.setdefault(key, []).append(name)
        for entry in report["pads"] + report["on_board"]:
            # **A caption is no row** (OH-172 slice 2): no level is read
            # through a pin `_CHIP_PIN_NAME` does not take -- a reset, a
            # debug pad -- so it is neither keyed nor cited here. That
            # pattern is the line, and this is where it is drawn.
            if entry["chip_pin"] is None or not _CHIP_PIN_NAME.match(entry["chip_pin"]):
                continue
            label = entry["matched"]
            pin = ChipPin(entry["chip_pin"], entry["index"])
            if label in pins and pins[label] != pin:
                raise PindefError(
                    f"{chip}: {label} is {pins[label].name} in {first_seen[label]} "
                    f"and {pin.name} in {name}; one chip has one table"
                )
            pins.setdefault(label, pin)
            first_seen.setdefault(label, name)
            for source in entry["sources"]:
                if source not in citations:
                    citations.append(source)
                # The package is a citation's first word: `published_pins`
                # writes `<package> <paths> @ <stamp>`, and no name in
                # `PACKAGES` has a space in it.
                if PACKAGES[source.split(" ", 1)[0]].firmware:
                    package_named.add(label)
                else:
                    cad_named.add(label)
                    if source not in cad_citations:
                        cad_citations.append(source)
        for entry in report["on_board"]:
            # Gated as a row is: an `on_board` label is a row with no pad,
            # and the block says the variant defines it (OH-172's review).
            if (entry["chip_pin"] is not None and _CHIP_PIN_NAME.match(entry["chip_pin"])
                    and entry["matched"] not in on_board):
                on_board.append(entry["matched"])
    if not pins:
        raise PindefError(f"{chip}: no pad on {names} resolves to a pin; nothing to emit")
    ordered = dict(sorted(pins.items(), key=lambda item: _label_order(item[0])))
    return HeaderTable(chip, names, ordered, tuple(citations), tuple(on_board),
                       cad_rows=tuple(label for label in ordered
                                      if label in cad_named and label not in package_named),
                       cad_citations=tuple(cad_citations),
                       cad_also=tuple(label for label in ordered
                                      if label in cad_named and label in package_named),
                       partial={label: tuple(carried[label]) for label in ordered
                                if label in carried and len(carried[label]) < len(names)})


def render_header(table: HeaderTable) -> str:
    """The Python block a board module embeds, from `HEADER_BEGIN` to `HEADER_END`.

    Emitted only where every pin has a flat number. `SAMD21`'s `PA02` has
    none, and a module for such a chip keys its own table as `(group, bit)`
    the way `samd21.py` does; writing `"D0": None` into it would be a table
    that parses and answers nothing.
    """
    unnumbered = [label for label, pin in table.pins.items() if pin.index is None]
    if unnumbered:
        raise PindefError(
            f"{table.chip}: {unnumbered} name a chip pin with no flat number "
            f"({table.pins[unnumbered[0]].name}); a module for this chip keys "
            f"its own table the way samd21.py does, and this generator does "
            f"not write one"
        )
    lines = [
        HEADER_BEGIN,
        "#: Header label -> GPIO number: the pin `pin_states` reads a level",
        "#: through and `PIN_NAMES` spells. Read out of the board-support",
        "#: packages, never typed here:",
    ]
    lines.extend(f"#:     {citation}" for citation in table.citations
                 if citation not in table.cad_citations)
    # **Not "every package agrees on every row"**, which is what this said
    # until it was reviewed and is false wherever one package alone defines a
    # row: only arduino-esp32 names the C5's and C6's `LED`, only arduino-pico
    # the RP2040's, and no Zephyr connector names any of them. What is true is
    # the rule `agree` enforces -- a row that two packages define twice and
    # differently resolves to nothing and never reaches this block.
    sentences = [
        (
            f"for {', '.join(table.boards)}. A row is here only where every package "
            f"that defines it names the same pin; a row only one package defines is "
            f"that package's."
        )
    ]
    for sentence in sentences:
        lines.extend(textwrap.wrap(sentence, width=76, initial_indent="#: ",
                                   subsequent_indent="#: "))
    # "Instead" only of a row no package answered: a row a package answered
    # too is that package's, as the sentence above says, and the CAD names it
    # "as well". Either way the CAD is cited here and not above.
    clauses = []
    if table.cad_rows:
        rows = ", ".join(f"`{label}`" for label in table.cad_rows)
        verb = "is" if len(table.cad_rows) == 1 else "are"
        clauses.append(f"{rows} {verb} read out of the vendor's own board CAD instead")
    if table.cad_also:
        rows = ", ".join(f"`{label}`" for label in table.cad_also)
        verb = "is" if len(table.cad_also) == 1 else "are"
        cad = "it" if clauses else "the vendor's own board CAD"
        clauses.append(f"{rows} {verb} read out of {cad} as well")
    if clauses:
        lines.extend(textwrap.wrap(
            f"{', and '.join(clauses)}, which is not a board-support package:",
            width=76, initial_indent="#: ", subsequent_indent="#: "))
        lines.extend(f"#:     {citation}" for citation in table.cad_citations)
    sentences = []
    by_boards: dict[tuple[str, ...], list[str]] = {}
    for label, boards in table.partial.items():
        by_boards.setdefault(boards, []).append(label)
    for boards, labels in by_boards.items():
        rows = ", ".join(f"`{label}`" for label in labels)
        one = len(labels) == 1
        sentences.append(
            f"{rows} {'is a pad' if one else 'are pads'} of {', '.join(boards)} "
            f"alone; no other file here has a pad for {'it' if one else 'them'}."
        )
    if table.on_board:
        rows = ", ".join(f"`{label}`" for label in table.on_board)
        # Plural on the XIAO nRF52840, whose one RGB LED is three pins, one
        # per colour; singular everywhere else, which is what this said
        # before it had a board to say anything else about (OH-64).
        one = len(table.on_board) == 1
        sentences.append(
            f"{rows} {'has' if one else 'have'} no pad: "
            f"{'it is the board' if one else 'they are the board'}'s own LED, "
            f"which the Arduino variant above defines and the header does not "
            f"carry."
        )
    sentences.append(
        "`tests/rules/test_import_pindefs.py` holds this block equal to what the "
        "generator emits from the fetched packages."
    )
    for sentence in sentences:
        lines.extend(textwrap.wrap(sentence, width=76, initial_indent="#: ",
                                   subsequent_indent="#: "))
    lines.append("HEADER: dict[str, int] = {")
    lines.extend(f'    "{label}": {pin.index},' for label, pin in table.pins.items())
    lines.append("}")
    lines.append(HEADER_END)
    return "\n".join(lines)


def module_path(chip: str, boards_dir: pathlib.Path = BOARDS_DIR) -> pathlib.Path:
    """`ESP32-C3` -> `webui/boards/esp32c3.py`: `webui.api.description_module`'s rule."""
    return boards_dir / f"{chip.lower().replace('-', '')}.py"


def chips_with_header_markers(boards_dir: pathlib.Path = BOARDS_DIR) -> list[str]:
    """Which chips take a generated block: read off the modules, not listed here.

    A module opts in by carrying the two markers. A marked module that no
    registered chip maps to is an error, because the alternative is a block
    that is never regenerated and looks exactly like one that is.
    """
    by_path = {module_path(board.chip, boards_dir): board.chip for board in BOARDS.values()}
    chips = []
    for path in sorted(boards_dir.glob("*.py")):
        if HEADER_BEGIN not in path.read_text(encoding="utf-8"):
            continue
        if path not in by_path:
            raise PindefError(
                f"{path} carries {HEADER_BEGIN!r} but no registered board's chip "
                f"maps to it; add the board to BOARDS or take the markers out"
            )
        chips.append(by_path[path])
    return chips


def splice_header(text: str, block: str, where: str) -> str:
    """`text` with what lies between the markers replaced by `block`."""
    begin = text.find(HEADER_BEGIN)
    end = text.find(HEADER_END)
    if begin < 0 or end < 0:
        raise PindefError(
            f"{where}: needs both {HEADER_BEGIN!r} and {HEADER_END!r} to write "
            f"between, and has {'the first' if begin >= 0 else 'neither' if end < 0 else 'the second'}"
        )
    if end < begin:
        raise PindefError(f"{where}: {HEADER_END!r} comes before {HEADER_BEGIN!r}")
    if text.find(HEADER_BEGIN, begin + 1) >= 0 or text.find(HEADER_END, end + 1) >= 0:
        raise PindefError(f"{where}: carries more than one HEADER block")
    return text[:begin] + block + text[end + len(HEADER_END):]


def write_header(
    chip: str,
    bsp_dir: pathlib.Path = BSP_DIR,
    boards_dir: pathlib.Path = BOARDS_DIR,
) -> bool:
    """Regenerate one module's block in place. True when the file changed."""
    path = module_path(chip, boards_dir)
    if not path.is_file():
        raise PindefError(f"{path} does not exist; no module describes {chip}")
    text = path.read_text(encoding="utf-8")
    block = render_header(header_table(chip, bsp_dir, boards_dir))
    new = splice_header(text, block, str(path))
    if new == text:
        return False
    path.write_text(new, encoding="utf-8")
    return True


# --------------------------------------------------------------------------
# The board file (OH-160)
# --------------------------------------------------------------------------


#: How many spellings the sentence below shows before it stops. Three is
#: enough to recognise `PA02` from `P2.08` from `PC6`; an SMD file has
#: fifteen and the rest are the same fact again.
UNNUMBERED_EXAMPLES = 3


def unnumbered_sentence(chip: str, pins: list[str], described: bool) -> str:
    """Why `chip_index` is null on a pad whose `chip_pin` is not.

    OH-26's one real blocker, and the clause of OH-160 that would otherwise
    have no home: on the SAMD21, EFR32MG24, nRF54L15 and nRF54LM20A a
    resolved pad names `PA02`, `PC6` or `P2.08` and no flat integer, because
    those vendors publish no flat GPIO numbering -- an nRF54L15's P0 is five
    pins wide, so the 32-per-port arithmetic that is right for an nRF52840
    would invent a number appearing in no Nordic document (`ChipPin`).

    `webui/boards/samd21.py` is the shape such a chip's module takes when it
    gets one: its own `(group, bit)` table, and `PIN_NAMES` derived from it.
    Three of the four chips have no module at all, so this sentence in the
    board file is the only place the fact is written for them.
    """
    shown = ", ".join(pins[:UNNUMBERED_EXAMPLES])
    more = "" if len(pins) <= UNNUMBERED_EXAMPLES else ", and so on"
    # The module sentence differs by which chip this is: on a SAMD21 the file
    # being pointed at is this board's own, and telling a reader to look at
    # the way another chip does it would send them to the file they are
    # already reading about.
    module = f"webui/boards/{chip.lower().replace('-', '')}.py"
    keying = (
        f"so {module} keys its own table by port and bit instead, and derives "
        f"`PIN_NAMES` from that"
        if described
        else f"so a module for it would key its own table the way "
             f"webui/boards/samd21.py does, and until one exists no level is "
             f"read for any pad here"
    )
    return (
        f" {len(pins)} pins on this board are named with NO flat number -- "
        f"{shown}{more} -- so every pad reaching one carries `chip_index` null "
        f"for that reason and not for a missing reading: no flat GPIO numbering "
        f"is published for the {chip} at all, {keying}."
    )


def assumption_for(chip: str, described: bool, covered: bool,
                   unnumbered: list[str] | None = None,
                   resolved: int = 0, unresolved: int = 0,
                   keyed_by: tuple[str, ...] = (), manifest: bool = False,
                   cad: tuple[str, ...] = (), answered: tuple[str, ...] = (),
                   captions: tuple[tuple[str, str], ...] = (),
                   not_read: str = "") -> str:
    """What a board file says about its own `pin`, `chip_pin` and `chip_index`.

    Three shapes, because three things can be true of a board. `pin` is null
    on every one of them and still means what `webui/pinmap.py` says -- the
    rcontrol index of a PICSimLab board that does not exist. What varies is
    whether any package publishes this board's pins at all, and, where one
    does, whether a module here reads a level through the same table.
    `keyed_by` is a fourth: a module describes the chip, and its table is
    keyed by those boards' labels and not this one's.

    `answered` is the labels whose pin a source that is not firmware, one of
    `cad`, named on a covered board (OH-203). Where there are any, `chip_pin`
    was not read out of the board-support packages alone, and the sentence
    names which pads the CAD answered, as `board_derivation_with_cad` does.

    The uncovered case is its own sentence rather than the undescribed one
    with an empty `packages` list: "the join is ready, not made" would be
    false on a board with nothing to join, and that is the XIAO STM32C5.

    **The uncovered sentence counts its pads and does not assert them.** It
    used to read "null on every pad here", which was true only while nothing
    at all had been read for that board. Two of its pads now resolve from
    Seeed's own schematic symbols, and a number written into prose that the
    code does not derive is one that goes stale without a test noticing --
    which has already happened twice in this file.

    `captions` is each `(label, chip_pin)` whose pin fails `_CHIP_PIN_NAME`
    (OH-172 slice 2): the name the vendor's footprint gives the one pad the
    pad's copper reaches, with no GPIO number. That is all it says -- not
    that the pin is outside the chip's numbering, which an ESP32's `MTMS`
    pad is not -- so the sentence says no more. `chip_index` is null on it
    for that reason and not the unnumbered sentence's, so it is said apart,
    after that one, and the uncovered sentence counts only the pins the gate
    takes as the ones "in a spelling this tool recognises".
    """
    def listed(items: list[str]) -> str:
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

    joined = [(label, pin) for label, pin in captions if _GPIO_JOINED.match(pin)]
    captions = [one for one in captions if one not in joined]
    captioned = ""
    if captions:
        one = len(captions) == 1
        captioned = (
            f" {listed([f'`{label}`' for label, _ in captions])} "
            f"{'reaches a pad' if one else 'reach pads'} the vendor's footprint "
            f"names {listed([f'`{pin}`' for _, pin in captions])}, with no GPIO "
            f"number, so {'its' if one else 'their'} `chip_pin` is a caption only: "
            f"`chip_index` is null and no level is read through it."
        )
    if joined:
        one = len(joined) == 1
        captioned += (
            f" {listed([f'`{label}`' for label, _ in joined])} "
            f"{'reaches a pad' if one else 'reach pads'} the vendor's footprint "
            f"names {listed([f'`{pin}`' for _, pin in joined])}, a GPIO joined to "
            f"another function; {'it is' if one else 'they are'} not taken as "
            f"that GPIO until the part's own pin table is read, so "
            f"{'its' if one else 'their'} `chip_pin` is a caption only: "
            f"`chip_index` is null and no level is read through it."
        )
    head = (
        "Every `pin` is null: that field is the rcontrol pin index of a PICSimLab "
        "board implementation (webui/pinmap.py), and none exists for this board. "
    )
    if not covered:
        why = "because no board-support package this tool fetches covers this board at all"
        if not_read:
            why += f" -- {not_read}"
        if not resolved:
            return head + (
                f"`chip_pin` and `chip_index` are null on every pad here, and "
                f"`pindefs` names no package, {why}. Each pad says the same in "
                f"its own `why_null`. The pin view reports every pad as not "
                f"modelled, and will until the vendor publishes something to read."
            )
        body = (
            f"`chip_pin` and `chip_index` are null on {unresolved} of these "
            f"{resolved + unresolved} pads, {why}. The other {resolved} were "
            f"read from the vendor's own CAD, named in `pindefs`, which is a "
            f"board file and not firmware: each is the pin of the MCU's pad "
            f"on the net the vendor names for that header label or, for a pad "
            f"the vendor names no net for, on the net its test point lands on "
            f"by position, and no pin is read from a net's name. Each null pad says why in its own "
            f"`why_null`. The pin view reports every null pad as not "
            f"modelled, and will until the vendor publishes something to read."
        )
        # **The uncovered branch owes this sentence too**, and returning
        # before it was a hole the moment anything resolved here: the XIAO
        # STM32C5's two pads are `PA13` and `PA14`, port-and-bit names with no
        # flat number, which is OH-26's own category. Every other file
        # carrying such a pin says why `chip_index` is null on it, and this
        # one would have been the single file that did not.
        if unnumbered:
            body += unnumbered_sentence(chip, unnumbered, described)
        return head + body + captioned
    if manifest:
        reads = "the sources named in `pindefs`, and each pad's `chip_pin_from` says which; "
    elif answered:
        reads = (
            "the sources named in `pindefs`: the vendor's own CAD, "
            + ", ".join(f"`{one}`" for one in cad) + ", for "
            + ", ".join(f"`{label}`" for label in answered)
            + ", and the board-support packages for the rest; "
        )
    else:
        reads = "the board-support packages named in `pindefs`; "
    head += (
        "`chip_pin` and `chip_index` are what tools/import_pindefs.py read out of "
        + reads + "a pad whose `chip_pin` is null says why in `why_null`. "
    )
    if described and keyed_by:
        # A manifest board (OH-176): the module describes the chip, and its
        # table is keyed by `keyed_by`'s labels rather than this board's, so
        # webui/api.py's `row_levels` reads each pad at its own `chip_index`
        # (OH-179).
        body = (
            f"webui/boards/{chip.lower().replace('-', '')}.py describes the "
            f"{chip}, and its table is keyed by the labels of "
            f"{', '.join(keyed_by)}, which are not this board's; no level is "
            f"read through it for any pad here. The pin view reads a pad's "
            f"level at its own `chip_index` instead, so a pad with one answers "
            f"for itself and a pad without one is reported as not modelled."
        )
    elif described:
        body = (
            f"webui/boards/{chip.lower().replace('-', '')}.py reads a level through "
            f"the same table, for the pads it keys and no others, and the pin "
            f"view's `modelled` flag says which those are: a `chip_pin` is a "
            f"caption and does not by itself make a pad answer, and a pad "
            f"without one is drawn and reported as not modelled."
        )
    else:
        body = (
            f"No board module describes {chip} here, so no level is read for any pad "
            f"and the pin view reports every one as not modelled until a module and a "
            f"core exist; `chip_pin` is recorded so that the join is ready, not made."
        )
    if unnumbered:
        body += unnumbered_sentence(chip, unnumbered, described)
    return head + body + captioned


def filled_board(
    name: str,
    bsp_dir: pathlib.Path = BSP_DIR,
    boards_dir: pathlib.Path = BOARDS_DIR,
    modules_dir: pathlib.Path | None = None,
) -> dict:
    """The board file's document with the report written into it.

    Joined by POSITION, which is exact because `board_report` below reads
    this same file in this same call and returns one entry per pad in its
    order. The pad NUMBER the report carries for other consumers is not a
    key and could not be one: the nRF54LM20A SMD footprint numbers all three
    of its `GND` pads `46`, which is how Seeed's CAD names a multi-pad net.
    Everything else in the document is kept as it is.

    `modules_dir` is where the chip modules are when the file is not beside
    them: `tools/board_manifest.py` builds a whole board file from pads it
    staged elsewhere, so that a failure leaves `webui/boards/` untouched.
    """
    path = board_path(name, boards_dir)
    document = json.loads(path.read_text(encoding="utf-8"))
    report = board_report(name, bsp_dir, boards_dir)
    pads = []
    # `strict` rather than a length check and a per-row comparison: both lists
    # are this one call's reading of this one file, so a mismatch is not a
    # state that can arise, and a hand-written guard for it would be a branch
    # no test could ever enter. `strict` still refuses to truncate silently if
    # that ever stops being true.
    for pad, entry in zip(document["pads"], report["pads"], strict=True):
        filled = {
            "label": pad["label"],
            "pin": pad.get("pin"),
            "chip_pin": entry["chip_pin"],
            "chip_index": entry["index"],
        }
        if "chip_pin_from" in entry:
            filled["chip_pin_from"] = entry["chip_pin_from"]
        if "pin_source" in entry:
            filled["pin_source"] = entry["pin_source"]
        if entry["chip_pin"] is None:
            filled["why_null"] = entry["reason"]
        if "disputed_by" in entry:
            filled["disputed_by"] = entry["disputed_by"]
        # Written from this report or not at all: a staged pad's own copy of
        # any of the four is from an earlier run.
        for key, value in pad.items():
            if key not in filled and key not in (
                    "chip_pin_from", "pin_source", "why_null", "disputed_by"):
                filled[key] = value
        pads.append(filled)

    # **Not `bool(packages)`.** The XIAO STM32C5 now names a package -- Seeed's
    # own KiCad board file (OH-231) -- and no board-support package covers it, so a
    # truthiness test would have `assumption_for` tell a reader that a core
    # publishes this board's pins. It is CAD; see `Package.firmware`.
    covered = any(PACKAGES[entry["name"]].firmware
                  for entry in report["packages"])
    # **Which pins a source that is not firmware named, and which null pads'
    # reasons cite the vendor's CAD** (OH-203), off the report's claims by
    # `read_off_cad`, as `board_report` reads them for the sentence it prints.
    # On a covered board with any, the two sentences below say which pads
    # that CAD answered rather than calling every pin the board-support
    # packages'. A manifest board's sentences name their sources already, and
    # the board no package covers has its own, so both are chosen before
    # these are looked at.
    cad, answered, cited = read_off_cad(report["pads"], report["on_board"])
    firmware = tuple(entry["name"] for entry in report["packages"]
                     if PACKAGES[entry["name"]].firmware)
    if name in MANIFEST:
        derivation = MANIFEST_DERIVATION
    elif not covered:
        derivation = BOARD_DERIVATION_UNCOVERED
    elif answered:
        derivation = board_derivation_with_cad(cad, answered, firmware, cited)
    else:
        derivation = packages_derivation(BOARD_DERIVATION, cited)
    # The PINS the packages resolved to a name with no number, in the file's
    # own order, deduplicated so the sentence quotes real pins off this board
    # rather than a class.
    #
    # **Pins and not pads, and the two are one number here only by accident
    # of the data.** Two pads can reach one pin -- the ESP32-C3 SMD has four
    # such pairs, `D3` and its underside `D3/MTDI` among them -- but on all
    # eight boards that have unnumbered pins, no pin is on two pads (measured
    # 2026-09-04). Counting pads would therefore be an unfalsifiable choice:
    # nothing in the tree could tell the two counts apart.
    #
    # **Pins in the part's numbering, by `_CHIP_PIN_NAME`** (OH-172 slice 2).
    # A caption -- the MG24's `RESET` -- has no flat index because it is no
    # GPIO at all, which is not what that sentence says, so it is said apart.
    spellings = list(dict.fromkeys(
        pad["chip_pin"] for pad in pads
        if pad["chip_pin"] is not None and pad["chip_index"] is None
        and _CHIP_PIN_NAME.match(pad["chip_pin"])
    ))
    captions = tuple((pad["label"], pad["chip_pin"]) for pad in pads
                     if pad["chip_pin"] is not None and not _CHIP_PIN_NAME.match(pad["chip_pin"]))
    # The caption sentence says `chip_index` is null, so a caption with a
    # number is refused here rather than written beside a sentence it
    # contradicts (OH-172 slice 2's review).
    numbered_captions = [(pad["label"], pad["chip_pin"], pad["chip_index"]) for pad in pads
                         if (pad["label"], pad["chip_pin"]) in captions
                         and pad["chip_index"] is not None]
    if numbered_captions:
        raise PindefError(
            f"{name}: {numbered_captions} name a pin `_CHIP_PIN_NAME` does not take "
            f"and give it a flat number; a caption has none, and a source that "
            f"numbers one is reading a GPIO under another name"
        )
    pindefs = {
        "generated_by": "tools/import_pindefs.py",
        "derivation": derivation,
        "packages": report["packages"],
        "resolved": report["resolved"],
        "unresolved": report["unresolved"],
        "disputed": report["disputed"],
        "on_board": report["on_board"],
    }
    described = module_path(
        report["chip"], boards_dir if modules_dir is None else modules_dir
    ).is_file()
    keyed_by = header_boards(report["chip"]) if name in MANIFEST else ()
    filled_document: dict = {}
    for key, value in document.items():
        if key == "pads":
            filled_document["pads"] = pads
        elif key in ("pindefs",):
            continue
        else:
            filled_document[key] = value
        if key == "assumption":
            filled_document["assumption"] = assumption_for(
                report["chip"], described, covered, spellings,
                report["resolved"], report["unresolved"], keyed_by,
                manifest=name in MANIFEST, cad=cad, answered=answered,
                captions=captions, not_read=BOARDS[name].not_read,
            )
            filled_document["pindefs"] = pindefs
    if "pindefs" not in filled_document:
        raise PindefError(f"{path}: has no `assumption` field to put `pindefs` after")
    return filled_document


def write_board(
    name: str,
    bsp_dir: pathlib.Path = BSP_DIR,
    boards_dir: pathlib.Path = BOARDS_DIR,
) -> bool:
    """Write the filled document back. True when the file changed."""
    path = board_path(name, boards_dir)
    text = json.dumps(filled_board(name, bsp_dir, boards_dir), indent=2, ensure_ascii=False) + "\n"
    if path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    return True


# --------------------------------------------------------------------------
# Fetching, not vendoring
# --------------------------------------------------------------------------


def _git(*args: str) -> None:
    result = subprocess.run(["git", *args], check=False)
    if result.returncode != 0:
        raise PindefError(f"git {' '.join(args)} exited {result.returncode}")


def fetch(package: Package, bsp_dir: pathlib.Path = BSP_DIR) -> pathlib.Path:
    """Clone or update one package, blobless and sparse.

    arduino-esp32 is ~1 GB checked out whole and zephyr rather more; between
    them the six packages here need eleven small text files. `--filter=blob:none`
    with a cone sparse-checkout brings ~70 MB instead, and the same argument
    `tools/get_board_sources.py` makes about the vendor CAD applies: size
    decides, not licence.
    """
    destination = bsp_dir / package.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not (destination / ".git").is_dir():
        _git(
            "clone",
            "--filter=blob:none",
            "--no-checkout",
            "--depth",
            "1",
            package.repository,
            str(destination),
        )
        _git("-C", str(destination), "sparse-checkout", "init", "--cone")
    _git("-C", str(destination), "sparse-checkout", "set", *package.sparse)
    _git("-C", str(destination), "checkout")

    # A silent empty fetch would make every board report zero resolved pads,
    # which reads exactly like a board nobody has published pins for.
    present = [path for path in package.sparse if (destination / path).is_dir()]
    if len(present) != len(package.sparse):
        raise PindefError(
            f"{destination} is missing {sorted(set(package.sparse) - set(present))} "
            f"after a sparse checkout of {package.sparse}"
        )
    return destination


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def describe_registry() -> str:
    """Which packages cover which board, and which board no firmware covers.

    **The second half of that sentence stopped working and this is the fix.**
    The column keyed on `board.sources` being empty, which was the same test
    as "no package publishes this board" only while the uncovered board named
    nothing at all. The XIAO STM32C5 now names `seeed-xiao-stm32c5` -- a
    KiCad board file, which is CAD -- so `--list` showed it exactly like the
    twenty-four boards a vendor core covers, and `not board.sources` became a
    branch nothing in the registry can enter.
    """
    lines = []
    for name in sorted(BOARDS):
        board = BOARDS[name]
        sources = ", ".join(f"{s.package}:{s.paths[0]}" for s in board.sources)
        covered = any(PACKAGES[s.package].firmware for s in board.sources)
        note = "" if covered else "  <- no board-support package publishes this board"
        lines.append(f"{name:24s} {board.chip:11s} {sources}{note}")
    return "\n".join(lines)


def summarise(boards: list[dict], not_in_registry: list[str]) -> str:
    """One line per board, then the totals added up."""
    lines = [
        f"{'board':24s} {'chip':11s} {'pads':>5s} {'resolved':>9s} "
        f"{'null':>5s} {'disputed':>9s}"
    ]
    for board in boards:
        lines.append(
            f"{board['board']:24s} {board['chip']:11s} {len(board['pads']):5d} "
            f"{board['resolved']:9d} {board['unresolved']:5d} {board['disputed']:9d}"
        )
    counts = totals(boards)
    lines.append(
        f"{'TOTAL':24s} {'':11s} {counts['pads']:5d} {counts['resolved']:9d} "
        f"{counts['unresolved']:5d} {counts['disputed']:9d}"
    )
    if not_in_registry:
        lines.append(f"not in the registry: {', '.join(not_in_registry)}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract label -> chip pin from board-support packages.",
        epilog=(
            "Writes a report by default. --write-headers and --write-boards "
            "write the same answer into the board modules and the board files."
        ),
    )
    parser.add_argument("board", nargs="?", help="a board in webui/boards/")
    parser.add_argument("--fetch", action="store_true", help="clone or update every package")
    parser.add_argument("--list", action="store_true", help="the registry, one board per line")
    parser.add_argument("--all", action="store_true", help="report every registered board")
    parser.add_argument("--summary", action="store_true", help="counts instead of JSON")
    parser.add_argument("-o", "--output", type=pathlib.Path, help="write JSON here, not to stdout")
    parser.add_argument(
        "--emit-header", metavar="CHIP", help="print the HEADER block a module embeds"
    )
    parser.add_argument(
        "--write-headers", action="store_true",
        help="regenerate the HEADER block in every module that carries the markers",
    )
    parser.add_argument(
        "--write-boards", action="store_true",
        help="write chip_pin, chip_index and why_null into every registered board file",
    )
    parser.add_argument(
        "--pico-variants", action="store_true",
        help="every arduino-pico variant read before OH-181, by hand and preprocessed",
    )
    args = parser.parse_args(argv)

    if args.pico_variants:
        checkout = BSP_DIR / "arduino-pico"
        readings = survey_pico(checkout)
        print(summarise_pico(readings, checkout))
        for one in readings:
            cells = [f"{len(found)}" if found is not None else f"refused ({why[:70]})"
                     for found, why in ((one.before, ""), (one.by_hand, one.why[0]),
                                        (one.preprocessed, one.why[1]))]
            print(f"{one.variant:36s} " + " | ".join(cells))
        return 0

    if args.fetch:
        clonable = [one for one in PACKAGES.values() if one.cloned]
        for package in clonable:
            print(f"--- {package.name}: {package.repository}")
            fetch(package)
        for package in clonable:
            print(f"{package.name:16s} {revision(BSP_DIR / package.name)}  {package.licence}")
        # Named rather than skipped silently: a source this cannot fetch is
        # one somebody has to go and get, and a run that says nothing about it
        # looks like a run that covered everything.
        for package in PACKAGES.values():
            if not package.cloned:
                print(f"{package.name:16s} not cloned by --fetch: "
                      f"{package.how_to_fetch()}")
        return 0

    if args.list:
        print(describe_registry())
        return 0

    if args.emit_header:
        print(render_header(header_table(args.emit_header)))
        return 0

    if args.write_headers or args.write_boards:
        if args.write_headers:
            chips = chips_with_header_markers()
            if not chips:
                raise PindefError(f"no module under {BOARDS_DIR} carries {HEADER_BEGIN!r}")
            for chip in chips:
                changed = write_header(chip)
                print(f"{'wrote' if changed else 'unchanged'}  {module_path(chip)}")
        if args.write_boards:
            for name in sorted(BOARDS):
                changed = write_board(name)
                print(f"{'wrote' if changed else 'unchanged'}  {board_path(name)}")
        return 0

    if args.all:
        report = full_report()
    elif args.board:
        report = board_report(args.board)
    else:
        parser.error("give a board name, or --all, or --list, or --fetch")

    if args.summary:
        if args.all:
            print(summarise(report["boards"], report["not_in_registry"]))
        else:
            print(summarise([report], []))
        return 0

    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except PindefError as error:
        print(f"import_pindefs: {error}", file=sys.stderr)
        sys.exit(1)
