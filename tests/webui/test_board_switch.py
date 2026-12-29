# OpenHardware — Run is for the board the picker names (OH-620).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# Until OH-620, building for one board and then picking another left Run on,
# and it ran the first board's program. These run the page's own `emulator.js`
# and `clock.js` under node, with a server that answers a run or a build only
# when the test says so.

import json
import re
import shutil
import subprocess

import pytest

from tests.webui.test_bench_board_change import NEW, OLD, STATIC

#: Each case has a page of its own. `pick` chooses a board as a person does,
#: `press` clicks a button, `answer` answers the oldest held request, `lose` fails
#: it, and `see` records the two buttons, the report and error lines, and the
#: requests that loaded or ran something so far.
PROBE = r"""
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";
import vm from "node:vm";

const [STATIC, OLD, NEW] = process.argv.slice(2);
const { Clock } = await import(pathToFileURL(path.join(STATIC, "clock.js")).href);
const source = readFileSync(path.join(STATIC, "emulator.js"), "utf-8");
const quiet = async () => {
  for (let turn = 0; turn < 10; turn++) await new Promise((done) => setTimeout(done, 1));
};

async function page() {
  const element = () => {
    const handlers = {};
    return { textContent: "", value: "", title: "", hidden: false, disabled: false,
             dataset: {}, style: {}, classList: { add() {}, toggle() {} }, handlers,
             addEventListener(name, handler) { handlers[name] = handler; },
             setAttribute() {}, append() {}, replaceChildren() {} };
  };
  const found = {};
  const $ = (id) => (found[id] ??= element());
  // As emulator.html ships them.
  $("board-go").disabled = $("board-step").disabled = true;
  const document = { getElementById: $, createElement: element, body: element(),
                     createDocumentFragment: element, documentElement: element(),
                     addEventListener() {} };
  const asked = [];
  const held = [];
  let board = null;
  let hold = false;
  const answers = {
    "/api/board/compile": () => ({ ok: true, bytes: 4, board: {
      board, chip: "c", core: "k", format: "bin", bytes: 4, entry: 0, notes: [] } }),
    "/api/board/run": () => ({ steps: 1, status: "running", detail: "" }),
    "/api/board/state": () => ({
      board, chip: "c", status: "running", detail: "", retired: 0, flags: [],
      registers: [{ name: "pc", value: 0, width: 32 }], words: [], pins: {}, devices: {},
      memory: { at: 0, bytes: [] }, uart: { present: false, note: "" },
      listing: { present: false, note: "" } }),
    "/api/board/artefacts": () => ({ enabled: true, roots: ["r"], artefacts: [
      { path: "a.bin", name: "a.bin", target: "t", role: "app", bytes: 4, needs_base: true }] }),
  };
  const fetch = async (url, options = {}) => {
    if (url.endsWith("load-artefact")) throw new Error("no answer");
    if (!(url in answers)) {
      return { ok: false, status: 400, json: async () => ({ error: "unrouted " + url }) };
    }
    if (url.endsWith("compile") || url.endsWith("run")) {
      asked.push(url.split("/").pop());
      if (hold) await new Promise((answer, fail) => held.push({ answer, fail }));
    }
    if (url.endsWith("compile")) board = JSON.parse(options.body).board;
    const body = answers[url]();
    return { ok: true, status: 200, json: async () => body };
  };
  vm.runInNewContext(source, {
    document, fetch, console, setTimeout, performance,
    window: { BoardClock: { Clock }, matchMedia: () => ({ matches: false }) },
    localStorage: { getItem: () => null, setItem() {} } });
  await quiet();
  return {
    $, hold: (on) => { hold = on; },
    pick: async (name) => {
      $("board-pick").value = name;
      $("board-pick").handlers.change();
      await quiet();
    },
    press: async (id) => { $(id).handlers.click(); await quiet(); },
    answer: async () => { held.shift().answer(); await quiet(); },
    lose: async () => { held.shift().fail(new Error("server gone")); await quiet(); },
    see: () => ({ go: !$("board-go").disabled, step: !$("board-step").disabled,
                  label: $("board-go").textContent, held: held.length,
                  report: $("board-report").textContent,
                  error: $("board-error").textContent, asked: [...asked] }),
  };
}

const seen = {};
{
  const tab = await page();
  await tab.pick(OLD);
  await tab.press("sketch-build");
  seen.built = tab.see();
  await tab.pick(OLD);
  seen.same = tab.see();
  await tab.pick(NEW);
  seen.away = tab.see();
  await tab.pick(OLD);
  seen.back = tab.see();
  await tab.pick(NEW);
  await tab.press("sketch-build");
  seen.rebuilt = tab.see();
}
{
  const tab = await page();
  await tab.pick(OLD);
  await tab.press("sketch-build");
  tab.hold(true);
  await tab.press("board-go");
  seen.running = tab.see();
  await tab.pick(NEW);
  await tab.answer();
  seen.stopped = tab.see();
}
{
  const tab = await page();
  await tab.pick(OLD);
  await tab.press("sketch-build");
  tab.hold(true);
  await tab.press("board-go");
  await tab.pick(NEW);
  await tab.lose();
  seen.lost = tab.see();
}
{
  // Run, Stop and Run behind one held tick: the second Run is still waiting
  // when the board is picked.
  const tab = await page();
  await tab.pick(OLD);
  await tab.press("sketch-build");
  tab.hold(true);
  for (let press = 0; press < 3; press++) await tab.press("board-go");
  await tab.pick(NEW);
  for (let tick = 0; tick < 5 && tab.see().held; tick++) await tab.answer();
  seen.waiting = tab.see();
}
{
  // A load waits for the same tick, and lets go of the program first.
  const tab = await page();
  await tab.pick(OLD);
  await tab.press("sketch-build");
  tab.hold(true);
  await tab.press("board-go");
  tab.$("artefact-pick").value = "a.bin";
  tab.$("board-base").value = "0x0";
  await tab.press("artefact-load");
  await tab.pick(NEW);
  await tab.answer();
  seen.dropped = tab.see();
}
{
  const tab = await page();
  await tab.pick(OLD);
  tab.hold(true);
  await tab.press("sketch-build");
  await tab.pick(NEW);
  await tab.answer();
  seen.late = tab.see();
}
{
  const tab = await page();
  await tab.pick(OLD);
  tab.$("artefact-pick").value = "a.bin";
  await tab.press("artefact-load");
  seen.unaddressed = tab.see();
}
{
  const tab = await page();
  await tab.pick(OLD);
  await tab.press("sketch-build");
  await tab.press("board-load");
  seen.refused = tab.see();
  await tab.pick(NEW);
  seen.moved = tab.see();
}
console.log(JSON.stringify(seen));
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the page is JavaScript and needs one to run")
    script = tmp_path_factory.mktemp("probe") / "probe.mjs"
    script.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(script), str(STATIC), OLD, NEW],
                          capture_output=True, text=True, check=False, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def _off(told, board):
    """Run and Step are off, and the report names the board to go back to."""
    return (not told["go"] and not told["step"] and told["label"] != "Stop"
            and f"Pick {board} " in told["report"])


def test_picking_another_board_turns_run_off_and_names_the_programs_board(seen):
    assert seen["built"]["go"] and seen["built"]["step"], seen["built"]
    assert _off(seen["away"], OLD), seen["away"]


def test_picking_the_board_again_offers_the_program_it_still_has(seen):
    back = seen["back"]
    assert back["go"] and back["step"] and OLD in back["report"], back
    assert back["asked"] == ["compile"], back


def test_picking_the_board_already_picked_changes_nothing(seen):
    assert seen["same"] == seen["built"], seen


def test_a_build_for_the_new_board_turns_run_on_again(seen):
    rebuilt = seen["rebuilt"]
    assert rebuilt["go"] and rebuilt["step"], rebuilt
    assert f"on {NEW}" in rebuilt["report"], rebuilt


def test_picking_another_board_stops_the_clock(seen):
    """The run request already out is answered, and no other follows it."""
    assert seen["running"]["label"] == "Stop", seen["running"]
    assert seen["stopped"]["asked"] == ["compile", "run"], seen["stopped"]
    assert _off(seen["stopped"], OLD), seen["stopped"]


def test_a_run_waiting_behind_a_held_tick_never_starts(seen):
    """Its button is off by then, so nobody could press Stop."""
    assert seen["waiting"]["asked"] == ["compile", "run"], seen["waiting"]
    assert _off(seen["waiting"], OLD), seen["waiting"]


def test_a_build_that_arrives_after_the_switch_leaves_run_off(seen):
    assert seen["late"]["asked"] == ["compile"], seen["late"]
    assert _off(seen["late"], OLD), seen["late"]


def test_a_switch_clears_the_refusal_that_went_with_the_old_report(seen):
    assert seen["refused"]["error"], seen["refused"]
    assert seen["moved"]["error"] == "" and _off(seen["moved"], OLD), seen["moved"]


def test_a_last_tick_that_fails_still_says_so(seen):
    assert "server gone" in seen["lost"]["error"], seen["lost"]
    assert _off(seen["lost"], OLD), seen["lost"]


def test_a_program_let_go_of_during_the_wait_is_not_offered(seen):
    """With no answer to the load, the page cannot say what the board holds."""
    dropped = seen["dropped"]
    assert not dropped["go"] and not dropped["step"], dropped
    assert "Pick " not in dropped["report"] and "no answer" in dropped["error"], dropped


def test_the_missing_load_address_is_asked_for_by_the_fields_own_label(seen):
    html = (STATIC / "emulator.html").read_text(encoding="utf-8")
    label = re.search(r'<label>([^<]+?)\s*<input id="board-base"', html)[1]
    error = seen["unaddressed"]["error"]
    assert label in error, error
    assert not re.search(r"\b(above|below)\b", error), error
