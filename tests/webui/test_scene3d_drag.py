# OpenHardware — whose finger draws a wire in the 3D wiring view.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# These run `webui/static/scene3d.js` itself under node: its own pointer
# handlers, on a canvas that is an `EventTarget`, picking by its own raycasts
# among the pins `models3d.js` builds. What the constructor needs a browser
# for -- the renderer, the camera controls, the resize observer -- is left out,
# so the scene is made from the class's prototype and given the rest.

import json
import pathlib
import shutil
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
STATIC = REPO / "webui" / "static"

#: Node module hooks: the page's import map, and its root-relative imports.
HOOKS = r"""
let root = null;
export async function initialize(data) { root = data.root; }

const MAP = { "three": "vendor/three.module.js",
              "three/addons/controls/OrbitControls.js": "vendor/OrbitControls.js",
              "/models3d.js": "models3d.js" };

export async function resolve(specifier, context, next) {
  if (!(specifier in MAP)) return next(specifier, context);
  return { url: new URL(MAP[specifier], root).href, shortCircuit: true };
}
"""

#: Two part pins, A and B, behind three header pins, and `steps` of
#: `[event, pointer, place]`. A place is a pin's name, or "bench" for bare
#: bench. An "update" step hands `update()` a model instead: the "same" one as
#: before, or one with "fewer" parts, which rebuilds the scene. `ghosts` is how
#: many loose wires each step left drawn. What each step left: the pin being
#: wired and where its wire's loose end is, the pointers the canvas holds,
#: whether the camera turns, and the pins highlighted. `joined` is every wire
#: the page asked for.
PROBE = r"""
import { register } from "node:module";
import { pathToFileURL } from "node:url";

const [STATIC, HOOKS, STEPS] = process.argv.slice(2);
const root = pathToFileURL(STATIC + "/").href;
register(pathToFileURL(HOOKS).href, { data: { root } });
const THREE = await import(new URL("vendor/three.module.js", root).href);
const { buildHeader, buildPinPost } = await import(new URL("models3d.js", root).href);
const { Scene3D } = await import(new URL("scene3d.js", root).href);

const held = new Set();
const canvas = Object.assign(new EventTarget(), {
  getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600 }),
  setPointerCapture: (id) => held.add(id),
  releasePointerCapture: (id) => held.delete(id),
  hasPointerCapture: (id) => held.has(id),
});
const joined = [];
const scene = Object.assign(Object.create(Scene3D.prototype), {
  canvas, drag: null, selected: null, nextColour: null, colours: new Map(),
  onConnect: async (anchor, pad) => { joined.push([anchor.label, pad.pin]); },
  onNote() {}, controls: { enabled: true },
  camera: new THREE.PerspectiveCamera(45, 800 / 600, 0.5, 800),
  raycaster: new THREE.Raycaster(), pointer: new THREE.Vector2(),
  wires: new THREE.Group(), anchors: [], pads: [], glowing: [],
  world: new THREE.Group(), pinmap: null, topology: "",
  _texture: () => null,  // the board's artwork is fetched over HTTP
});
scene.world.add(scene.wires);

const part = { index: 0, name: "part", drawable: false, inputs: [],
               anchors: [{ label: "A" }, { label: "B" }] };
const same = { board: "uno", width: 100, height: 100, regions: [], parts: [part] };
const models = { same, fewer: { ...same, parts: [] } };
scene._build = () => {};  // the pins below stand for what `same` built
scene.update(same);
delete scene._build;
scene.camera.position.set(0, 60, 0.1);
scene.camera.lookAt(0, 0, 0);
scene.camera.updateMatrixWorld(true);

const places = { bench: new THREE.Vector3(0, 0, 0) };
for (const [label, x] of [["A", -8], ["B", 8]]) {
  const post = buildPinPost();
  post.position.set(x, 0, -10);
  post.updateMatrixWorld(true);
  places[label] = new THREE.Vector3(x, post.userData.tip, -10);
  scene.anchors.push({ partIndex: 0, partName: "part", label, wiredTo: null,
                       mesh: post.userData.grab, tint: post.userData.post,
                       world: places[label] });
}
scene._refresh({ parts: [], regions: [] });  // the page's colour for an unwired pin
const plain = scene.anchors[0].tint.material.color.getHex();
const header = buildHeader([1, 2, 3].map((pin) => ({ pin, label: `P${pin}`, x: pin * 5, y: 10 })),
                           (x, y) => new THREE.Vector3(x, 0, y), 0);
header.updateMatrixWorld(true);
for (const { pad, mesh, world } of header.userData.pins) {
  scene.pads.push({ ...pad, mesh, world });
  places[pad.label] = world;
}
scene._bindPointer();

const after = [], ghosts = [];
for (const [type, pointerId, place] of JSON.parse(STEPS)) {
  if (type === "update") {
    scene.update(models[place]);
  } else {
    const at = places[place].clone().project(scene.camera);
    canvas.dispatchEvent(Object.assign(new Event(type, { cancelable: true }), {
      pointerId, button: 0, clientX: (at.x + 1) * 400, clientY: (1 - at.y) * 300 }));
  }
  ghosts.push(scene.wires.children.filter((w) => w.userData.kind === "ghost").length);
  after.push({
    wiring: scene.drag && scene.drag.anchor.label,
    end: scene.drag && scene.drag.to.toArray(),
    held: [...held], turns: scene.controls.enabled,
    lit: scene.anchors.filter((a) => a.tint.material.color.getHex() !== plain)
                      .map((a) => a.label),
  });
}
console.log(JSON.stringify({ after, ghosts, joined }));
"""

IDLE = {"wiring": None, "end": None, "held": [], "turns": True, "lit": []}


def drive(directory: pathlib.Path, *steps) -> dict:
    """What `PROBE` saw of `steps`; skips without node."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the drag is the page's own JS "
                    "and there is nothing else to run it with")
    hooks = directory / "hooks.mjs"
    probe = directory / "probe.mjs"
    hooks.write_text(HOOKS, encoding="utf-8")
    probe.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(probe), str(STATIC), str(hooks), json.dumps(steps)],
                          capture_output=True, text=True, check=False, timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_a_second_press_does_not_take_over_the_wire(tmp_path):
    """**The first finger's drop joined the second finger's pin** (OH-489):
    the press on B replaced the drag from A, and left A highlighted and the
    second pointer captured. Once the wire has landed, the second finger can
    draw its own."""
    got = drive(tmp_path,
                ("pointerdown", 7, "A"), ("pointerdown", 8, "B"),
                ("pointermove", 7, "P3"), ("pointerup", 7, "P3"),
                ("pointerup", 8, "B"),
                ("pointerdown", 8, "B"), ("pointermove", 8, "P1"),
                ("pointerup", 8, "P1"))
    pressed, second, moved, landed, lifted, own, *_, last = got["after"]
    assert pressed == {**pressed, "wiring": "A", "held": [7], "turns": False,
                       "lit": ["A"]}, got
    assert second == pressed, got
    assert moved == {**pressed, "end": moved["end"]}, got
    assert landed == lifted == last == IDLE, got
    assert (own["wiring"], own["held"], own["lit"]) == ("B", [8], ["B"]), got
    assert got["joined"] == [["A", 3], ["B", 1]], got


def test_only_the_pointer_that_began_a_drag_moves_or_ends_it(tmp_path):
    """Another pointer over the canvas pulled the wire's end to itself, and
    its lift or cancel ended the drag, joining whatever pin it was over."""
    got = drive(tmp_path,
                ("pointerdown", 7, "A"), ("pointermove", 7, "P3"),
                ("pointermove", 8, "P1"), ("pointerup", 8, "P1"),
                ("pointercancel", 8, "P1"),
                ("pointermove", 7, "bench"), ("pointerup", 7, "bench"))
    pressed, moved, *others = got["after"][:5]
    assert moved["end"] != pressed["end"], got
    assert others == [moved] * 3, got
    assert got["after"][-1] == IDLE, got
    assert got["joined"] == [], got


def test_a_cancelled_drag_joins_nothing(tmp_path):
    """**A cancel over a header pin joined the wire to it** (OH-501): the
    browser sends `pointercancel` when it takes a touch away, so nobody let
    go there."""
    got = drive(tmp_path,
                ("pointerdown", 7, "A"), ("pointermove", 7, "P3"),
                ("pointercancel", 7, "P3"))
    assert got["after"][-1] == IDLE, got
    assert got["joined"] == [], got


def test_a_rebuild_ends_the_drag_and_joins_nothing(tmp_path):
    """**A drop after the parts changed joined the pins the rebuild had
    replaced** (OH-508): `update` built the scene again and left the drag
    holding the old pin and the old pad."""
    got = drive(tmp_path,
                ("pointerdown", 7, "A"), ("pointermove", 7, "P3"),
                ("update", 0, "fewer"),
                ("pointerup", 7, "P3"), ("pointermove", 7, "P1"))
    assert got["ghosts"] == [0, 1, 0, 0, 0], got
    assert got["after"][2:] == [IDLE] * 3, got
    assert got["joined"] == [], got


def test_an_update_that_rebuilds_nothing_leaves_the_drag(tmp_path):
    """The page calls `update` on every poll, so a wire has to outlast one."""
    got = drive(tmp_path,
                ("pointerdown", 7, "A"), ("pointermove", 7, "P3"),
                ("update", 0, "same"), ("pointerup", 7, "P3"))
    assert got["after"][2] == got["after"][1], got
    assert got["joined"] == [["A", 3]], got
