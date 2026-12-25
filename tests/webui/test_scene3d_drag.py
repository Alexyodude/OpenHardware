# OpenHardware — the wires of the 3D wiring view: whose finger draws one, and
# which are still there after a rebuild.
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

#: The page as far as node has it: `scene3d.js`'s modules, and a `scene` on a
#: canvas that is an `EventTarget`.
PAGE = r"""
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
"""

#: Two part pins, A and B, behind three header pins, and `steps` of
#: `[event, pointer, place]`. A place is a pin's name, or "bench" for bare
#: bench. An "update" step hands `update()` a model instead: the "same" one as
#: before, one with A "wired" to P1, or one with "fewer" parts, which rebuilds
#: the scene. A "swatch" step picks the colour in its place. `ghosts` is how
#: many loose wires each step left drawn and `colours` the colour of each
#: finished one. What each step left: the pin being
#: wired and where its wire's loose end is, the pointers the canvas holds,
#: whether the camera turns, and the pins highlighted. `joined` is every wire
#: the page asked for.
PROBE = PAGE + r"""
const part = { index: 0, name: "part", drawable: false, inputs: [],
               anchors: [{ label: "A" }, { label: "B" }] };
const same = { board: "uno", width: 100, height: 100, regions: [], parts: [part] };
const wired = { ...same, parts: [{ ...part, anchors: [{ label: "A", wired_to: 1 },
                                                    { label: "B" }] }] };
const models = { same, wired, fewer: { ...same, parts: [] } };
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

const after = [], ghosts = [], colours = [];
for (const [type, pointerId, place] of JSON.parse(STEPS)) {
  if (type === "update") {
    scene.update(models[place]);
  } else if (type === "swatch") {
    scene.setWireColour(place);
  } else {
    const at = places[place].clone().project(scene.camera);
    canvas.dispatchEvent(Object.assign(new Event(type, { cancelable: true }), {
      pointerId, button: 0, clientX: (at.x + 1) * 400, clientY: (1 - at.y) * 300 }));
  }
  ghosts.push(scene.wires.children.filter((w) => w.userData.kind === "ghost").length);
  colours.push(scene.wires.children.filter((w) => w.userData.kind === "wire")
                                   .map((w) => w.material.color.getHex()));
  after.push({
    wiring: scene.drag && scene.drag.anchor.label,
    end: scene.drag && scene.drag.to.toArray(),
    held: [...held], turns: scene.controls.enabled,
    lit: scene.anchors.filter((a) => a.tint.material.color.getHex() !== plain)
                      .map((a) => a.label),
  });
}
console.log(JSON.stringify({ after, ghosts, colours, joined }));
"""

#: The scene's own `_build`, on a board with one header pin and parts that are
#: each wired to it: what it holds after the first `update`, after one that adds
#: a part while a wire is selected and a colour then picked, and after one that
#: removes both.
BUILD = PAGE + r"""
THREE.TextureLoader.prototype.load = () => new THREE.Texture();  // a part's artwork
const part = (index) => ({ index, name: "LEDs", drawable: true, width: 40, height: 20,
                           inputs: [], anchors: [{ label: "A", x: 5, y: 5, wired_to: 3 }] });
const model = (...parts) => ({ board: "uno", width: 100, height: 100, regions: [], parts });
const seen = () => ({ pins: scene.anchors.length,
                      wires: scene.wires.children.map((w) => w.material.color.getHex()) });
scene.setPinMap({ pads: [{ pin: 3, label: "P3", x: 15, y: 10 }] });
scene.update(model(part(0)));
const built = seen();
scene.selected = scene.anchors[0];  // what a press on its wire does
scene.update(model(part(0), part(1)));
scene.setWireColour(0x123456);
const added = seen();
scene.update(model());
console.log(JSON.stringify({ built, added, emptied: seen() }));
"""

IDLE = {"wiring": None, "end": None, "held": [], "turns": True, "lit": []}


def drive(directory: pathlib.Path, *steps) -> dict:
    """What `PROBE` saw of `steps`; skips without node."""
    return run(directory, PROBE, json.dumps(steps))


def run(directory: pathlib.Path, script: str, *args: str) -> dict:
    """What `script` printed, run under node; skips without it."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the wires are the page's own JS "
                    "and there is nothing else to run it with")
    hooks = directory / "hooks.mjs"
    probe = directory / "probe.mjs"
    hooks.write_text(HOOKS, encoding="utf-8")
    probe.write_text(script, encoding="utf-8")
    done = subprocess.run([node, str(probe), str(STATIC), str(hooks), *args],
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


def test_a_rebuild_draws_the_wires_of_the_new_pins(tmp_path):
    """**The view opened with no wires, and a removed part's jumper stayed**
    (OH-519): `_build` made each pin already wired, so nothing drew. A colour
    picked after the rebuild also recoloured the pin selected before it."""
    got = run(tmp_path, BUILD)
    assert (got["built"]["pins"], len(got["built"]["wires"])) == (1, 1), got
    assert (got["added"]["pins"], len(got["added"]["wires"])) == (2, 2), got
    assert 0x123456 not in got["added"]["wires"], got
    assert got["emptied"] == {"pins": 0, "wires": []}, got


#: `_build` again, with a swatch picked while one of two pins is wired: the
#: other is wired next, a part is added already wired, which rebuilds, and the
#: first is moved to another header pin. Then the first is unwired, another
#: swatch picked, and it is wired again in the update that adds a third part,
#: then unwired in the update that removes it. Each step is the colour of each
#: wire, in pin order.
SWATCH = PAGE + r"""
THREE.TextureLoader.prototype.load = () => new THREE.Texture();  // a part's artwork
const part = (index, a, b) => ({ index, name: "LEDs", drawable: true, width: 40, height: 20,
                                 inputs: [], anchors: [{ label: "A", x: 5, y: 5, wired_to: a },
                                                       { label: "B", x: 9, y: 5, wired_to: b }] });
const model = (...parts) => ({ board: "uno", width: 100, height: 100, regions: [], parts });
const seen = () => scene.wires.children.map((w) => w.material.color.getHex());
scene.setPinMap({ pads: [1, 3].map((pin) => ({ pin, label: `P${pin}`, x: pin * 5, y: 10 })) });
scene.update(model(part(0, 3, 0)));
const before = seen();
scene.setWireColour(0x123456);
scene.update(model(part(0, 3, 1)));
const made = seen();
scene.update(model(part(0, 3, 1), part(1, 3, 0)));
const rebuilt = seen();
scene.update(model(part(0, 1, 1), part(1, 3, 0)));
const moved = seen();
scene.update(model(part(0, 0, 1), part(1, 3, 0)));
scene.setWireColour(0x654321);
scene.update(model(part(0, 3, 1), part(1, 3, 0), part(2, 0, 0)));
const again = seen();
scene.update(model(part(0, 0, 1), part(1, 3, 0)));
console.log(JSON.stringify({ before, made, rebuilt, moved, again, unwired: seen() }));
"""


def test_a_wire_made_after_a_swatch_is_picked_takes_its_colour(tmp_path):
    """**Only the loose wire of a drag took the picked colour** (OH-539): on
    release it was drawn in the next of the jumper colours. A wire that was
    there before the pick keeps its own until it is moved."""
    got = run(tmp_path, SWATCH)
    (was,) = got["before"]
    assert was != 0x123456, got
    assert got["made"] == [was, 0x123456], got
    assert got["rebuilt"] == [was, 0x123456, 0x123456], got
    assert got["moved"] == [0x123456] * 3, got


def test_a_wire_made_again_as_the_scene_is_rebuilt_takes_the_picked_colour(tmp_path):
    """**It came back in the colour it had before** (OH-559): the rebuild took
    each pin's wiring from the new model, so no change was seen."""
    got = run(tmp_path, SWATCH)
    assert got["again"] == [0x654321, 0x123456, 0x123456], got
    assert got["unwired"] == [0x123456] * 2, got


def test_a_wire_dropped_back_on_its_own_pin_takes_the_picked_colour(tmp_path):
    """The session reports no change then, and the wire went back to its old
    colour on release (OH-539)."""
    got = drive(tmp_path,
                ("update", 0, "wired"), ("swatch", 0, 0x123456),
                ("pointerdown", 7, "A"), ("pointermove", 7, "P1"),
                ("pointerup", 7, "P1"))
    assert got["colours"][1] != [0x123456], got
    assert got["colours"][-1] == [0x123456], got


#: One wired pin and the loose wire of a drag, then the redraw that replaces
#: both: how many geometries and materials they had, how many of those were
#: disposed, and how many of the new wire's were.
DISPOSE = PAGE + r"""
THREE.TextureLoader.prototype.load = () => new THREE.Texture();  // a part's artwork
const part = { index: 0, name: "LEDs", drawable: true, width: 40, height: 20,
               inputs: [], anchors: [{ label: "A", x: 5, y: 5, wired_to: 3 }] };
const inUse = () => {
  const found = new Set();
  for (const wire of scene.wires.children) {
    wire.traverse((mesh) => found.add(mesh.geometry).add(mesh.material));
  }
  return [...found];
};
scene.setPinMap({ pads: [{ pin: 3, label: "P3", x: 15, y: 10 }] });
scene.update({ board: "uno", width: 100, height: 100, regions: [], parts: [part] });
scene._drawWires({ from: new THREE.Vector3(), to: new THREE.Vector3(5, 0, 5) });
const old = inUse(), gone = new Set();
for (const thing of old) thing.addEventListener("dispose", () => gone.add(thing));
scene._drawWires();
console.log(JSON.stringify({ made: old.length, gone: gone.size,
                             kept: inUse().filter((thing) => gone.has(thing)).length }));
"""


def test_a_redraw_disposes_the_wires_it_removes(tmp_path):
    """three.js keeps a geometry's buffers until `dispose` is called, and a
    drag redraws on every move (OH-540). A wire and the loose one each have a
    tube, the sphere of its two boots, and a material."""
    assert run(tmp_path, DISPOSE) == {"made": 6, "gone": 6, "kept": 0}


#: A board with a region, a header pin and two parts, one modelled and one a
#: textured slab, then an `update` that removes the textured one: what the first
#: build held, wires aside, how much of it the rebuild disposed, and how much of
#: what the scene holds afterwards it disposed too.
REBUILD = PAGE + r"""
THREE.TextureLoader.prototype.load = () => new THREE.Texture();  // a part's artwork
scene._texture = () => new THREE.Texture();  // the board's
const part = (index, name) => ({ index, name, drawable: true, width: 40, height: 20,
                                 inputs: [], anchors: [{ label: "A", x: 5, y: 5 }] });
const model = (...parts) => ({
  board: "uno", width: 100, height: 100, parts,
  regions: [{ id: "O_IC_1", left: 10, right: 30, top: 10, bottom: 30 }],
});
const inUse = () => {
  const found = new Set();
  for (const child of scene.world.children) {
    if (child === scene.wires) continue;
    child.traverse((mesh) => {
      if (mesh.geometry) found.add(mesh.geometry);
      for (const material of [mesh.material ?? []].flat()) {
        found.add(material);
        if (material.map) found.add(material.map);
      }
    });
  }
  return [...found];
};
scene.setPinMap({ pads: [{ pin: 3, label: "P3", x: 15, y: 10 }] });
scene.update(model(part(0, "LEDs"), part(1, "no such part")));
const old = inUse(), gone = new Set();
for (const thing of old) thing.addEventListener("dispose", () => gone.add(thing));
const count = (things, kind) => things.filter((thing) => thing[kind]).length;
scene.update(model(part(0, "LEDs")));
const now = inUse();
console.log(JSON.stringify({
  textures: count(old, "isTexture"), left: old.filter((thing) => !gone.has(thing)).length,
  now: now.length, kept: now.filter((thing) => gone.has(thing)).length,
}));
"""


def test_a_rebuild_disposes_what_it_removes(tmp_path):
    """**The board and parts a rebuild replaced kept their GPU buffers**
    (OH-554): `_build` removed them and disposed none of their geometries,
    materials or textures."""
    got = run(tmp_path, REBUILD)
    assert got["textures"] == 3, got  # the board's artwork and each part's
    assert got["now"] > 0, got
    assert (got["left"], got["kept"]) == (0, 0), got
