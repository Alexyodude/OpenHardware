# SPDX-License-Identifier: MIT
"""The camera's controls keep count of their pointers (OH-490).

`vendor/OrbitControls.js` is three.js's, with changes of ours: the bench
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
  // A zoom drag reads y and a turn reads x, so one number moves both.
  const event = (pointerId, pointerType, x, button = 0) => ({
    pointerId, pointerType, button, pageX: x, pageY: 200 + x,
    clientX: x, clientY: 200 + x, preventDefault() {},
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

// A mouse turns the board (left button), zooms it (middle), or pans (right,
// where panning is on, as in the 3D scene).
for (const [name, button] of [["turn", 0], ["zoom", 1], ["pan", 2]]) {
  {  // The mouse holds the board, a finger draws a wire, the mouse moves (OH-502).
    const { controls, travel, down, move, up } = bench();
    controls.enablePan = button === 2;
    down(1, "mouse", 100, button);
    const step = travel(() => move(1, "mouse", 101));
    controls.enabled = false;
    down(2, "touch", 400);
    const whileDrawing = travel(() => move(1, "mouse", 201));
    controls.enabled = true;
    up(2, "touch", 400);
    const after = travel(() => move(1, "mouse", 202));
    up(1, "mouse", 202);
    seen[name + "MouseDrawn"] = { step, whileDrawing, after };
  }
  {  // A finger is down, a mouse is pressed, the finger moves and lifts.
    const { controls, travel, down, move, up } = bench();
    controls.enablePan = button === 2;
    down(1, "touch", 100);
    down(2, "mouse", 400, button);
    const finger = travel(() => move(1, "touch", 150));
    up(1, "touch", 150);
    const mouse = travel(() => move(2, "mouse", 401));
    up(2, "mouse", 401);
    seen[name + "FingerFirst"] = { finger, mouse };
  }
}

{  // Two fingers zoom the board, a third draws a wire, both move (OH-502). The
   // bench does not pan, so two fingers only zoom, by how far apart they are.
  const { controls, travel, down, move, up } = bench();
  down(1, "touch", 100);
  down(2, "touch", 200);
  const step = travel(() => move(1, "touch", 101));
  controls.enabled = false;
  down(3, "touch", 600);
  const whileDrawing = travel(() => { move(1, "touch", 150); move(2, "touch", 300); });
  controls.enabled = true;
  const onLift = travel(() => up(3, "touch", 600));
  const after = travel(() => move(1, "touch", 151));
  seen.twoFingersDrawn = { step, whileDrawing, onLift, after };
}

{  // A mouse clicks among three fingers, then presses the button that would pan.
  const { travel, down, move, up } = bench();
  down(1, "touch", 100);
  down(2, "touch", 200);
  down(3, "touch", 300);
  down(4, "mouse", 400);
  up(4, "mouse", 400);
  move(1, "touch", 101);
  down(4, "mouse", 500, 2);
  seen.clickAmongFingers = travel(() => move(4, "mouse", 600));
}

{  // A finger is down, the right button is pressed where panning is off, and the
   // finger moves; then the button lifts (OH-513).
  const { travel, down, move, up } = bench();
  down(1, "touch", 100);
  const step = travel(() => move(1, "touch", 101));
  down(2, "mouse", 400, 2);
  const before = errors.length;
  const held = travel(() => move(1, "touch", 150));
  up(2, "mouse", 400);
  const after = travel(() => move(1, "touch", 151));
  seen.rightPressOverFinger = { step, held, after, thrown: errors.slice(before) };
}

{  // A finger is down, a mouse is pressed, and a second finger lands (OH-513).
  const { travel, down, move, up } = bench();
  down(1, "touch", 100);
  down(2, "mouse", 400);
  down(3, "touch", 600);
  const mouse = travel(() => move(2, "mouse", 401));
  const second = travel(() => move(3, "touch", 650));
  up(2, "mouse", 401);
  const first = travel(() => move(1, "touch", 101));
  seen.secondFingerAfterMouse = { mouse, second, first };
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


def test_a_held_mouse_does_not_jump_after_a_finger_draws_a_wire(seen):
    """**The next pixel took the camera 80 units** (OH-502): the mouse's start
    point stayed where it was when the controls were switched off."""
    for name in ("turnMouseDrawn", "zoomMouseDrawn", "panMouseDrawn"):
        got = seen[name]
        assert got["step"] > 0 and got["whileDrawing"] == 0, (name, got)
        assert got["after"] == pytest.approx(got["step"], rel=0.01), (name, got)


def test_two_fingers_do_not_jump_after_a_third_draws_a_wire(seen):
    """With two pointers left, the lift started no gesture again (OH-502), so
    the next pixel zoomed by all the fingers had moved apart meanwhile."""
    got = seen["twoFingersDrawn"]
    assert got["step"] > 0 and got["whileDrawing"] == 0, got
    assert got["onLift"] == pytest.approx(0, abs=1e-9), got
    assert 0 < got["after"] < 2 * got["step"], got


def test_a_moving_finger_does_not_stop_a_mouse_pressed_after_it(seen):
    """The finger's move set the state the mouse had made to none (OH-502)."""
    for name in ("turnFingerFirst", "zoomFingerFirst", "panFingerFirst"):
        got = seen[name]
        assert got["finger"] == 0, (name, got)
        assert got["mouse"] > 0, (name, got)


def test_a_mouse_lifted_among_fingers_takes_its_drag_with_it(seen):
    """Nothing else ends it with three fingers down, so a button that starts no
    drag turned the board from where the last one stopped (OH-502)."""
    assert seen["clickAmongFingers"] == 0


def test_a_right_press_over_a_finger_throws_nothing(seen):
    """Panning is off, so the press started no drag and left the finger's state,
    and the finger's next move read the mouse's place (OH-513)."""
    got = seen["rightPressOverFinger"]
    assert got["thrown"] == [], got
    assert got["held"] == 0, got
    # The finger has the board again once the button lifts.
    assert got["after"] == pytest.approx(got["step"], rel=0.01), got


def test_a_second_finger_does_not_take_the_board_from_a_mouse_pressed_after_the_first(seen):
    """Only the first pointer was asked for its place, so the second finger
    joined, and three pointers have no gesture (OH-513)."""
    got = seen["secondFingerAfterMouse"]
    assert got["mouse"] > 0, got
    assert got["second"] == 0, got
    assert got["first"] > 0, got
