# SPDX-License-Identifier: MIT
"""`webui/static/pad-labels.js`, run under node on every board here (OH-384).

A board with no 3D model draws its pads' names on its own face. What could go
wrong is a name over a pad, over another name or off the board, and none of
that is visible to Python, so the real module runs and its boxes are checked.
"""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess

import pytest

from webui import api

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODULE = ROOT / "webui" / "static" / "pad-labels.js"
RENDERER = ROOT / "webui" / "static" / "board3d.js"

#: A letter's width as a share of its height: a stand-in for the font the page
#: measures, near what capitals average in a semibold sans (GND 0.73, MOSI 0.63
#: in Segoe UI). What is placed is checked against the same widths.
LETTER = 0.75
RADIUS = 4.2


def run(faces: list[dict], tmp_path: pathlib.Path) -> list[dict]:
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; pad-labels.js needs one to run")
    script = tmp_path / "probe.mjs"
    script.write_text(
        f"import {{ placeLabels }} from {json.dumps(MODULE.as_uri())};\n"
        f"const faces = {json.dumps(faces)};\n"
        "console.log(JSON.stringify(faces.map((f) => placeLabels(f.pads, f.width,"
        f" f.height, {RADIUS}, (t, h) => t.length * h * {LETTER}))));\n",
        encoding="utf-8")
    done = subprocess.run([node, str(script)], capture_output=True, text=True,
                          encoding="utf-8", timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.splitlines()[-1])


def overlap(a: dict, b: dict) -> bool:
    return (a["x0"] < b["x1"] and b["x0"] < a["x1"]
            and a["y0"] < b["y1"] and b["y0"] < a["y1"])


def test_no_name_covers_a_pad_or_a_name_or_leaves_the_board(tmp_path):
    faces = []
    for path in sorted((ROOT / "webui" / "boards").glob("*.json")):
        board = api.pad_view(path.stem, None, None)
        assert board["present"], path.name
        for under in (False, True):
            pads = [p for p in board["pads"] if p["x"] is not None
                    and (p["group"] == "underside") == under]
            if pads:
                faces.append({"board": board["board"], "width": board["width"],
                              "height": board["height"], "pads": pads})
    assert faces, "no board was read, so nothing was checked"
    for face, result in zip(faces, run(faces, tmp_path), strict=True):
        name = face["board"]
        assert len(result["placed"]) + len(result["missed"]) == len(face["pads"]), name
        discs = [{"x0": p["x"] - RADIUS, "x1": p["x"] + RADIUS,
                  "y0": p["y"] - RADIUS, "y1": p["y"] + RADIUS} for p in face["pads"]]
        boxes = [one["box"] for one in result["placed"]]
        for i, box in enumerate(boxes):
            assert not any(overlap(box, disc) for disc in discs), (name, result["placed"][i])
            assert not any(overlap(box, other) for other in boxes[:i]), (name, i)
            assert box["x0"] >= 0 and box["y0"] >= 0, (name, box)
            assert box["x1"] <= face["width"] and box["y1"] <= face["height"], (name, box)


def test_a_name_that_fits_nowhere_is_reported_and_not_drawn(tmp_path):
    pads = [{"pin": "A", "label": "A_NAME_LONGER_THAN_THE_BOARD", "x": 10, "y": 10}]
    [result] = run([{"pads": pads, "width": 20, "height": 20}], tmp_path)
    assert result == {"placed": [], "missed": ["A_NAME_LONGER_THAN_THE_BOARD"]}


def test_kicad_markup_is_drawn_as_what_it_stands_for(tmp_path):
    """`{slash}` is "/", and `~{X}` and EAGLE's `!X!` are X overlined; Arduino's
    `~11` is itself."""
    labels = ["IO0{slash}~{ALRT}", "~11", "IO18/!CS!", "!RESET"]
    pads = [{"pin": str(i), "label": label, "x": 10, "y": 20 + 40 * i}
            for i, label in enumerate(labels)]
    [result] = run([{"pads": pads, "width": 400, "height": 180}], tmp_path)
    assert result["missed"] == []
    assert [[(r["text"], r["over"]) for r in one["runs"]] for one in result["placed"]] == [
        [("IO0/", False), ("ALRT", True)], [("~11", False)],
        [("IO18/", False), ("CS", True)], [("RESET", True)]]
    assert result["placed"][0]["text"] == "IO0/ALRT"


def test_the_sheet_a_net_is_on_is_no_part_of_its_name(tmp_path):
    """And a name too long for its board falls back to its first word."""
    pads = [{"pin": "A", "label": "/SDA", "x": 10, "y": 20},
            {"pin": "B", "label": "/GPIO8\\USER_LED1", "x": 10, "y": 60}]
    [result] = run([{"pads": pads, "width": 60, "height": 80}], tmp_path)
    assert [one["text"] for one in result["placed"]] == ["SDA", "GPIO8"]


def test_a_net_nobody_named_is_not_drawn_as_a_pin_name(tmp_path):
    labels = ["unconnected-(U3-GPIO6-Pad3)", "Net-(JP11-B)", "NetSync"]
    pads = [{"pin": str(i), "label": label, "x": 10, "y": 20 + 40 * i}
            for i, label in enumerate(labels)]
    [result] = run([{"pads": pads, "width": 400, "height": 140}], tmp_path)
    assert result["missed"] == labels[:2]
    assert [one["text"] for one in result["placed"]] == ["NetSync"]


def test_the_marks_are_flat():
    """OH-95: no cylinder is drawn on a board, with a model or without."""
    source = RENDERER.read_text(encoding="utf-8")
    marks = source.split("function markPads(layout) {", 1)[1].split("\n}\n", 1)[0]
    assert "CircleGeometry" in marks and "Cylinder" not in marks
