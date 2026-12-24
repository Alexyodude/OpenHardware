# OpenHardware - what the datasheet modeller tells a reader to run.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`tools/model_from_datasheet.py`, where it needs nothing fetched."""

from __future__ import annotations

import pathlib

#: The composer is imported here, before any test can patch `is_file`: it
#: reads the disk as it loads.
from tools import compose_board_3d  # noqa: F401
from tools import model_from_datasheet


def test_a_missing_board_file_names_the_command_that_fetches_it(capsys,
                                                                monkeypatch):
    """It named the composer for the STM32C5's, which it does not fetch (OH-410)."""
    composer = "python tools/compose_board_3d.py --board "
    fetches = {
        "ESP32-C5.kicad_pcb": composer + "XIAO-ESP32-C5-DIP",
        "ESP32-C6.kicad_pcb": composer + "XIAO-ESP32-C6-DIP",
        "RP2350.kicad_pcb": composer + "XIAO-RP2350-DIP",
        "nRF54L15.kicad_pcb": composer + "XIAO-nRF54l15-DIP",
        "XIAO STM32C5.kicad_pcb":
            "python tools/get_board_sources.py seeed-xiao-stm32c5",
        "ESP32S3.kicad_pcb":
            "python tools/get_board_sources.py seeed-opl-kicad-library",
        "Seeed Studio XIAO nRF52840 v1.3.kicad_pcb":
            "python tools/get_board_sources.py seeed-opl-kicad-library",
    }
    built = (
        *((model_from_datasheet.build_socket, s) for s in model_from_datasheet.SOCKETS),
        *((model_from_datasheet.build_slab, s) for s in model_from_datasheet.SLABS),
        *((model_from_datasheet.build_pack, s) for s in model_from_datasheet.PACKS),
    )
    #: Every board file reads as unfetched, wherever the tests run.
    monkeypatch.setattr(pathlib.Path, "is_file", lambda path: False)
    for build, spec in built:
        assert build(spec, check=True) == 3, spec.pcb.name
        said = capsys.readouterr().out
        assert said.endswith(f"Run: {fetches[spec.pcb.name]}\n"), said
