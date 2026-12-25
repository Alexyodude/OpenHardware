# OpenHardware — the 8086's Reset and Load mark no register as moved (OH-654).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# A register is marked when it differs from the snapshot the page kept before
# it. Reset and Load put the machine back to a start no instruction moved it
# to, so each must forget that snapshot first. These run the page's own
# `emulator.js` under node, against a server of a few lines, and press its
# buttons.

import json
import pathlib
import shutil
import subprocess

import pytest

SCRIPT = (pathlib.Path(__file__).resolve().parents[2]
          / "webui" / "static" / "emulator.js")

#: Presses Step twice and then the button named, and prints the registers
#: marked as moved before the press and after it. Twice, because the snapshot
#: a Step keeps is the one from before it: after a single Step it equals the
#: start, and the press would mark nothing either way.
PROBE = r"""
import { readFileSync } from "node:fs";
import vm from "node:vm";

const [SCRIPT, BUTTON] = process.argv.slice(2);

const element = () => {
  const handlers = {};
  const classes = [];
  return {
    textContent: "", children: [], value: "", dataset: {}, handlers, classes,
    classList: { add: (name) => classes.push(name) },
    addEventListener(name, handler) { handlers[name] = handler; },
    append(...added) { this.children.push(...added); },
    replaceChildren(...added) { this.children = added; } };
};
const found = {};
const $ = (id) => (found[id] ??= element());

const start = () => Object.fromEntries(
  ["ax", "bx", "cx", "dx", "si", "di", "bp", "sp", "cs", "ds", "es", "ss",
   "ip", "flags"].map((name) => [name, 0]));
let registers = start();
const routes = {
  "/api/samples": () => ({ samples: [
    { name: "a sample", hex: "40", watch: 512, listing: [] }] }),
  "/api/load": () => { registers = start(); return {}; },
  "/api/reset": () => { registers = start(); return {}; },
  "/api/step": () => { registers.ax += 1; registers.ip += 1; return {}; },
  "/api/state": () => ({ status: "running", steps: 0, detail: "",
    registers: { ...registers }, flags: {}, disassembly: [],
    memory: { address: 512, bytes: [] } }),
};

vm.runInNewContext(readFileSync(SCRIPT, "utf-8"), {
  document: { getElementById: $, createElement: element,
              createDocumentFragment: element, documentElement: element(),
              addEventListener() {} },
  window: { matchMedia: () => ({ matches: false }) },
  fetch: async (url) => {
    const route = routes[url.split("?")[0]];
    return route
      ? { ok: true, status: 200, json: async () => route() }
      : { ok: false, status: 404, json: async () => ({}) };
  },
});

const marked = () => $("registers").children
  .filter((cell) => cell.classes.includes("moved"))
  .map((cell) => cell.children[0].textContent);

// The page loads its first sample on its own.
await new Promise((resolve) => setImmediate(resolve));
await $("step").handlers.click();
await $("step").handlers.click();
const before = marked();
await $(BUTTON).handlers.click();
console.log(JSON.stringify({ before, after: marked() }));
"""


def press_after_two_steps(tmp_path, button: str) -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the marks are the page's own JS")
    probe = tmp_path / "probe.mjs"
    probe.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(probe), str(SCRIPT), button],
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_reset_marks_no_register_as_moved(tmp_path):
    seen = press_after_two_steps(tmp_path, "reset")
    assert seen == {"before": ["ax", "ip"], "after": []}


def test_a_load_marks_no_register_as_moved(tmp_path):
    seen = press_after_two_steps(tmp_path, "load")
    assert seen == {"before": ["ax", "ip"], "after": []}
