# SPDX-License-Identifier: MIT
"""The camera's controls keep count of their pointers (OH-490).

`vendor/OrbitControls.js` is three.js's, with a change of ours: the bench
switches it off while a wire is drawn, and a mouse and a finger can be down at
once. This drives the vendored file under node with a stand-in for the canvas.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

VENDOR = Path(__file__).resolve().parents[2] / "webui" / "static" / "vendor"

HARNESS = r"""
import { register } from "node:module";
const vendor = new URL(process.argv[2]).href;
register("data:text/javascript," + encodeURIComponent(`
  export async function resolve(specifier, context, next) {
    return specifier === "three"
      ? { url: "${vendor}three.module.js", shortCircuit: true, format: "module" }
      : next(specifier, context);
  }
  export async function load(url, context, next) {
    return url.startsWith("${vendor}")
      ? next(url, { ...context, format: "module" }) : next(url, context);
  }`));
const THREE = await import(vendor + "three.module.js");
const { OrbitControls } = await import(vendor + "OrbitControls.js");

const errors = [];
function target() {
  const listeners = {};
  return {
    addEventListener(type, f) { (listeners[type] ||= new Set()).add(f); },
    removeEventListener(type, f) { listeners[type]?.delete(f); },
    // As a browser does it: a listener that throws is reported, and no more.
    fire(type, event) {
      for (const f of [...(listeners[type] || [])]) {
        try { f(event); } catch (error) { errors.push(`${type}: ${error.message}`); }
      }
    },
  };
}

/** A fresh pair of controls, and the events the page would send them. */
function bench() {
  const document = target();
  const canvas = Object.assign(target(), {
    style: {}, ownerDocument: document, clientWidth: 800, clientHeight: 600,
    getRootNode: () => document,
    setPointerCapture() {}, releasePointerCapture() {},
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600 }),
  });
  const camera = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 500);
  camera.position.set(0, 60, 80);
  const controls = new OrbitControls(camera, canvas);
  controls.enablePan = false;   // as the bench has it
  const event = (pointerId, pointerType, x) => ({
    pointerId, pointerType, button: 0, pageX: x, pageY: 300,
    clientX: x, clientY: 300, preventDefault() {},
  });
  /** How far the camera goes while `act` runs. */
  const travel = (act) => {
    const before = camera.position.clone();
    act();
    return camera.position.distanceTo(before);
  };
  return {
    controls, travel,
    down: (...of) => canvas.fire("pointerdown", event(...of)),
    move: (...of) => document.fire("pointermove", event(...of)),
    up: (...of) => document.fire("pointerup", event(...of)),
  };
}

const seen = {};

{  // One finger turns the board while another draws a wire.
  const { controls, travel, down, move, up } = bench();
  down(1, "touch", 100);
  seen.step = travel(() => move(1, "touch", 101));
  controls.enabled = false;     // the bench takes the second finger for a wire
  seen.whileDrawing = travel(() => move(1, "touch", 201));
  controls.enabled = true;      // and lets go of the camera when it lifts
  seen.onLift = travel(() => up(2, "touch", 500));
  seen.afterLift = travel(() => move(1, "touch", 202));
  up(1, "touch", 202);
}

{  // A mouse holds the board, and a finger touches the screen and lifts.
  const { travel, down, move, up } = bench();
  down(1, "mouse", 100);
  seen.mouseStep = travel(() => move(1, "mouse", 101));
  down(2, "touch", 400);
  seen.fingerMoves = travel(() => move(2, "touch", 450));
  up(2, "touch", 450);
  seen.mouseAfterFinger = travel(() => move(1, "mouse", 102));
  up(1, "mouse", 102);
}

{  // A finger holds the board, and a mouse is pressed; the finger lifts first.
  const { travel, down, move, up } = bench();
  down(1, "touch", 100);
  down(2, "mouse", 400);
  up(1, "touch", 100);
  seen.mouseTurns = travel(() => move(2, "mouse", 401));
  up(2, "mouse", 401);
}

console.log(JSON.stringify({ ...seen, errors }));
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not on PATH")
    harness = tmp_path_factory.mktemp("orbit") / "harness.mjs"
    harness.write_text(HARNESS, encoding="utf-8")
    run = subprocess.run([node, str(harness), VENDOR.as_uri() + "/"],
                         capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_the_board_stays_where_it_is_when_the_drawing_finger_lifts(seen):
    assert seen["step"] > 0
    assert seen["whileDrawing"] == 0
    assert seen["onLift"] == pytest.approx(0, abs=1e-9)
    # One pixel of the turning finger is one pixel's turn, as it was before.
    assert seen["afterLift"] == pytest.approx(seen["step"], rel=0.01)


def test_a_mouse_and_a_finger_together_throw_nothing(seen):
    assert seen["errors"] == []


def test_a_finger_does_not_take_the_board_from_a_held_mouse(seen):
    assert seen["fingerMoves"] == 0
    assert seen["mouseAfterFinger"] == pytest.approx(seen["mouseStep"], rel=0.01)
    assert seen["mouseTurns"] > 0
