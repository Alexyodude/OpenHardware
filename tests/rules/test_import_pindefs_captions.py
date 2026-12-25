# OpenHardware - a hand download CI never has leaves its boards checked (OH-610, OH-643).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `test_import_pindefs.py` leaves out every board with a source that is not on
# disk, and CI fetches the `--fetch` clones alone, so never `seeed-pcb`. What
# each of its board files answers is pinned here and stands in for the
# download, so those boards' committed artefacts are still checked against the
# cloned packages. CI trusts this table; the second test holds it to the readers
# wherever the download is on disk.

import dataclasses
import json
import re

import pytest

from tests.rules.test_import_pindefs import (
    _document_pins_only,
    _needs_the_fetched_packages,
    _pins_only,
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
}


def _hand_downloaded_boards():
    return {
        name: board for name, board in sorted(pindefs.BOARDS.items())
        if any(source.package == "seeed-pcb" for source in board.sources)
    }


def _pinned(source):
    """The table's row for a source, which covers every label the registry asks for."""
    (board_file,) = source.paths
    asked = source.read.keywords
    labels = {*asked["labels"], *(asked.get("nets") or {})}
    answers = ANSWERS.get(board_file, {}).get(source.read.func, {})
    assert set(answers) == labels, (
        f"ANSWERS needs {source.read.func.__name__} of {board_file} to answer {sorted(labels)}")
    return answers


def test_the_committed_files_are_checked_without_the_hand_download(tmp_path, monkeypatch):
    _needs_the_fetched_packages()
    boards = _hand_downloaded_boards()
    for name, board in boards.items():
        sources = []
        for source in board.sources:
            if source.package == "seeed-pcb":
                answered = _pinned(source)
                for path in source.paths:
                    (tmp_path / path).write_text("stands in for the download", encoding="utf-8")
                source = dataclasses.replace(
                    source, root=tmp_path, read=lambda texts, found=answered: dict(found))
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
    read, absent = set(), set()
    for name, board in _hand_downloaded_boards().items():
        for source in board.sources:
            if source.package != "seeed-pcb":
                continue
            pinned = _pinned(source)
            (board_file,) = source.paths
            read.add((board_file, source.read.func))
            files = [source.root / path for path in source.paths]
            if not all(file.is_file() for file in files):
                absent.add(board_file)
                continue
            texts = tuple(file.read_text(encoding="utf-8", errors="replace") for file in files)
            assert source.read(texts) == pinned, (name, board_file)
    assert read == {(board_file, reader) for board_file, readers in ANSWERS.items()
                    for reader in readers}
    if absent:
        pytest.skip(f"{sorted(absent)} absent; "
                    f"{pindefs.PACKAGES['seeed-pcb'].how_to_fetch()}")
