# OpenHardware - a download CI never has leaves its boards checked (OH-610,
# OH-643, OH-645).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `test_import_pindefs.py` leaves out every board with a source that is not on
# disk, and CI fetches the `--fetch` clones alone: no hand download and no
# `tools/get_board_sources.py` fetch. What each such file answers is pinned here
# and stands in for the download, so those boards' committed artefacts are still
# checked against the cloned packages. CI trusts these tables; the second test
# holds them to the readers wherever the download is on disk.
#
# CI has no arm-none-eabi-g++ either, so what that compiler reads of two
# arduino-pico variants is pinned the same way, with a digest of the code read.

import dataclasses
import hashlib
import json
import re

import pytest

from tests.rules.test_import_pindefs import (
    _document_pins_only,
    _needs_the_fetched_packages,
    _needs_the_pico_preprocessor,
    _pins_only,
    _unread_without_a_compiler,
)
from tools import import_pindefs as pindefs


def _pin(name, index=None):
    return pindefs.ChipPin(name, index)


def _by_net(pin, net, part):
    """A `Traced` answer: the pin, and the net the reader reached it by."""
    return pindefs.Traced(
        _pin(pin),
        f"the net {net!r}, joined to this pad by position, reaches the {part}'s {pin}")


#: board file -> reader -> everything it answers there, label -> answer.
ANSWERS = {
    "ESP32-C5.kicad_pcb": {
        pindefs.read_seeed_net_names: {
            "MTDI": _pin("GPIO3", 3),
            "BOOT": _pin("GPIO28", 28),
            "MTDO": _pin("GPIO5", 5),
            "MTCK": _pin("GPIO4", 4),
            "MTMS": _pin("GPIO2", 2),
        },
        pindefs.read_seeed_traced: {"EN": _pin("CHIP_PU")},
    },
    "ESP32-C6.kicad_pcb": {
        pindefs.read_seeed_net_names: {
            "MTCK": _pin("GPIO6", 6),
            "MTDI": _pin("GPIO5", 5),
            "MTDO": _pin("GPIO7", 7),
            "MTMS": _pin("GPIO4", 4),
        },
        pindefs.read_seeed_traced: {"BOOT": _pin("GPIO9", 9), "EN": _pin("CHIP_PU")},
    },
    "MG24.kicad_pcb": {
        pindefs.read_seeed_traced: {
            "SWDIO": _pin("PA02"),
            "SWCLK": _pin("PA01"),
            "MG24_EN": _by_net("RESET", "~{MG24_RESET}", "EFR32MG24"),
        },
    },
    "RP2350.kicad_pcb": {
        pindefs.read_seeed_traced: {"EN": _by_net("RUN", "/04 RP2350/RUN", "RP2350-A")},
    },
    "nRF54L15.kicad_pcb": {
        pindefs.read_seeed_net_names: {"NFC2": _pin("P1.03"), "NFC1": _pin("P1.02")},
        pindefs.read_seeed_traced: {
            "nRF54_SWDIO": _pin("SWDIO"),
            "nRF54_SWCLK": _pin("SWDCLK"),
            "54L15_TX20": _by_net("P1.08", "P1.08{slash}SAMD11_TX", "nRF54L15"),
            "54L15_RX20": _by_net("P1.09", "P1.09{slash}SAMD11_RX", "nRF54L15"),
            "nRF54_EN": _by_net("~{RESET}", "~{nRF54_RESET}", "nRF54L15"),
            "USER_LED": _by_net("P2.00", "P2.00{slash}USR_LED", "nRF54L15"),
        },
    },
    "nRF54LM20A.kicad_pcb": {
        pindefs.read_seeed_net_names: {"NFC1": _pin("P1.01"), "NFC2": _pin("P1.02")},
        pindefs.read_seeed_traced: {
            "nRF54_SWDIO": _pin("SWDIO_G2"),
            "nRF54_SWCLK": _pin("SWDCLK_G1"),
        },
    },
    "XIAO STM32C5.kicad_pcb": {
        pindefs.read_seeed_traced_leading: {
            "D0": _pin("PA0"), "D1": _pin("PA1"), "D2": _pin("PA2"), "D3": _pin("PA3"),
            "D4": _pin("PB7"), "D5": _pin("PB6"), "D6": _pin("PA9"), "D7": _pin("PA10"),
            "D8": _pin("PE2"), "D9": _pin("PB0"), "D10": _pin("PB15"), "D11": _pin("PB8"),
            "D12": _pin("PB9"), "D15": _pin("PB14"),
            "SWDIO": _pin("PA13"),
            "SWCLK": _pin("PA14"),
            "STM32C5_BOOT": _pin("PH2-BOOT0_44"),
            "STM32C5_RST": _by_net("NRST_7", "~{STM32C5_RESET}", "STM32C5A3CG"),
        },
    },
}

#: get_board_sources board file -> each net its reader traces in the vendor's
#: copper -> the GPIO it reaches, or, where it reaches none, the path traced,
#: which a board file quotes in that pad's `why_null`.
TRACED = {
    "Adafruit Feather ESP32-C6.brd": {
        "IO9/BOOT/NEOPIX": 9, "TX": 16, "RX": 17, "MISO": 23, "MOSI": 22, "SCK": 21, "A5": 2,
        "A4": 3, "A3/IO5": 5, "A2/IO6": 6, "A1": 4, "A0": 1,
        "GND": "U1 22 pads = GND; 8 pads = not a pin of the part (past the page's 53)",
        "3.3V": "U1 pad 3 = 3V3", "RESET": "U1 pad 8 = EN", "IO15": 15, "IO14": 14, "IO0": 0,
        "IO8": 8, "IO7": 7, "SCL": 18, "SDA": 19
    },
    "Adafruit HUZZAH32 ESP32 Feather.brd": {
        "IO21": 21, "IO17": 17, "IO16": 16, "MISO": 19, "MOSI": 18, "SCK": 5, "A5_IO4": 4,
        "A4_IO36": 36, "A3_I39": 39, "A2_I34": 34, "A1_DAC1": 25, "A0_DAC2": 26,
        "GND": "X2 4 pads = GND", "3.3V": "X2 pad 2 = 3V3", "RESET": "X2 pad 3 = EN",
        "IO13_A12": 13, "IO12_A11": 12, "IO27_A10": 27, "IO33_A9": 33, "IO15_A8": 15,
        "IO32_A7": 32, "IO14_A6": 14, "SCL": 22, "SDA": 23
    },
    "Adafruit KB2040.brd": {
        "D10": 10, "MOSI": 19, "MISO": 20, "SCLK": 18, "A0": 26, "A1": 27, "A2": 28, "A3": 29,
        "3.3V": "IC2 6 pads = IOVDD; pad 43 = ADC_AVDD; pad 44 = VREG_VIN; pad 48 = USB_VDD",
        "!RESET": "IC2 pad 26 = RUN", "GND": "IC2 pad 19 = TESTEN; pad P$1 = GND",
        "D-": "R4 (27) -> IC2 pad 46 = USB_DM", "D+": "R3 (27) -> IC2 pad 47 = USB_DP", "D0": 0,
        "D1": 1, "D2": 2, "D3": 3, "D4": 4, "D5": 5, "D6": 6, "D7": 7, "D8": 8, "D9": 9
    },
    "Adafruit QT Py ESP32-C3.brd": {
        "A0": 4, "A1": 3, "A2": 1, "A3": 0, "SDA": 5, "SCL": 6, "TX": 21, "RX": 20, "SCK": 10,
        "MISO": 8, "MOSI": 7, "3.3V": "U2 pad 11 = VDD3P3_RTC; 2 pads = VDDA; pad 17 = VDD3P3_CPU",
        "GND": "U2 pad 33 = GND"
    },
    "HARDWARE/ESP32-C3-DevKit-Lipo_Rev_D/ESP32-C3-DevKit-Lipo_Rev_D.kicad_pcb": {
        "GND": "U3 22 pads = GND", "/GPIO0": 0, "/GPIO1\\BAT_MEASURE": 1, "/GPIO2\\FSPIQ": 2,
        "/GPIO3\\I2C_SCK": 3, "/GPIO4\\FSPIHD": 4, "/GPIO5\\EXT_PWR_SENSE": 5,
        "/GPIO6\\FSPICLK": 6, "+3.3V": "U3 pad 3 = 3V3", "/ESP_EN": "U3 pad 8 = EN",
        "/GPIO21\\U0TXD": 21, "/GPIO20\\U0RXD": 20, "/GPIO10\\FSPICS0": 10, "/GPIO9\\USER_BUT": 9,
        "/GPIO8\\USER_LED": 8, "/GPIO7\\I2C_SDA": 7
    },
    "HARDWARE/Hardware-revision-A/ESP32-C6-EVB_Rev_A.kicad_pcb": {
        "GND": "U3 2 pads = GND; pad 29 = EPAD", "/GPIO17\\U0RXD": 17, "/GPIO9\\BUT1": 9,
        "/GPIO16\\U0TXD": 16, "/GPIO8\\USER_LED1": 8, "/GPIO0": 0, "+3.3V": "U3 pad 2 = 3V3",
        "/ESP_EN": "U3 pad 3 = EN"
    },
    "HARDWARE/ESP32-PoE-hardware-revision-M2/ESP32-PoE_Rev_M2.kicad_pcb": {
        "+3.3V": "U6 pad 2 = 3V3", "GND": "U6 4 pads = GND", "/ESP_EN": "U6 pad 3 = EN",
        "/GPIO0": 0, "/GPIO1\\U0TXD": 1, "/GPIO2\\HS2_DATA0": 2, "/GPIO3\\U0RXD": 3,
        "/GPIO4\\U1TXD": 4, "/GPIO5\\SPI_CS": 5, "/GPI39": 39, "/GPI36\\U1RXD": 36, "/GPI35": 35,
        "/GPI34\\BUT1": 34, "/GPIO33": 33, "/GPIO32": 32, "/GPIO16\\I2C-SCL": 16,
        "/GPIO15\\HS2_CMD": 15, "/GPIO14\\HS2_CLK": 14, "/GPIO13\\I2C-SDA": 13
    },
    "esp32c3.kicad_pcb": {
        "/RESET": "U4 pad 8 = EN", "/BATT_MSR": 0, "/GPIO_1": 1, "/GPIO_2": 2, "/GPIO_3": 3,
        "/GPIO_9": 9, "/GPIO_8": 8, "/SDA": 4, "/SCL": 5, "+3.3V": "U4 pad 3 = 3V3",
        "GND": "U4 30 pads = GND", "/USB_D-": 18, "/USB_D+": 19, "/SCK": 10, "/MOSI": 6,
        "/MISO": 7, "/uRx": 20, "/uTx": 21
    },
    "esp32c6.kicad_pcb": {
        "/RESET": "U4 pad 8 = EN", "/GPIO_8": 8, "/GPIO_7": 7, "/GPIO_6": 6, "/BATT_MSR": 0,
        "/GPIO_1": 1, "/GPIO_2": 2, "/GPIO_3": 3, "/SDA": 4, "/SCL": 5, "+3.3V": "U4 pad 3 = 3V3",
        "GND": "U4 30 pads = GND", "/GPIO_9": 9, "/GPIO_14": 14, "/GPIO_15": 15, "/GPIO_18": 18,
        "/GPIO_19": 19, "/GPIO_20": 20, "/SCK": 21, "/MOSI": 22, "/MISO": 23, "/uRx": 17,
        "/uTx": 16
    },
    "glyph-mini-rp2040.kicad_pcb": {
        "/GPIO-9": 9, "/GPIO-10": 10, "/GPIO-11": 11, "/GPIO-12": 12, "/GPIO-13": 13, "/GPIO-0": 0,
        "/GPIO-1": 1, "/GPIO-2": 2, "/GPIO-3": 3, "/GPIO-4": 4, "/GPIO-5": 5, "/GPIO-6": 6,
        "/GPIO-7": 7, "/GPIO-8": 8, "/GPIO-14": 14, "/GPIO-15": 15, "/GPIO-26": 26, "/GPIO-27": 27,
        "/GPIO-28": 28, "/GPIO-29": 29,
        "+3V3": "IC1 6 pads = IOVDD; pad 43 = ADC_AVDD; pad 44 = VREG_VIN; pad 48 = USB_VDD",
        "GND": "IC1 pad 19 = TESTEN; pad 57 = GND"
    },
    "Hardware/SparkFun_Dev_ESP32_C3_MINI.brd": {
        "GND": "U1 30 pads = GND", "IO2O/RXI": 20, "IO21/TXO": 21, "IO5/SDA/I2S_SDI/MTDI": 5,
        "IO7/I2S_SDO/MTDO": 7, "IO6/SCL/I2S_SCK/MTCK": 6, "IO10/I2S_FS": 10, "IO8": 8,
        "IOA0/SCLK": 0, "IOA4/MTMS/I2S_BCK": 4, "IOA1/POCI": 1, "IOA2": 2, "IOA3/PICO": 3,
        "!RESET!": "U1 pad 8 = EN", "3.3V": "U1 pad 3 = 3V3"
    },
    "Hardware/Qwiic_Pocket_Dev_ESP32_C6.brd": {
        "GND": "U1 30 pads = GND", "3.3V": "U1 pad 3 = 3V3", "IO2": 2, "IO3": 3, "IO4": 4,
        "IO5": 5, "IO16/TX": 16, "IO17/RX": 17, "IO18": 18, "IO19": 19
    },
    "Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_pcb": {
        "IO23{slash}SDA": 23, "IO24{slash}SCL": 24, "IO28{slash}BOOT": 28, "IO27{slash}LED": 27,
        "IO26{slash}LP": 26, "IO25{slash}CS": 25, "IO7{slash}SD_DET": 7, "IO0{slash}~{ALRT}": 0,
        "IO11{slash}TX": 11, "IO12{slash}RX": 12, "IO9{slash}POCI": 9, "IO8{slash}PICO": 8,
        "IO10{slash}SCK": 10, "IOA6{slash}ST": 6, "IOA5": 5, "IOA4": 4, "IOA3": 3, "IOA2": 2,
        "IOA1": 1, "GND": "U1 2 pads = GND; pad EPAD = EPAD", "3.3V": "U1 pad 2 = 3V3",
        "~{RST}": "U1 pad 3 = EN"
    },
    "Hardware/Thing_Plus_ESP32_C6.brd": {
        "IO9/BOOT": 9, "IO16/TX": 16, "IO17/RX": 17, "IO21/POCI": 21, "IO20/PICO": 20,
        "IO19/SCK": 19, "IO5": 5, "IO4": 4, "IO3": 3, "IO2": 2, "IO1": 1, "IO0": 0,
        "GND": "U1 2 pads = GND; pad 29 = EPAD; 8 pads = not a pin of the part (past the page's 29)",
        "3.3V": "U1 pad 2 = 3V3", "ESP_EN": "U1 pad 3 = EN", "IO18/!CS!": 18, "IO22/!SD_DET!": 22,
        "IO11/!ALRT!": 11, "IO10": 10, "IO8": 8, "IO23/STAT": 23, "IO15/LP": 15, "IO7/SCL": 7,
        "IO6/SDA": 6
    },
}


#: board -> label -> GPIO, everything arm-none-eabi-g++ reads of its variant.
COMPILED = {
    "Adafruit KB2040": {
        **{f"D{n}": n for n in range(30)},
        "A0": 26, "A1": 27, "A2": 28, "A3": 29, "MISO": 20, "MOSI": 19,
    },
    "PCBCUPID Glyph Mini RP2040": {f"D{n}": n for n in range(30)},
}

#: each arduino-pico file read for `COMPILED` -> the digest of its code.
CODE = {
    "variants/adafruit_kb2040/pins_arduino.h": "b1fccba3c888",
    "variants/pcbcupid_glyph_mini_2040/pins_arduino.h": "529398f2e9c2",
    "variants/generic/common.h": "96c90234c8f3",
}


def _compiled_sources():
    return {name: source for name in COMPILED
            for source in pindefs.BOARDS[name].sources if source.reads_checkout}


def _compiled(name, source):
    """What `source.pins` answers with the compiler: the pins, the files read."""
    pins = {label: _pin(f"GPIO{n}", n) for label, n in COMPILED[name].items()}
    return pins, (*source.paths, "variants/generic/common.h")


def _code_digest(path):
    """A digest of a header's code: comments and blank lines do not move it."""
    text = path.read_text(encoding="utf-8")
    # One pass, so a `/*` inside a `//` comment opens nothing.
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.DOTALL)
    lines = [line.strip() for line in code.splitlines() if line.strip()]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:12]


def _downloaded_boards():
    return {
        name: board for name, board in sorted(pindefs.BOARDS.items())
        if any(not pindefs.PACKAGES[source.package].cloned for source in board.sources)
    }


def _pinned(source):
    """A source's stand-in answers: its file's row of `TRACED`, or of `ANSWERS`,
    which covers every label the registry asks for."""
    (board_file,) = source.paths
    if board_file in TRACED:
        cite = pindefs.PACKAGES[source.package].pin_table.cite
        return {
            net: pindefs.Traced(None, f"{net} -> {found} ({cite})") if isinstance(found, str)
            else pindefs.Traced(_pin(f"GPIO{found}", found), "stood in")
            for net, found in TRACED[board_file].items()
        }
    assert board_file in ANSWERS, f"neither TRACED nor ANSWERS has a row for {board_file}"
    asked = source.read.keywords
    labels = {*asked["labels"], *(asked.get("nets") or {})}
    answers = ANSWERS[board_file].get(source.read.func, {})
    assert set(answers) == labels, (
        f"ANSWERS needs {source.read.func.__name__} of {board_file} to answer {sorted(labels)}")
    return answers


def test_the_committed_files_are_checked_without_the_downloads(tmp_path, monkeypatch):
    """Every board with a source `--fetch` does not clone, that source stood in,
    and the compiler's reading with it where no compiler is installed."""
    _needs_the_fetched_packages()
    boards = _downloaded_boards()
    uncompiled = _unread_without_a_compiler()
    for name, board in boards.items():
        sources = []
        for source in board.sources:
            if not pindefs.PACKAGES[source.package].cloned:
                answered = _pinned(source)
                for path in source.paths:
                    (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
                    (tmp_path / path).write_text("stands in for the download", encoding="utf-8")
                source = dataclasses.replace(
                    source, root=tmp_path, read=lambda texts, found=answered: dict(found))
            elif source.reads_checkout and name in uncompiled:
                read = _compiled(name, source)
                source = dataclasses.replace(
                    source, read=lambda texts, checkout, read=read: read)
            sources.append(source)
        monkeypatch.setitem(pindefs.BOARDS, name,
                            dataclasses.replace(board, sources=tuple(sources)))

    # Only once every board stands in: a chip's table reads all of its boards.
    for name in boards:
        on_disk = json.loads(pindefs.board_path(name).read_text(encoding="utf-8"))
        assert _document_pins_only(pindefs.filled_board(name)) == _document_pins_only(
            on_disk), name

    # A stand-in's bytes are not the download's, so its digest is blanked;
    # `test_the_two_artefacts_cite_the_same_revisions_as_each_other` holds the
    # block's cited digest to the board file's.
    def comparable(block):
        return re.sub(r" @ sha256:[0-9a-f]{12}\b", " @ <digest>", _pins_only(block))

    chips = {board.chip for board in boards.values()}
    for chip in sorted(chips.intersection(pindefs.chips_with_header_markers())):
        text = pindefs.module_path(chip).read_text(encoding="utf-8")
        block = text[text.find(pindefs.HEADER_BEGIN):
                     text.find(pindefs.HEADER_END) + len(pindefs.HEADER_END)]
        assert comparable(block) == comparable(
            pindefs.render_header(pindefs.header_table(chip))), chip


def test_the_pinned_answers_are_what_the_download_answers():
    """Where the files are on disk, the stand-ins above are held to them."""
    read, absent = set(), {}
    for name, board in _downloaded_boards().items():
        for source in board.sources:
            package = pindefs.PACKAGES[source.package]
            if package.cloned:
                continue
            pinned = _pinned(source)
            (board_file,) = source.paths
            traced = board_file in TRACED
            read.add(board_file if traced else (board_file, source.read.func))
            files = [source.root / path for path in source.paths]
            if not all(file.is_file() for file in files):
                absent[board_file] = package.how_to_fetch()
                continue
            texts = tuple(file.read_text(encoding="utf-8", errors="replace") for file in files)
            found = source.read(texts)
            if traced:
                # A stand-in says the reader's `via` only where there is no pin.
                assert {net: one.pin or one for net, one in found.items()} == {
                    net: one.pin or one for net, one in pinned.items()}, (name, board_file)
            else:
                assert found == pinned, (name, board_file)
    assert read == {*TRACED, *((board_file, reader) for board_file, readers in ANSWERS.items()
                               for reader in readers)}
    if absent:
        pytest.skip("; ".join(f"{file} absent, {how}" for file, how in sorted(absent.items())))


def test_the_code_behind_the_pinned_compiler_answers_has_not_moved():
    _needs_the_fetched_packages("arduino-pico")
    checkout = pindefs.BSP_DIR / "arduino-pico"
    found = {}
    for name, source in _compiled_sources().items():
        # The build's flags reach the compiler too, and no digest covers them.
        build = pindefs.pico_build(checkout, source.read.keywords["variant"])
        assert not [flag for flag in build.flags if re.match(r"-[DU]_*PIN_", flag)], name
        for path in _compiled(name, source)[1]:
            found[path] = _code_digest(checkout / path)
    assert found == CODE, (
        "arduino-pico's code moved: where arm-none-eabi-g++ is installed, run "
        "test_the_pinned_compiler_answers_are_what_the_compiler_reads, then pin these digests")


def test_the_pinned_compiler_answers_are_what_the_compiler_reads():
    checkout = _needs_the_pico_preprocessor()
    for name, source in _compiled_sources().items():
        texts = tuple((checkout / path).read_text(encoding="utf-8") for path in source.paths)
        assert source.pins(checkout, texts) == _compiled(name, source), name
