# OpenHardware -- one board drawn twice while its vendor mesh is in flight.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# **OH-304.** `loadModel` in webui/static/board3d.js drops a mesh that arrives
# after `showBoard` has run again only when the board on screen has a
# different NAME. The panel's `reload` draws after every load and every pick,
# unawaited, so the same board drawn twice before its mesh arrives passes that
# guard twice, and both meshes are placed on the newest board group.
#
# Its own file, and not a test in tests/webui/test_board3d.py, so that a
# ticket waiting on board3d.js does not hold that file too. It runs the page
# under node with the harness test_board3d.py already has for OH-215, loaded
# from that file rather than copied.

import importlib.util
import json
import pathlib
import shutil
import subprocess

import pytest

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("_board3d_harness", HERE / "test_board3d.py")
_harness = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_harness)

#: Draws one board `draws` times, each with its model, holding every fetch
#: until all the draws are in; then lets the meshes arrive in `order` (indices
#: into the fetches made) and prints how many models the board group gained
#: and whether `view.model` is one of them.
TWICE_PROBE = r"""
import { register } from "node:module";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
import path from "node:path";

const [STATIC, HOOKS, CASES] = process.argv.slice(2);
register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
const THREE = await import(
  pathToFileURL(path.join(STATIC, "vendor", "three.module.js")).href);
const page = await import(pathToFileURL(path.join(STATIC, "board3d.js")).href);
const { view } = page.__probe;

const held = [];
globalThis.fetch = (file) => new Promise((resolve) => held.push(() => {
  const bytes = readFileSync(file);
  resolve({ ok: true, arrayBuffer: async () => bytes.buffer.slice(
    bytes.byteOffset, bytes.byteOffset + bytes.byteLength) });
}));
view.renderer = { domElement: { dispatchEvent() {} } };
view.scene = new THREE.Scene();
view.camera = new THREE.PerspectiveCamera();
view.controls = { target: new THREE.Vector3(), update() {} };
const grey = new THREE.Color(0.5, 0.5, 0.5);
view.palette = { surface: grey, line: grey,
                 states: { unknown: grey, high: grey, low: grey, input: grey } };
const settle = async () => {
  for (let i = 0; i < 20; i++) await new Promise((r) => setTimeout(r, 0));
};

const out = [];
for (const { name, layout, file, draws, order } of JSON.parse(readFileSync(CASES, "utf-8"))) {
  held.length = 0;
  for (let i = 0; i < draws; i++) page.showBoard(layout, { file });
  const before = new Set(view.board.children);
  const releases = [...held];
  for (const k of order) { releases[k](); await settle(); }
  const added = view.board.children.filter((child) => !before.has(child));
  out.push({ name, fetched: releases.length, models: added.length,
             current: added.includes(view.model) });
}
console.log(JSON.stringify(out));
"""


def drawn_by_the_page(directory: pathlib.Path, cases: list[dict],
                      static: pathlib.Path = _harness.STATIC) -> list[dict]:
    """Run TWICE_PROBE against the page in `static`; skips without node."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the race is in the page's own JS and "
                    "needs one to run")
    hooks = directory / "hooks.mjs"
    probe = directory / "probe.mjs"
    listing = directory / "cases.json"
    hooks.write_text(_harness.PLACEMENT_HOOKS, encoding="utf-8")
    probe.write_text(TWICE_PROBE, encoding="utf-8")
    listing.write_text(json.dumps(cases), encoding="utf-8")
    done = subprocess.run([node, str(probe), str(static), str(hooks), str(listing)],
                          capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def race_cases(directory: pathlib.Path) -> list[dict]:
    """One board drawn once, and drawn twice with its two meshes arriving in
    each order. A one-triangle model carrying only the `pcb` extra, so this
    runs on a fresh checkout with no model built."""
    model = directory / "model.glb"
    _harness.one_triangle_glb(model, {"long": 20.0, "short": 10.0, "thickness": 1.6})
    layout = {"board": "one board", "width": 200, "height": 100,
              "px_per_mm": 8.0, "supply": None, "led_parts": None,
              "pads": [{"label": label, "pin": label, "chip_pin": None,
                        "x": x, "y": y, "group": "header", "state": "unknown"}
                       for label, x, y in (("A", 30.0, 30.0), ("B", 70.0, 70.0))]}
    common = {"layout": layout, "file": str(model)}
    return [{"name": "drawn once", "draws": 1, "order": [0], **common},
            {"name": "twice, meshes in order", "draws": 2, "order": [0, 1], **common},
            {"name": "twice, meshes reversed", "draws": 2, "order": [1, 0], **common}]


@pytest.mark.xfail(strict=True, reason=(
    "OH-304: the fix is in webui/static/board3d.js, claimed by OH-161; take "
    "this marker off when it lands"))
def test_one_board_drawn_twice_while_its_mesh_is_in_flight_places_one_model(tmp_path):
    """**OH-304: two draws of one board placed its model twice.** `loadModel`
    compared the drawn board's NAME with the one it fetched for, so a mesh
    fetched for a board group `showBoard` has since replaced with another of
    the same board still passed, and was placed on the newer group beside
    that group's own mesh.

    The page is drawn once, then twice with both meshes held until both draws
    are in, released in each order. One model each time, and it is the one
    `view.model` names.

    Seen red (2026-12-20) against board3d.js as it is: both twice-drawn cases
    gained 2 models. Seen green, with the rest of test_board3d.py, against a
    copy of the tree whose `loadModel(layout, model, board = view.board)` is
    handed `view.board` by `showBoard` and returns when `view.board !== board`.
    """
    drawn = drawn_by_the_page(tmp_path, race_cases(tmp_path))
    assert all(case["fetched"] == (1 if case["name"] == "drawn once" else 2)
               for case in drawn), drawn
    assert [(case["name"], case["models"], case["current"]) for case in drawn] == [
        ("drawn once", 1, True),
        ("twice, meshes in order", 1, True),
        ("twice, meshes reversed", 1, True),
    ], drawn
