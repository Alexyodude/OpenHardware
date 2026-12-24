# OpenHardware - the XIAO ESP32S3 and nRF52840 composed from Seeed's library.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""OH-425: the two boards drawn from Seeed's OPL_Kicad_Library are the boards
this project simulates, and what composing them asked of the composer holds.

Tests that read the board files skip, saying so, until
`python tools/get_board_sources.py seeed-opl-kicad-library` has run.
"""

from __future__ import annotations

import dataclasses
import json
import math
import re

import pytest

from tools import compose_board_3d as compose
from tools import model_from_datasheet

BOARDS = {"XIAO-ESP32-S3-DIP": ("J1", "J2"), "XIAO-nRF52840-DIP": ("J1", "J2")}


def layout_of(board: str):
    spec = next(s for s in compose.COMPOSITIONS if s.board == board)
    if not spec.layout.is_file():
        pytest.skip(f"SKIPPED: {spec.layout.name} is not fetched: {spec.fetch_with}")
    return compose.read_layout(spec.layout)


def test_the_castellations_are_where_the_simulated_board_has_its_pads():
    """**The board file is the board simulated**, and not another revision:
    the header pads this model states for the page stand where the pad map
    has them, each beside the pad of its own name. Compared as distances from
    the pad called GND, which no choice of origin can alter, and every angle
    is a quarter turn, so a half-turned file fails by name."""
    for board in BOARDS:
        spec = next(s for s in compose.COMPOSITIONS if s.board == board)
        layout = layout_of(board)
        shown = json.loads((compose.REPO / "webui" / "boards" / f"{board}.json")
                           .read_text(encoding="utf-8"))
        scale = shown["px_per_mm"]
        simulated = {p["label"]: (p["x"] / scale, p["y"] / scale)
                     for p in shown["pads"] if p["group"].startswith("header")}
        # Each contact is two pads, the half hole at the edge and the land
        # inside it; the pad map states the land, the nearer to the middle.
        stated = compose.stated_header_pads(spec, layout, [], (0.0, 0.0))
        middle = tuple(sum(p[i] for p in stated) / len(stated) for i in (0, 1))
        drawn: dict[str, tuple[float, float]] = {}
        for x, y, _w, _h, name in stated:
            pin = re.search(r"\bD\d+\b", name.replace("_", " "))
            label = pin[0] if pin else {"VCC_3V3": "3V3_OUT", "3V3": "3V3_OUT"}.get(name, name)
            if label not in drawn or math.dist((x, y), middle) < math.dist(
                    drawn[label], middle):
                drawn[label] = (x, y)
        assert set(drawn) == set(simulated), (board, set(drawn) ^ set(simulated))
        assert len(simulated) == 14, (board, simulated)
        ours, theirs = _from_ground(drawn), _from_ground(simulated)
        for label, at in ours.items():
            # An eighth of a millimetre a pixel, rounded: 0.03 mm at the most.
            assert math.dist(at, theirs[label]) < 0.03, (board, label, at, theirs[label])


def _from_ground(pads: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float]]:
    """Every pad as (along, across) from GND toward VBUS, which neither the
    file's origin nor its quarter turn alters, and a mirror image does."""
    gx, gy = pads["GND"]
    ux, uy = pads["VBUS"][0] - gx, pads["VBUS"][1] - gy
    size = math.hypot(ux, uy)
    ux, uy = ux / size, uy / size
    return {name: ((x - gx) * ux + (y - gy) * uy, (y - gy) * ux - (x - gx) * uy)
            for name, (x, y) in pads.items()}


def test_an_ipc_pitch_is_not_a_lead_count():
    """AQFN50P700X700X85 is a 0.50 mm pitch; read as fifty leads it refused
    Nordic's 73-lead model."""
    assert compose._leads("AQFN50P700X700X85_HS-74N", compose._VENDOR_LEADS) is None
    assert compose._leads("QFN56G-0.4-7X7MM", compose._VENDOR_LEADS) == 56


def test_a_models_own_printed_dot_decides_its_turn(monkeypatch):
    """**The nRF52840 the right way round.** Nordic's AQFN-73 leaves leads out
    unevenly, so the vertices a half turn moves are mostly leads, and their
    middle put turn 270 nearest the marker. The dot KiCad prints on the model
    is a pin-1 mark and the leads are not. The second half is why the constant
    is there: without it the wrong turn wins."""
    layout = layout_of("XIAO-nRF52840-DIP")
    chip = next(e for e in layout.elements if e.package == "AQFN50P700X700X85_HS-74N")
    part = next(c for c in compose.CORRESPONDENCE if c.package == chip.package)
    pytest.importorskip("OCP")
    step = compose.cached(part, part.url, ".step")
    if not step.is_file():
        pytest.skip(f"SKIPPED: {step.name} is not fetched")
    mesh, _box = compose.component_mesh(part, compose.DEFLECTION)
    assert compose.MARKING_COLOUR in mesh.groups
    misses = compose.mark_turns(chip, mesh, 1.25, (0.0, 0.0))
    assert min(misses, key=misses.get) == 0.0, misses
    monkeypatch.setattr(compose, "MARKING_COLOUR", "#not a colour")
    blind = compose.mark_turns(chip, mesh, 1.25, (0.0, 0.0))
    assert min(blind, key=blind.get) != 0.0, blind


#: Seeed's STEP of each board, under the name `tools/import_3d_model.py` cached
#: it by until OH-425, and the archive it is in. No tool here fetches either
#: now, because their licence is not stated and no board draws them.
SEEED_STEPS = {
    "XIAO-ESP32-S3-DIP": (
        "ESP32-S3.step", "https://files.seeedstudio.com/wiki/"
        "SeeedStudio-XIAO-ESP32S3/res/seeed-studio-xiao-esp32s3-3d_model.zip"),
    "XIAO-nRF52840-DIP": (
        "nRF52840.step", "https://files.seeedstudio.com/wiki/XIAO-BLE/"
        "seeed-studio-xiao-nrf52840-3d-model.zip"),
}


def _largest_flat_solid(step) -> tuple[float, float, float]:
    """The sides, shortest first, of the solid of a STEP with the largest plan."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer

    reader = STEPControl_Reader()
    reader.ReadFile(str(step))
    reader.TransferRoots()
    found = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
    solids = []
    while found.More():
        box = Bnd_Box()
        BRepBndLib.AddOptimal_s(found.Current(), box, False, False)
        low, high = box.CornerMin(), box.CornerMax()
        solids.append(tuple(sorted((high.X() - low.X(), high.Y() - low.Y(),
                                    high.Z() - low.Z()))))
        found.Next()
    return max(solids, key=lambda sides: sides[1] * sides[2])


def test_the_thickness_is_the_pcb_solids_in_the_vendors_step():
    """Both board files say 1.6 mm, KiCad's default, with no stackup, so the
    thickness drawn is read against the PCB in Seeed's own STEP: the solid of
    the largest plan, which has to be the board's own size to be the PCB."""
    pytest.importorskip("OCP")
    missing = []
    for board, (name, url) in SEEED_STEPS.items():
        step = compose.REPO / "third_party" / "seeed-3d" / name
        if not step.is_file():
            missing.append(f"{step} (the .step in {url})")
            continue
        thick, across, along = _largest_flat_solid(step)
        assert (round(across, 1), round(along, 1)) == (17.8, 21.0), (name, across, along)
        for drawn in (board, board.replace("-DIP", "-SMD")):
            spec = next(s for s in compose.COMPOSITIONS if s.board == drawn)
            assert abs(spec.thickness_mm - thick) < 0.001, (drawn, thick)
    if missing:
        pytest.skip(f"SKIPPED: not there: {', '.join(missing)}")


def test_the_smd_model_serves_the_pad_mapped_board_too():
    serves = {s.board: s.serves for s in compose.COMPOSITIONS}
    assert serves["XIAO-ESP32-S3-SMD"] == ("XIAO-ESP32-S3-SMD_PAD",)
    assert serves["XIAO-nRF52840-SMD"] == ()


def test_a_borrowed_envelope_is_held_to_the_drawing_it_is_used_with():
    """The USB socket's Description is empty in the licensed file, so its
    8.9*7.3*3.2 is Seeed's statement on another board: the F.Fab body of the
    file read has to agree with it."""
    socket = next(s for s in model_from_datasheet.SOCKETS
                  if s.package == "USB2.0-TYPE-C")
    if not socket.pcb.is_file():
        pytest.skip(f"SKIPPED: {socket.pcb.name} is not fetched")
    assert socket.stated is not None and "OH-425" in socket.stated[1]
    model_from_datasheet.socket_geometry(socket)
    wrong = dataclasses.replace(socket, stated=("12.9*7.3*3.2mm", "nobody"))
    with pytest.raises(SystemExit):
        model_from_datasheet.socket_geometry(wrong)
