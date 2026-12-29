# OpenHardware — the 8086's Load turns Stop on only over a run (OH-660).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# Load hands the panes back to the 8086 and then asks for the state to draw. If
# that state is refused nothing is drawn, so Stop has to be right before it.
# These run the page's own `emulator.js` under node, against a server of a few
# lines, and press its buttons.

import json
import pathlib
import shutil
import subprocess

import pytest

SCRIPT = (pathlib.Path(__file__).resolve().parents[2]
          / "webui" / "static" / "emulator.js")

#: On a page of its own for each case, presses Load and refuses the state after
#: it: with nothing running, over a loaded board, and with Run pressed before
#: the Load is answered. Prints which of Step, Run and Stop are on after it.
PROBE = r"""
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SCRIPT = readFileSync(process.argv[2], "utf-8");

const element = () => {
  const handlers = {};
  return {
    textContent: "", children: [], value: "", dataset: {}, style: {}, handlers,
    classList: { add() {}, toggle() {} },
    addEventListener(name, handler) { handlers[name] = handler; },
    append(...added) { this.children.push(...added); },
    replaceChildren(...added) { this.children = added; } };
};
// Every request is answered at once unless a case holds it, so a few turns of
// the event loop see everything a press sets off through.
const quiet = async () => {
  for (let turn = 0; turn < 20; turn++)
    await new Promise((resolve) => setTimeout(resolve, 1));
};

/** The page, its first sample loaded. `held` maps a route to a promise its
 *  answer waits for, and `refused` names the routes answered with a refusal. */
async function open() {
  const found = {};
  const $ = (id) => (found[id] ??= element());
  const asked = [];
  const held = {};
  const refused = new Set();
  const registers = Object.fromEntries(
    ["ax", "bx", "cx", "dx", "si", "di", "bp", "sp", "cs", "ds", "es", "ss",
     "ip", "flags"].map((name) => [name, 0]));
  const routes = {
    "/api/samples": { samples: [
      { name: "a sample", hex: "40", watch: 512, listing: [] }] },
    "/api/load": {},
    "/api/run": { steps: 20000 },
    "/api/state": { status: "running", steps: 0, detail: "", registers,
                    flags: {}, disassembly: [],
                    memory: { address: 512, bytes: [] } },
    "/api/board/load": { board: "a board", chip: "a chip", core: "a core",
                         format: "bin", bytes: 4, entry: 0, notes: [] },
    "/api/board/state": { board: "a board", chip: "a chip", status: "running",
                          detail: "", retired: 0, flags: [],
                          registers: [{ name: "pc", value: 0, width: 32 }],
                          memory: { at: 0, bytes: [] }, words: [], pins: {},
                          devices: {}, uart: { present: false, note: "" },
                          listing: { present: false, note: "" } },
  };
  vm.runInNewContext(SCRIPT, {
    document: { getElementById: $, createElement: element,
                createDocumentFragment: element, documentElement: element(),
                addEventListener() {} },
    window: { matchMedia: () => ({ matches: false }) },
    requestAnimationFrame: setTimeout,
    FileReader: class {
      readAsDataURL() { this.result = "data:;base64,AAAA"; this.onload(); }
    },
    fetch: async (url) => {
      const route = url.split("?")[0];
      asked.push(route);
      await held[route];
      if (refused.has(route)) return {
        ok: false, status: 400, json: async () => ({ error: "state refused" }) };
      return routes[route]
        ? { ok: true, status: 200, json: async () => routes[route] }
        : { ok: false, status: 404, json: async () => ({}) };
    },
  });
  await quiet();
  return {
    $, held, refused,
    press: async (id) => { $(id).handlers.click(); await quiet(); },
    runs: () => asked.filter((route) => route === "/api/run").length,
    seen: () => ({ on: ["step", "run", "stop"].filter((id) => !$(id).disabled),
                   detail: $("detail").textContent,
                   machine: $("machine").textContent }) };
}

const seen = {};
{
  const page = await open();
  page.refused.add("/api/state");
  await page.press("load");
  seen["nothing running"] = page.seen();
}
{
  const page = await open();
  page.$("board-pick").value = "a board";
  page.$("board-file").files = [{ name: "a.bin" }];
  await page.press("board-load");
  seen["the board"] = page.seen();
  page.refused.add("/api/state");
  await page.press("load");
  seen["over the board"] = page.seen();
}
{
  const page = await open();
  let answerLoad, answerRun;
  page.held["/api/load"] = new Promise((resolve) => { answerLoad = resolve; });
  page.held["/api/run"] = new Promise((resolve) => { answerRun = resolve; });
  await page.press("load");
  await page.press("run");
  page.refused.add("/api/state");
  answerLoad();
  await quiet();
  seen["a run going"] = page.seen();
  page.refused.clear();
  await page.press("stop");
  answerRun();
  await quiet();
  seen["stopped"] = { ...page.seen(), runs: page.runs() };
}
console.log(JSON.stringify(seen));
// A run that Stop did not end would keep node going.
process.exit();
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    """What `PROBE` printed."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the buttons are the page's own JS")
    probe = tmp_path_factory.mktemp("probe") / "probe.mjs"
    probe.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(probe), str(SCRIPT)],
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_a_load_with_nothing_running_leaves_stop_off(seen):
    """Step and Run are on: the program did load."""
    assert seen["nothing running"] == {
        "on": ["step", "run"], "detail": "state refused", "machine": "i8086"}


def test_a_load_over_a_board_leaves_stop_off(seen):
    assert seen["the board"]["machine"] == "a board", seen
    assert seen["the board"]["on"] == [], seen
    assert seen["over the board"] == {
        "on": ["step", "run"], "detail": "state refused", "machine": "i8086"}


def test_a_load_under_a_run_leaves_stop_on_and_it_stops_the_run(seen):
    assert "stop" in seen["a run going"]["on"], seen
    assert seen["a run going"]["detail"] == "state refused", seen
    assert seen["stopped"]["on"] == ["step", "run"], seen
    assert seen["stopped"]["runs"] == 1, seen
