# OpenHardware - a hand download that only captions leaves its board checked (OH-610).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `test_import_pindefs.py` leaves out every board with a source that is not on
# disk, and CI fetches the `--fetch` clones alone. Where that source answers
# only captions -- which key no `HEADER` row -- the answer is pinned here and
# stands in for the file, so the board's committed artefacts are still checked.

import dataclasses
import json

import pytest

from tests.rules.test_import_pindefs import (
    _document_pins_only,
    _needs_the_fetched_packages,
    _pins_only,
)
from tools import import_pindefs as pindefs

#: (board, package) -> everything that source answers on it, label -> caption.
CAPTIONS = {("XIAO-RP2350-SMD", "seeed-pcb"): {"EN": "RUN"}}


def test_the_committed_files_are_checked_without_the_caption_only_download(tmp_path, monkeypatch):
    _needs_the_fetched_packages()
    for (name, package), captions in CAPTIONS.items():
        assert not pindefs.PACKAGES[package].firmware, package
        assert not [pin for pin in captions.values() if pindefs._CHIP_PIN_NAME.match(pin)], (
            f"{name}: a pin in the part's numbering keys a HEADER row, not a caption")
        answered = {label: pindefs.ChipPin(pin, None) for label, pin in captions.items()}
        board = pindefs.BOARDS[name]
        sources = []
        for source in board.sources:
            if source.package == package:
                for path in source.paths:
                    (tmp_path / path).write_text("stands in for the download", encoding="utf-8")
                source = dataclasses.replace(
                    source, root=tmp_path, read=lambda texts, found=answered: dict(found))
            sources.append(source)
        monkeypatch.setitem(pindefs.BOARDS, name,
                            dataclasses.replace(board, sources=tuple(sources)))

        on_disk = json.loads(pindefs.board_path(name).read_text(encoding="utf-8"))
        assert _document_pins_only(pindefs.filled_board(name)) == _document_pins_only(
            on_disk), name

        text = pindefs.module_path(board.chip).read_text(encoding="utf-8")
        block = text[text.find(pindefs.HEADER_BEGIN):
                     text.find(pindefs.HEADER_END) + len(pindefs.HEADER_END)]
        assert _pins_only(block) == _pins_only(
            pindefs.render_header(pindefs.header_table(board.chip))), board.chip


def test_the_pinned_captions_are_what_the_download_answers():
    """Where the file is on disk, the stand-in above is held to it."""
    for (name, package), captions in CAPTIONS.items():
        board = pindefs.BOARDS[name]
        only = tuple(source for source in board.sources if source.package == package)
        assert only, f"{name} no longer reads {package}"
        if not all(source.root.is_dir() for source in only):
            pytest.skip(pindefs.PACKAGES[package].how_to_fetch())
        claims = pindefs.published_pins(
            dataclasses.replace(board, sources=only), pindefs.BSP_DIR)
        assert {label: (claim.pin.name, claim.pin.index)
                for label, found in claims.items() for claim in found} == {
                    label: (pin, None) for label, pin in captions.items()}, name
