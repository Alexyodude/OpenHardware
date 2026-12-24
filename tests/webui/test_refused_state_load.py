# OpenHardware — a load whose state fetch is refused still states the bench (OH-503).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# The watch box can name an address the server refuses, and the load before it
# has already replaced the session. These run the page's own `emulator.js`,
# `board3d-panel.js` and `board3d.js` together under node and press its buttons.

import json
import shutil
import subprocess

import pytest

from tests.webui.test_bench_board_change import HOOKS, STATIC

BOARD = "Adafruit Feather ESP32-C6"

#: Each button that loads a board: its id, the route it posts to, the element
#: its errors are shown in, and what that reads once a load has worked.
LOADS = [["board-load", "/api/board/load", "board-error", ""],
         ["artefact-load", "/api/board/load-artefact", "board-error", ""],
         ["sketch-build", "/api/board/compile", "sketch-report",
          f"4 bytes on {BOARD}, entered at 0x00000000. Press Run."]]

#: For each of `LOADS`, on a page of its own: draw the board, load it with a
#: state the server answers, load it again with one it refuses, then have the
#: load itself refused. Prints, after each, the drives posted so far as
#: `[board, session]` and the text of the error element.
PROBE = r"""
import { register } from "node:module";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
import path from "node:path";
import vm from "node:vm";

const [STATIC, HOOKS, CASE] = process.argv.slice(2);
register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
const { board, pins, button, route, says } = JSON.parse(readFileSync(CASE, "utf-8"));

const paint = () => new Proxy({}, {
  get: (_, name) => name === "measureText" ? () => ({ width: 0 }) : () => {},
  set: () => true });
const element = () => {
  const handlers = {};
  return {
    textContent: "", hidden: false, value: "", dataset: {}, style: {},
    classList: { toggle() {} }, handlers,
    addEventListener(name, handler) { handlers[name] = handler; },
    append() {}, replaceChildren() {}, scrollIntoView() {}, getContext: paint };
};
const found = {};
const $ = (id) => (found[id] ??= element());
globalThis.document = {
  getElementById: $, createElement: element, body: element(),
  documentElement: element(), addEventListener() {} };
globalThis.window = { addEventListener() {}, matchMedia: () => ({ matches: false }) };

let session = 0;
let refuseLoad = false;
const posted = [];
const image = { board, chip: "c6", core: "rv32", format: "bin", bytes: 4,
                entry: 0, notes: [] };
const state = { board, chip: "c6", status: "running", detail: "", retired: 0,
                registers: [{ name: "pc", value: 0, width: 32 }], flags: [],
                memory: { at: 0, bytes: [] }, words: [], pins: { A0: "input" },
                devices: {}, uart: { present: false, note: "" },
                listing: { present: false, note: "" } };
const says200 = (body) => ({ ok: true, status: 200, json: async () => structuredClone(body) });
const says400 = (error) => ({ ok: false, status: 400, json: async () => ({ error }) });
globalThis.fetch = async (url, options = {}) => {
  if (url === "/models/index.json") return says200({ boards: {} });
  if (url === "/api/board/drive") {
    posted.push([JSON.parse(options.body).board, session]);
    return says200({});
  }
  if (url === route) {
    if (refuseLoad) return says400("load refused");
    session += 1;
    return says200(url.endsWith("compile") ? { ok: true, bytes: 4, board: image } : image);
  }
  if (url === "/api/board/state") return says200(state);
  if (url.startsWith("/api/board/state?words=")) return says400("words refused");
  if (url.startsWith("/api/board/pins?")) return says200(pins);
  return says400("unrouted " + url);
};

const load = (name) => import(pathToFileURL(path.join(STATIC, name)).href);
const THREE = await load("vendor/three.module.js");
const { view, settled } = (await load("board3d.js")).__probe;
view.renderer = { capabilities: { getMaxAnisotropy: () => 1 } };
view.scene = new THREE.Scene();
view.camera = new THREE.PerspectiveCamera();
view.controls = { target: new THREE.Vector3(), update() {} };
view.bench = new THREE.Group();
view.scene.add(view.bench);
const grey = new THREE.Color(0.5, 0.5, 0.5);
view.palette = { surface: grey, line: grey, halt: grey, ground: grey,
                 states: { unknown: grey, high: grey, low: grey, input: grey } };
await load("board3d-panel.js");
vm.runInNewContext(readFileSync(path.join(STATIC, "emulator.js"), "utf-8"), {
  document, window, fetch, console, setTimeout,
  FileReader: class {
    readAsDataURL() { this.result = "data:;base64,AAAA"; this.onload(); }
  },
  localStorage: { getItem: () => null } });

/** Every request here is answered at once, so a few turns of the event loop
 *  see everything a press sets off through, the table's rebuild included. */
const quiet = async () => {
  for (let turn = 0; turn < 20; turn++) {
    await new Promise((resolve) => setTimeout(resolve, 2));
    await settled();
  }
};
await quiet();
$("board-pick").value = board;
$("board-file").files = [{ name: "a.bin" }];
$("artefact-pick").value = "build/a.bin";

const after = {};
const press = async (name) => {
  await $(button).handlers.click();
  await quiet();
  after[name] = { posted: structuredClone(posted), says: $(says).textContent };
};
await press("answered");
$("board-watch").value = "0x1";
await press("refused");
refuseLoad = true;
await press("unloaded");
console.log(JSON.stringify(after));
"""


def test_a_reload_with_a_refused_state_states_the_bench_to_the_new_session(tmp_path):
    """Before OH-503 the refused state fetch threw past `reload()`, so the
    second session was never told what the bench drives. One page per button,
    since each has its own copy of the lines that draw a loaded board."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the page is JavaScript and needs one to run")
    from webui import api
    pins = api.pad_view(BOARD, api.description_for(BOARD), {"A0": "input"})
    hooks, script, case = (tmp_path / name
                           for name in ("hooks.mjs", "probe.mjs", "case.json"))
    hooks.write_text(HOOKS, encoding="utf-8")
    script.write_text(PROBE, encoding="utf-8")
    seen = {}
    for button, route, says, _ in LOADS:
        case.write_text(json.dumps({"board": BOARD, "pins": pins, "button": button,
                                    "route": route, "says": says}), encoding="utf-8")
        done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(case)],
                              capture_output=True, text=True, check=False, timeout=120)
        assert done.returncode == 0, f"{button}: {done.stderr}"
        seen[button] = json.loads(done.stdout.strip().splitlines()[-1])
    first, second = [BOARD, 1], [BOARD, 2]
    for button, _, _, worked in LOADS:
        after = seen[button]
        assert after["answered"] == {"posted": [first], "says": worked}, (button, seen)
        assert after["refused"] == {"posted": [first, second],
                                    "says": "words refused"}, (button, seen)
        # A load the server refuses leaves the session it had, already told.
        assert after["unloaded"] == {"posted": [first, second],
                                     "says": "load refused"}, (button, seen)
