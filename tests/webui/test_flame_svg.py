# OpenHardware - folded stacks drawn as an SVG, alone and before and after.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`tools/flame_svg.py`, with the real FlameGraph scripts where they are (OH-683).

The drawings are flamegraph.pl's, so what is held here is what this repository
adds: which file is which side of a difference, which way round the colours go,
and that nothing unpinned is run. The tests that draw skip -- by name -- until
the tool has fetched the scripts once, because a test fetches nothing.
"""

from __future__ import annotations

import re
import shutil
import xml.etree.ElementTree as ET

import pytest

from tools import flame_svg

SVG = "{http://www.w3.org/2000/svg}"
BEFORE = "tick 1000\ntick;run;step 90000\ntick;zero 9000\n"
AFTER = "tick 1000\ntick;run;step 40000\ntick;added 9000\n"


@pytest.fixture
def drawn():
    if shutil.which("perl") is None:
        pytest.skip("no perl on PATH; FlameGraph needs one")
    for name in flame_svg.SCRIPTS:
        if not (flame_svg.CACHE / flame_svg.COMMIT / name).is_file():
            pytest.skip(f"{name} is not fetched; tools/flame_svg.py does it on its first run")


def _file(folder, name, text):
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def _boxes(path) -> dict[str, tuple[float, float, float, tuple[int, ...]]]:
    """Each stage's left edge, width, top and colour."""
    boxes = {}
    for group in ET.parse(path).getroot().iter(f"{SVG}g"):
        title, box = group.find(f"{SVG}title"), group.find(f"{SVG}rect")
        if title is not None and box is not None:
            boxes[title.text.split(" (")[0]] = (
                float(box.get("x")), float(box.get("width")), float(box.get("y")),
                tuple(int(part) for part in re.findall(r"\d+", box.get("fill"))))
    return boxes


def test_a_box_is_as_wide_as_its_time_and_beside_its_neighbours_by_name(drawn, tmp_path):
    out = tmp_path / "run.svg"
    assert flame_svg.main([_file(tmp_path, "run.folded", BEFORE), "--out", str(out)]) == 0
    boxes = _boxes(out)
    tick, run, step, zero = (boxes[name] for name in ("tick", "run", "step", "zero"))
    assert run[1] / tick[1] == pytest.approx(0.90, abs=0.001)
    assert zero[1] / tick[1] == pytest.approx(0.09, abs=0.001)
    assert run[0] < zero[0]
    # A flame: the stage above is what the one below is made of.
    assert step[2] < run[2] < tick[2]


def test_red_is_longer_than_before_in_both_drawings_of_a_change(drawn, tmp_path, capsys):
    out = tmp_path / "change.svg"
    assert flame_svg.main([_file(tmp_path, "after.folded", AFTER), "--out", str(out),
                           "--before", _file(tmp_path, "before.folded", BEFORE)]) == 0
    assert "tick: 100.00 ms a frame before, 50.00 ms after (-50.0%)" in capsys.readouterr().out
    after, before = _boxes(out), _boxes(tmp_path / "change.before.svg")
    # Each file is as wide as its own run, and only one has what is gone.
    assert after["step"][1] / after["tick"][1] == pytest.approx(0.8, abs=0.001)
    assert before["step"][1] / before["tick"][1] == pytest.approx(0.9, abs=0.001)
    assert "zero" not in after and "added" not in before
    for boxes in (after, before):
        red, _, blue = boxes["step"][3]
        assert blue > red
    assert after["added"][3][0] > after["added"][3][2]
    assert before["zero"][3][2] > before["zero"][3][0]


def test_a_stage_is_coloured_by_its_own_time_and_not_by_the_stages_in_it(drawn, tmp_path):
    """flamegraph.pl's way, and what the subtitle and the rule tell the reader."""
    out = tmp_path / "change.svg"
    # Its name would be run as a command, were difffolded.pl given it.
    before = _file(tmp_path, "before|", "tick 5000\ntick;run 9000\ntick;run;step 10000\n")
    after = _file(tmp_path, "after|", "tick 5000\ntick;run 8000\ntick;run;step 90000\n")
    assert flame_svg.main([after, "--before", before, "--out", str(out)]) == 0
    assert "Colour is a stage's own time" in out.read_text(encoding="utf-8")
    boxes = _boxes(out)
    assert boxes["step"][3][0] > boxes["step"][3][2]
    # `run` as a whole took 79 ms longer, and its own part 1 ms less.
    assert boxes["run"][3][2] > boxes["run"][3][0]


def test_frames_of_two_stages_are_not_compared(tmp_path):
    with pytest.raises(SystemExit, match="frames of two stages, 'tick' before and 'build' after"):
        flame_svg.main([_file(tmp_path, "after.folded", "build 5\n"), "--out", "unused.svg",
                        "--before", _file(tmp_path, "before.folded", "tick 5\n")])


def test_a_file_that_is_not_one_stages_stacks_is_refused_by_name(tmp_path):
    for text, why in (("tick;run\n", ":1 is not a folded stack"), ("", "holds 0"),
                      ("tick 5\nbuild 5\n", "holds 2")):
        with pytest.raises(SystemExit, match=why):
            flame_svg.main([_file(tmp_path, "bad.folded", text), "--out", "unused.svg"])


def test_a_script_that_is_not_the_pinned_one_is_not_run(tmp_path, monkeypatch):
    monkeypatch.setattr(flame_svg, "CACHE", tmp_path)
    (tmp_path / flame_svg.COMMIT).mkdir()
    (tmp_path / flame_svg.COMMIT / "flamegraph.pl").write_text("print 'other';\n")
    with pytest.raises(SystemExit, match="flamegraph.pl is not the pinned file"):
        flame_svg.run("flamegraph.pl")


def test_without_perl_it_says_skipped(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(flame_svg.shutil, "which", lambda name: None)
    assert flame_svg.main([_file(tmp_path, "run.folded", BEFORE), "--out", "unused.svg"]) == 3
    assert capsys.readouterr().out.startswith("SKIPPED: ")
