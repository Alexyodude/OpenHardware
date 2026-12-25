# OpenHardware — nothing is posted for a board the page has left (OH-477).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# The panel draws the picked board only once its pins have been fetched, and a
# state poll or a later answer can arrive inside that wait. These run
# `board3d-panel.js` and `board3d.js` themselves under node, with the test
# deciding the order their requests are answered in.

import json
import pathlib
import shutil
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
STATIC = REPO / "webui" / "static"
OLD = "Adafruit Feather ESP32-C6"
NEW = "Arduino Uno"

#: The page's import map and its one root-absolute import, and the probe's
#: handle on `view` and on the chain of drives in flight.
HOOKS = r"""
import { pathToFileURL } from "node:url";
import path from "node:path";

let root = null;
export async function initialize(data) { root = data.static; }

const MAP = { "three": "vendor/three.module.js",
              "three/addons/controls/OrbitControls.js": "vendor/OrbitControls.js",
              "/board3d.js": "board3d.js" };

export async function resolve(specifier, context, next) {
  if (specifier in MAP) {
    return { url: pathToFileURL(path.join(root, MAP[specifier])).href,
             shortCircuit: true };
  }
  return next(specifier, context);
}

export async function load(url, context, next) {
  if (!url.endsWith(".js")) return next(url, context);
  const result = await next(url, { ...context, format: "module" });
  if (!url.endsWith("/board3d.js")) return result;
  const text = new TextDecoder().decode(result.source);
  return { ...result, shortCircuit: true,
           source: text + "\nexport const __probe = { view, settled: () => posting };\n" };
}
"""

#: `steps` is a list of `[verb, argument]`: `pick` chooses a board and leaves
#: what the call throws uncaught, as the load paths in `emulator.js` do,
#: `dropped` drops it, as the picker's listener and the start-up lookup there
#: do, `answer` answers that board's oldest pins request and
#: waits for the drawing it was for, and `poll` has the board state answer
#: those pins and paints it, calling the panel as `emulator.js` does. The state
#: names the board the session runs, or the board given after the pins.
#: `pins` answers without waiting, and `models` answers the held model index
#: and then waits, for a case that sets `holdModels`. `run` has the session run
#: a board from then on, `waiting` records how many of a board's pins requests
#: are unanswered, `lose` has one of them fail and `refuse` has it answered 500.
#: `reject` has it answered 500 with the error given after the board, or with a
#: body that is not JSON where that is null.
#: `drawn` waits for a board to reach the canvas, `latest` is `answer` for the
#: newest request, and `shows` records the pin table's rows and the note.
#: `break` makes the page unable to create an element from then on, and
#: `warned` records what has gone to `console.warn`. A redraw that fails
#: before a `break` step ends the run.
#: After each step `after` records the board on the canvas and the board of
#: every drive posted so far.
PROBE = r"""
import { register } from "node:module";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
import path from "node:path";

const [STATIC, HOOKS, CASE] = process.argv.slice(2);
register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
const given = JSON.parse(readFileSync(CASE, "utf-8"));

const paint = () => new Proxy({}, {
  get: (_, name) => name === "measureText" ? () => ({ width: 0 }) : () => {},
  set: () => true });
const element = () => {
  let text = "";
  const kids = [];
  return {
    kids, hidden: false, value: "", dataset: {}, style: {},
    get textContent() { return text; },
    set textContent(value) { text = value; kids.length = 0; },
    append(...more) { kids.push(...more); },
    addEventListener() {}, setAttribute() {}, scrollIntoView() {},
    getContext: paint };
};
const found = {};
globalThis.document = {
  getElementById: (id) => (found[id] ??= element()),
  createElement: element, addEventListener() {}, activeElement: null };
const warned = [];
let broken = false;
console.warn = (...words) => {
  const line = words.map(String).join(" ");
  warned.push(line);
  if (!broken && line.startsWith("Could not redraw")) {
    process.stderr.write(line + "\n");
    process.exitCode = 1;
  }
};
globalThis.window = { addEventListener() {} };

const posted = [];
const held = {};
let runs = given.runs;
let state = null;
let models = null;
globalThis.fetch = async (url, options = {}) => {
  if (url === "/models/index.json") {
    const index = { ok: true, json: async () => ({ boards: {} }) };
    if (!given.holdModels) return index;
    return new Promise((answer) => { models = () => answer(index); });
  }
  if (url === "/api/board/drive") {
    posted.push(JSON.parse(options.body).board);
    return { ok: true, json: async () => ({}) };
  }
  if (url === "/api/board/state") return { ok: true, json: async () => state };
  const asked = new URL(url, "http://page").searchParams.get("board");
  const view = (asked === runs ? given.running : given.idle)[asked];
  return new Promise((answer, refuse) => (held[asked] ??= []).push((how) => {
    if (how === "lost") return refuse(new TypeError("Failed to fetch"));
    if (how && typeof how === "object") {
      return answer({ ok: false, status: 500, json: async () =>
        how.error === null ? JSON.parse("Not Found") : { error: how.error } });
    }
    const json = async () => structuredClone(view);
    return answer(how === "refused" ? { ok: false, status: 500, json }
                                    : { ok: true, json });
  }));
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

const drawing = {};
const after = [];
for (const [verb, what, board = runs] of given.steps) {
  if (verb === "pick") {
    document.getElementById("board-pick").value = what;
    (drawing[what] ??= []).push(window.boardPins.reload());
  }
  if (verb === "dropped") {
    document.getElementById("board-pick").value = what;
    (drawing[what] ??= []).push(window.boardPins.reload().catch(() => {}));
  }
  if (verb === "answer") {
    held[what].shift()();
    await drawing[what].shift();
  }
  if (verb === "latest") {
    held[what].pop()();
    await drawing[what].pop();
  }
  if (verb === "break") {
    broken = true;
    document.createElement = () => { throw new Error("no element"); };
    continue;
  }
  if (verb === "warned") {
    after.push([...warned]);
    continue;
  }
  if (verb === "shows") {
    after.push({ rows: document.getElementById("board-pins-rows").kids.length,
                 note: document.getElementById("board-pins-note").textContent });
    continue;
  }
  if (verb === "pins") {
    held[what].shift()?.();
    await new Promise(setImmediate);
  }
  if (verb === "models") {
    models();
    await drawing[what].shift();
  }
  if (verb === "poll") {
    state = { board, pins: what, devices: {} };
    await window.boardPins.levels(state.pins, state.devices);
  }
  if (verb === "drawn") {
    // A retry has no `pick` to await, and its drawing outlasts one tick.
    for (let tries = 0; tries < 200
         && view.board?.userData.board !== what; tries += 1) {
      await new Promise((r) => setTimeout(r, 10));
    }
  }
  if (verb === "run") runs = what;
  if (verb === "lose" || verb === "refuse") {
    held[what].shift()(verb === "lose" ? "lost" : "refused");
    await new Promise(setImmediate);
  }
  if (verb === "reject") {
    held[what].shift()({ error: board });
    await drawing[what].shift();
  }
  if (verb === "waiting") {
    after.push(held[what].length);
    continue;
  }
  await settled();
  after.push({ canvas: view.board?.userData.board ?? null, posted: [...posted] });
}
console.log(JSON.stringify(after));
"""

#: A state of the new board's session: two pins it shares a name with the old
#: board's, both inputs, so a bench solved on the old one has inputs to state.
NEW_STATE = {"A0": "input", "A1": "input", "13": "high"}


def run_page(directory: pathlib.Path, steps: list, runs=None, **case) -> list:
    """Run `steps` on a page whose session runs the board `runs`: its pins
    are answered with levels read, the other board's without."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the panel is the page's own JS "
                    "and needs one to run")
    from webui import api
    hooks = directory / "hooks.mjs"
    script = directory / "probe.mjs"
    listing = directory / "case.json"
    hooks.write_text(HOOKS, encoding="utf-8")
    script.write_text(PROBE, encoding="utf-8")
    views = {kind: {board: api.pad_view(board, api.description_for(board), live)
                    for board in (OLD, NEW)}
             for kind, live in (("running", {}), ("idle", None))}
    listing.write_text(json.dumps({"steps": steps, "runs": runs, **views, **case}),
                       encoding="utf-8")
    done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(listing)],
                          capture_output=True, text=True, check=False, timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_a_state_that_arrives_before_the_new_boards_pins_posts_nothing(tmp_path):
    """A built sketch paints its state before the new board's pins are in.
    The last three steps show the same page does post for the board it is on."""
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD],
        ["pick", NEW], ["poll", NEW_STATE, NEW],
        ["answer", NEW], ["poll", NEW_STATE, NEW],
        ["pick", OLD], ["answer", OLD], ["poll", {"A0": "input"}],
    ], runs=OLD)
    assert after[1]["canvas"] == OLD, after
    assert after[5] == {"canvas": NEW, "posted": []}, after
    assert after[-1] == {"canvas": OLD, "posted": [OLD]}, after


def test_a_state_poll_posts_nothing_for_a_board_the_session_does_not_run(tmp_path):
    """The picker does not stop the clock: with the new board running, the old
    one is picked and drawn, and the running board's polls go on arriving
    under a pin name the two share (OH-479). The old board states input
    thresholds, so one painted input is enough for a post. The last step, on a
    page whose session does run it, shows the same poll posts there."""
    poll = ["poll", {"A0": "input"}]
    after = run_page(tmp_path, [["pick", OLD], ["answer", OLD], poll], runs=NEW)
    assert after[-1] == {"canvas": OLD, "posted": []}, after
    after = run_page(tmp_path, [["pick", OLD], ["answer", OLD], poll], runs=OLD)
    assert after[-1] == {"canvas": OLD, "posted": [OLD]}, after


def test_a_board_the_session_moved_to_later_is_not_painted_on_the_drawn_one(tmp_path):
    """The drawn board's pins were fetched while the session ran it, so they
    say its levels can be read, and then a second tab loads another board
    (OH-485). That board's polls carry a pin name the two share, and each is
    named here as the server names it. The drawn board's own poll posts before
    and after, so the page can."""
    other = ["poll", NEW_STATE, NEW]
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD], other,
        ["poll", {"A0": "input"}], other,
        ["pick", OLD], ["answer", OLD], ["poll", {"A0": "input"}],
    ], runs=OLD)
    assert after[2] == {"canvas": OLD, "posted": []}, after
    assert after[3] == {"canvas": OLD, "posted": [OLD]}, after
    assert after[4] == {"canvas": OLD, "posted": [OLD]}, after
    assert after[-1] == {"canvas": OLD, "posted": [OLD, OLD]}, after


def test_an_answer_for_a_board_picked_before_is_not_drawn(tmp_path):
    """The pins of the board picked first arrive after those of the board
    picked second: the first load's board must not come back over it."""
    after = run_page(tmp_path, [
        ["pick", OLD], ["pick", NEW],
        ["answer", NEW], ["answer", OLD],
        ["poll", NEW_STATE, NEW],
    ])
    assert after[-1] == {"canvas": NEW, "posted": []}, after


def test_a_board_left_while_the_model_index_loads_is_not_drawn(tmp_path):
    """The first load has its pins and is still waiting on the model index
    when the picker moves on: it must not draw the board it was asked for."""
    after = run_page(tmp_path, [
        ["pick", OLD], ["pins", OLD],
        ["pick", NEW], ["models", OLD],
        ["poll", NEW_STATE, NEW],
    ], holdModels=True)
    assert after[-1] == {"canvas": None, "posted": []}, after


def test_a_board_the_session_has_come_to_run_is_painted_by_a_later_poll(tmp_path):
    """A load whose state fetch fails never reaches `reload()` in `emulator.js`
    (OH-487), so the drawn board's pins still say the session does not run it.
    The next poll fetches them again, and the poll after that paints it."""
    poll = ["poll", {"A0": "input"}]
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD], ["run", OLD], poll, ["pins", OLD], poll,
    ])
    assert after[3] == {"canvas": OLD, "posted": []}, after
    assert after[-1] == {"canvas": OLD, "posted": [OLD]}, after


def test_polls_fetch_the_pins_once_and_only_for_the_board_the_session_runs(tmp_path):
    """Another board's polls fetch nothing for the drawn one. Once the session
    runs it, polls that arrive before the answer add no second request."""
    poll = ["poll", {"A0": "input"}]
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD], poll, ["waiting", OLD],
        ["run", OLD], poll, poll, ["waiting", OLD],
        ["pins", OLD], poll, ["waiting", OLD],
    ], runs=NEW)
    assert [after[3], after[7], after[10]] == [0, 1, 0], after


def test_a_load_that_reloads_for_itself_draws_its_board_once(tmp_path):
    """A load that works calls `reload()` itself, so a poll answered while its
    pins are still on the way does not fetch them too."""
    poll = ["poll", {"A0": "input"}]
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD], ["run", OLD],
        ["pick", OLD], poll, ["waiting", OLD], ["answer", OLD], poll,
    ])
    assert after[5] == 1, after
    assert after[-1] == {"canvas": OLD, "posted": [OLD]}, after


def test_a_poll_whose_pins_request_fails_leaves_the_next_poll_to_ask_again(tmp_path):
    """The failure is not an unhandled rejection, which would end this process,
    and it does not leave the panel waiting for an answer that never comes."""
    poll = ["poll", {"A0": "input"}]
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD], ["run", OLD],
        poll, ["lose", OLD], poll, ["pins", OLD], poll,
    ])
    assert after[-1] == {"canvas": OLD, "posted": [OLD]}, after


def test_a_reload_whose_pins_request_fails_posts_to_the_new_session_later(tmp_path):
    """A load calls `reload()` once, and `emulator.js` catches nothing, so a
    lost or refused answer was the end of it: the new session was never told
    what the bench drives (OH-512). The next poll asks again, once however many
    arrive before the answer, and the bench is posted once."""
    poll = ["poll", {"A0": "input"}]
    for failure in ("lose", "refuse"):
        after = run_page(tmp_path, [
            ["pick", OLD], ["answer", OLD], poll,
            ["pick", OLD], [failure, OLD],
            poll, poll, ["waiting", OLD],
            ["pins", OLD], poll, poll, ["waiting", OLD],
        ], runs=OLD)
        assert after[4] == {"canvas": OLD, "posted": [OLD]}, (failure, after)
        assert after[7] == 1, (failure, after)
        assert after[10] == {"canvas": OLD, "posted": [OLD, OLD]}, (failure, after)
        assert after[11] == 0, (failure, after)


def test_a_first_draw_whose_pins_request_is_refused_is_asked_again(tmp_path):
    """With no board drawn yet the poll had no layout to work from and returned
    before it asked for anything (OH-512)."""
    poll = ["poll", {"A0": "input"}]
    after = run_page(tmp_path, [
        ["pick", OLD], ["refuse", OLD], poll,
        ["pins", OLD], ["drawn", OLD], poll,
    ], runs=OLD)
    assert after[-1] == {"canvas": OLD, "posted": [OLD]}, after


def test_a_lost_pins_request_on_a_board_change_leaves_nothing_of_the_old_board(tmp_path):
    """The old board's table and count stayed under the new pick until a poll
    fetched again, and a stopped board is not polled (OH-541). The empty panel
    says why until the pins come (OH-560)."""
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD], ["shows", None],
        ["pick", NEW], ["lose", NEW], ["shows", None],
        ["run", NEW], ["poll", NEW_STATE], ["pins", NEW], ["shows", None],
    ], runs=OLD)
    assert after[2]["rows"] > 0 and OLD in after[2]["note"], after
    assert after[5] == {"rows": 0, "note": "could not fetch the board's pins"}, after
    assert after[-1]["rows"] > 0 and after[-1]["note"].endswith(f" · {NEW}"), after


def test_a_refused_pins_request_says_what_the_server_answered(tmp_path):
    """A board is picked, so the panel does not say to pick one (OH-597). A
    refusal with no error to read is named by its status."""
    for error, said in (("no such board", "no such board"), (None, "500")):
        after = run_page(tmp_path, [
            ["pick", OLD], ["reject", OLD, error], ["shows", None],
        ], runs=OLD)
        note = f"could not fetch the board's pins: {said}"
        assert after[-1] == {"rows": 0, "note": note}, after


def test_a_lost_pins_request_for_a_drawn_board_keeps_its_count(tmp_path):
    """The panel still shows that board, so it does not say it has no pins."""
    after = run_page(tmp_path, [
        ["pick", OLD], ["answer", OLD], ["shows", None],
        ["pick", OLD], ["lose", OLD], ["shows", None],
    ], runs=OLD)
    assert after[-1] == after[2], after


def test_a_lost_request_with_a_newer_one_still_out_says_nothing_yet(tmp_path):
    """A board picked, left and picked again has two requests out (OH-560)."""
    after = run_page(tmp_path, [
        ["pick", OLD], ["pick", NEW], ["pick", OLD], ["lose", OLD],
        ["shows", None],
    ])
    assert after[-1]["note"] == "", after


def test_an_answer_older_than_the_one_in_hand_is_dropped(tmp_path):
    """Two requests for one board can be out at once, and the older can end
    last (OH-541). A late failure had the next poll draw the board again, which
    drops the bench's wires, and a late answer from before the session ran the
    board stopped it being painted."""
    poll = ["poll", {"A0": "input"}]
    for older in ("lose", "answer"):
        after = run_page(tmp_path, [
            ["pick", OLD], ["run", OLD], ["pick", OLD], ["latest", OLD],
            [older, OLD], poll, ["waiting", OLD],
        ])
        assert after[-2] == {"canvas": OLD, "posted": [OLD]}, (older, after)
        assert after[-1] == 0, (older, after)


def test_a_board_picked_again_is_told_by_the_requests_it_has(tmp_path):
    """The pick leaves a board and comes back before its first request is done
    (OH-541). With the other board answered in between, that first answer is
    still the only pins in hand. Held up at the model index instead, it must not
    draw the board beside the table the pick change emptied."""
    after = run_page(tmp_path, [
        ["pick", OLD], ["pick", NEW], ["answer", NEW], ["pick", OLD],
        ["answer", OLD], ["lose", OLD], ["shows", None],
    ])
    assert after[4]["canvas"] == OLD and after[-1]["rows"] > 0, after
    after = run_page(tmp_path, [
        ["pick", OLD], ["pins", OLD], ["pick", NEW], ["pick", OLD],
        ["models", OLD], ["shows", None],
    ], holdModels=True)
    assert after[4]["canvas"] is None and after[-1]["rows"] == 0, after


def test_a_retry_that_cannot_redraw_the_board_says_so(tmp_path):
    """`reload` logs a lost pins request itself, and both retries in `levels`
    threw away whatever it threw after that (OH-542). Here the table
    cannot be filled: first by the retry of a refused first draw, then by the
    fetch for a board the session has come to run."""
    poll = ["poll", {"A0": "input"}]
    refused = [["pick", OLD], ["refuse", OLD]]
    not_run = [["pick", OLD], ["answer", OLD], ["run", OLD]]
    for before in (refused, not_run):
        after = run_page(tmp_path, [
            *before, poll, ["break", None], ["pins", OLD], ["warned", None],
        ])
        assert any("no element" in line for line in after[-1]), (before, after)


def test_a_redraw_asked_for_from_outside_the_panel_logs_what_it_cannot_do(tmp_path):
    """**The start-up lookup and the picker in `emulator.js` drop what
    `reload` throws**, so a board that could not be drawn said nothing there
    (OH-556). Its other calls catch nothing, so what the panel has logged must
    not reach them to be printed a second time: the call resolves."""
    for verb in ("dropped", "pick"):
        after = run_page(tmp_path, [
            [verb, OLD], ["break", None], ["answer", OLD], ["warned", None],
        ])
        said = [line for line in after[-1] if "no element" in line]
        assert len(said) == 1, (verb, after)
