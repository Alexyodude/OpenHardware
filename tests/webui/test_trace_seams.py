# OpenHardware - the spans round the page's own functions, against a made-up page.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`webui/static/trace-seams.js` run under node (OH-680).

It times functions `emulator.js` has, by name, without that file knowing. So
half of this is what the wrappers do, and half is that the names still match.
"""

import json
import pathlib
import re
import shutil
import subprocess
import textwrap

import pytest

from webui import timing

STATIC = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static"

# A route as a script writes it, without the query an address may go on with.
ROUTE = re.compile(r"[\"'`](/api/[a-z0-9/-]+)")

# A window with every function the seams replace. `answer` is what the next
# request gets, and each wrapped name records that the original ran.
PAGE = """
let at = 1000;
const recorder = new Recorder({ now: () => at });
const ran = [];
const asked = [];
let answer = () => new Response("{}");
const page = {
  fetch: async (address, init) => {
    asked.push([address, new Headers(init?.headers).get(seams.HEADER_ASK)]);
    at += 10;
    return answer(address);
  },
  api: async (address, body) => (await page.fetch(address, { method: "POST", body })).json(),
  BoardClock: { TICK_STEPS: 5, Clock: class {
    constructor(hooks) { Object.assign(this, hooks); }
    async start() {
      const result = await this.run(5);
      await this.onTick(result);
      return result;
    }
  } },
};
for (const name of [...Object.keys(seams.ACTIONS), ...Object.keys(seams.DRAWINGS)]) {
  page[name] = (...args) => { ran.push([name, ...args]); at += 1; return name; };
}
const original = { ...page };
const rows = () => recorder.spans.map((s) => [s.name, s.lane,
  s.parent === null ? null : recorder.spans[s.parent].name, s.start - 1000,
  s.end === null ? null : s.end - 1000]);
const say = (value) => console.log(JSON.stringify(value));
"""


def probe(tmp_path, body):
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; trace-seams.js needs one to be run")
    script = tmp_path / "probe.mjs"
    script.write_text(
        f'import {{ Recorder, sharedNow }} from "{(STATIC / "trace.js").as_uri()}";\n'
        f'import * as seams from "{(STATIC / "trace-seams.js").as_uri()}";\n'
        f"{PAGE}{textwrap.dedent(body)}", encoding="utf-8")
    done = subprocess.run([node, str(script)], capture_output=True, text=True,
                          encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_while_nothing_is_recorded_the_page_does_what_it_did(tmp_path):
    got = probe(tmp_path, """
        seams.timeThePage(page, recorder);
        const back = page.renderMemory("a", "b");
        await page.stepLoadedBoard(7);
        await page.api("/api/board/state");
        await new page.BoardClock.Clock({ now: () => 0,
          run: async () => page.api("/api/board/run") }).start();
        say({ back, ran, asked, spans: recorder.spans, ticks: page.BoardClock.TICK_STEPS });
    """)
    assert got["back"] == "renderMemory"
    assert got["ran"] == [["renderMemory", "a", "b"], ["stepLoadedBoard", 7]]
    assert got["asked"] == [["/api/board/state", None], ["/api/board/run", None]]
    assert got["spans"] == []
    assert got["ticks"] == 5


def test_a_tick_holds_its_request_and_its_drawing_and_no_one_elses(tmp_path):
    got = probe(tmp_path, """
        seams.timeThePage(page, recorder);
        recorder.start();
        const clock = new page.BoardClock.Clock({ now: () => 0,
          run: async () => {
            const waiting = page.api("/api/board/run", {});
            // Another part of the page asks while the tick waits.
            queueMicrotask(() => page.fetch("/api/board/pins"));
            return waiting;
          },
          onTick: async () => { page.renderBoardState(); } });
        await clock.start();
        recorder.stop();
        say(rows());
    """)
    parents = {name: parent for name, _, parent, _, _ in got}
    assert parents["request: run the board"] == "board tick"
    assert parents["request: the board's pins"] is None
    [tick] = [row for row in got if row[0] == "board tick"]
    [drawn] = [row for row in got if row[0] == "draw the board's state"]
    assert tick[3] <= drawn[3] and drawn[4] <= tick[4]


def test_a_run_that_fails_ends_its_tick_and_the_error_goes_on(tmp_path):
    got = probe(tmp_path, """
        seams.timeThePage(page, recorder);
        recorder.start();
        const clock = new page.BoardClock.Clock({ now: () => 0,
          run: async () => { at += 3; throw new Error("the server is gone"); } });
        const said = await clock.start().catch((error) => error.message);
        const [{ end, args, cut }] = recorder.spans;
        say({ said, end, args, cut });
    """)
    assert got == {"said": "the server is gone", "end": 1003, "cut": False,
                   "args": {"steps": 5, "failed": True}}


def test_a_request_is_an_actions_only_where_no_other_can_have_made_it(tmp_path):
    got = probe(tmp_path, """
        page.buildSketch = async () => {
          await page.api("/api/board/compile", {});
          await page.api("/api/board/state?from=0");
        };
        page.loadArtefact = async () => {
          await page.api("/api/board/load-artefact", {});
          await page.api("/api/board/state?from=0");
        };
        seams.timeThePage(page, recorder);
        const parents = async (work) => {
          recorder.start();
          await work();
          return rows().filter(([name]) => name.startsWith("request:"))
            .map(([name, , parent]) => [name, parent]).sort();
        };
        say([
          // The page asks for the pins by itself, while a build waits.
          await parents(() => Promise.all([page.buildSketch(), page.api("/api/board/pins")])),
          // Both of these read the state, and nothing says which read is whose.
          await parents(() => Promise.all([page.buildSketch(), page.loadArtefact()])),
        ]);
    """)
    build, load = "build the sketch", "load a compiled file"
    assert got == [
        [["request: compile and load", build], ["request: the board's pins", None],
         ["request: the board's state", build]],
        [["request: compile and load", build], ["request: load a compiled file", load],
         ["request: the board's state", None], ["request: the board's state", None]],
    ]


def test_an_action_lists_the_routes_its_function_asks(tmp_path):
    actions = probe(tmp_path, "say(seams.ACTIONS);")
    page = (STATIC / "emulator.js").read_text(encoding="utf-8")
    bodies = dict(re.findall(r"^(?:async )?function (\w+)(\(.*?^})", page, re.M | re.S))
    for name, action in actions.items():
        # An action may ask through the page's other functions, so read those too.
        reached, waiting = set(), {name}
        while waiting:
            reached |= waiting
            called = {one for by in waiting for one in re.findall(r"\b(\w+)\(", bodies[by])}
            waiting = called & bodies.keys() - reached
        routes = {route for one in reached for route in ROUTE.findall(bodies[one])}
        assert sorted(routes) == sorted(action["asks"]), name


def test_the_servers_spans_go_inside_the_request_that_asked(tmp_path):
    got = probe(tmp_path, """
        answer = () => new Response("{}", { headers: {
          [seams.HEADER_SPANS]: '[["answer the request",0,4000,-1],["step the core",1000,3000,0]]',
          [seams.HEADER_SHARED]: JSON.stringify([
            [{ id: 0, parent: null, name: "message there and queue", lane: "requests",
               start: 1001, end: 1002, cut: false, args: null }],
            [{ id: 0, parent: null, name: "answer in the Worker", lane: "worker",
               start: 1002, end: 1008, cut: false, args: null },
             { id: 1, parent: 0, name: "inner", lane: "worker",
               start: 1003, end: 1004, cut: false, args: null }]]),
        } });
        seams.timeThePage(page, recorder);
        recorder.start();
        await page.fetch("/api/board/step", {});
        say(rows());
    """)
    assert got == [
        ["request: step the board", "requests", None, 0, 10],
        ["answer the request", "server", "request: step the board", 3, 7],
        ["step the core", "server", "answer the request", 4, 6],
        ["message there and queue", "requests", "request: step the board", 1, 2],
        ["answer in the Worker", "worker", "request: step the board", 2, 8],
        ["inner", "worker", "answer in the Worker", 3, 4],
    ]


def test_no_address_and_nothing_typed_is_in_a_name(tmp_path):
    got = probe(tmp_path, """
        seams.timeThePage(page, recorder);
        recorder.start();
        await page.fetch("/api/board/state?words=0xSECRET");
        await page.fetch("/api/something-SECRET");
        await page.fetch("https://elsewhere.example/SECRET");
        say({ rows: rows(), text: JSON.stringify(recorder.spans), asked });
    """)
    assert [row[0] for row in got["rows"]] == [
        "request: the board's state", "request: another"]
    assert "SECRET" not in got["text"]
    assert got["asked"][2] == ["https://elsewhere.example/SECRET", None]


def test_a_page_without_a_function_it_times_is_refused_by_name(tmp_path):
    got = probe(tmp_path, """
        delete page.renderListing;
        try { seams.timeThePage(page, recorder); say("no error"); }
        catch (error) { say(error.message); }
    """)
    assert "renderListing()" in got and "undefined" in got


def test_every_name_it_times_is_a_function_the_page_calls_by_name(tmp_path):
    names = probe(tmp_path, """
        say([...Object.keys(seams.ACTIONS), ...Object.keys(seams.DRAWINGS), "api"]);
    """)
    page = (STATIC / "emulator.js").read_text(encoding="utf-8")
    for name in names:
        assert re.search(rf"^(async )?function {name}\(", page, re.M), name
        # One definition and at least one use, or the span could never appear.
        assert len(re.findall(rf"\b{name}\b", page)) > 1, name


def test_every_route_the_page_asks_for_has_a_name(tmp_path):
    routes = set(probe(tmp_path, "say(Object.keys(seams.ROUTES));"))
    used = set()
    # Every script a page loads, except the one that has the names.
    for script in [*STATIC.glob("*.js"), *STATIC.glob("inpage/*.js")]:
        if script.name == "trace-seams.js":
            continue
        text = script.read_text(encoding="utf-8")
        used |= set(ROUTE.findall(text))
    assert used, "no route found, so this checks nothing"
    assert used - routes == set(), "name these in trace-seams.js's ROUTES"


def test_every_stage_said_to_be_missing_is_one_some_code_times(tmp_path):
    expected = probe(tmp_path, "say(Object.keys(seams.EXPECTED));")
    code = {path: path.read_text(encoding="utf-8")
            for path in [*STATIC.parent.glob("*.py"), *STATIC.rglob("*.js")]
            if path.name != "trace-panel.js"}  # which reads names and times nothing
    for stage in expected:
        # On a line that is not EXPECTED's own, which is what it is held to.
        assert [path for path, text in code.items()
                if re.search(rf'"{re.escape(stage)}"(?!:)', text)], stage


def test_the_header_names_are_the_same_everywhere(tmp_path):
    ask, spans, shared = probe(
        tmp_path, "say([seams.HEADER_ASK, seams.HEADER_SPANS, seams.HEADER_SHARED]);")
    assert [ask, spans] == [timing.HEADER_ASK, timing.HEADER_SPANS]
    # These two are not modules, so they cannot import the names.
    for script in ("transport.js", "compile.js"):
        text = (STATIC / "inpage" / script).read_text(encoding="utf-8")
        assert f'const HEADER_ASK = "{ask}";' in text, script
        assert f'const HEADER_SHARED = "{shared}";' in text, script


# A tab for `inpage/transport.js` and `inpage/compile.js`, with a Worker that
# answers from `replies`, by its file's name, and keeps what it was posted.
TAB = """
import { readFileSync } from "node:fs";
import vm from "node:vm";
const posted = [];
const replies = {};
class Worker extends EventTarget {
  constructor(url) {
    super();
    this.name = String(url).split("/").slice(-2).join("/");
    if (this.name === "inpage/worker.js") this.say({ type: "ready", text: "" });
  }
  say(data) {
    setTimeout(() => this.dispatchEvent(Object.assign(new Event("message"), { data })));
  }
  postMessage(data) {
    posted.push([this.name, data]);
    this.say({ id: data.id, ...replies[this.name](data) });
  }
  terminate() {}
}
const tab = {
  Worker, URL, Request, Response, Headers, performance, setTimeout, clearTimeout, console, btoa,
  location: new URL("http://site.test/"), isSecureContext: true,
  document: { baseURI: "http://site.test/", readyState: "loading",
              getElementById: () => null, addEventListener() {} },
  fetch: async () => Response.json({ buildable: ["Board"], refused: {} }),
};
tab.window = tab;
vm.createContext(tab);
for (const script of SCRIPTS) vm.runInContext(readFileSync(new URL(script), "utf-8"), tab);
const span = (id, name, lane, parent = null) => ({ id, parent, name, lane,
  start: sharedNow(), end: sharedNow(), cut: false, args: null });
const ask = async (path, body, headers = {}) => {
  const response = await tab.fetch(path, { method: "POST", headers, body: JSON.stringify(body) });
  return { status: response.status, headers: Object.fromEntries(response.headers),
           body: await response.json() };
};
const TRACE = { [seams.HEADER_ASK]: "1" };
const names = (answered) => JSON.parse(answered.headers[seams.HEADER_SHARED.toLowerCase()] ?? "[]")
  .map((spans) => spans.map((one) => [one.name, one.lane, one.parent]));
replies["inpage/worker.js"] = ({ target, trace }) => ({
  type: "answer", status: target === "/api/refused" ? 400 : 200, body: '{"a":1}',
  ...(trace ? { spans: [span(0, "answer in the Worker", "worker")] } : {}) });
replies["compiler/worker.js"] = ({ source, trace }) => ({
  type: source === "refuse" ? "refused" : "built", ok: source !== "wrong", error: "no",
  image: new Uint8Array([1]), diagnostics: "", command: [], base: 0,
  ...(trace ? { spans: [span(0, "compile the sketch", "compiler"),
                        span(1, "link", "compiler", 0)] } : {}) });
"""


def tab_probe(tmp_path, body):
    scripts = [(STATIC / "inpage" / name).as_uri() for name in ("transport.js", "compile.js")]
    return probe(tmp_path, TAB.replace("SCRIPTS", json.dumps(scripts)) + textwrap.dedent(body))


def test_in_the_tab_a_request_nobody_times_is_answered_as_it_was(tmp_path):
    got = tab_probe(tmp_path, """
        const plain = await ask("/api/run", {});
        const built = await ask("/api/board/compile", { board: "Board", source: "x" });
        say([plain, built, posted.map(([, data]) => Boolean(data.trace))]);
    """)
    kind = {"content-type": "application/json; charset=utf-8"}
    assert got == [
        {"status": 200, "headers": kind, "body": {"a": 1}},
        {"status": 200, "headers": kind, "body": {
            "ok": True, "bytes": 1, "diagnostics": "", "command": [], "board": {"a": 1}}},
        [False, False, False],
    ]


MESSAGES = [["message there and queue", "requests", None], ["message back", "requests", None]]
SIMULATOR = [["answer in the Worker", "worker", None]]
COMPILER = [["compile the sketch", "compiler", None], ["link", "compiler", 0]]


def test_in_the_tab_a_workers_spans_come_with_the_messages_round_them(tmp_path):
    got = tab_probe(tmp_path, """
        const answered = await ask("/api/run", {}, TRACE);
        const [[there, back], [whole]] =
          JSON.parse(answered.headers[seams.HEADER_SHARED.toLowerCase()]);
        say([names(answered), there.start <= there.end, there.end === whole.start,
             back.start === whole.end, back.start <= back.end]);
    """)
    assert got == [[MESSAGES, SIMULATOR], True, True, True, True]


def test_in_the_tab_a_build_carries_the_compilers_spans_and_its_loads(tmp_path):
    got = tab_probe(tmp_path, """
        const build = (source) => ask("/api/board/compile", { board: "Board", source }, TRACE);
        const all = [await build("good"), await build("wrong"), await build("refuse")];
        say(all.map((one) => [one.status, names(one)]));
    """)
    assert got == [
        [200, [MESSAGES, COMPILER, MESSAGES, SIMULATOR]],
        # A build that failed loads nothing, and what it took is still told.
        [200, [MESSAGES, COMPILER]],
        [400, [MESSAGES, COMPILER]],
    ]


def test_in_the_tab_the_board_list_keeps_its_spans(tmp_path):
    got = tab_probe(tmp_path, """
        replies["inpage/worker.js"] = () => ({ type: "answer", status: 200,
          body: '{"boards":[{"name":"Board"}]}', spans: [span(0, "answer in the Worker", "worker")] });
        const response = await tab.fetch("/api/boards", { headers: TRACE });
        say(names({ headers: Object.fromEntries(response.headers) }));
    """)
    assert got == [MESSAGES, SIMULATOR]


def test_in_the_tab_a_refused_load_nobody_times_is_the_loads_own_reply(tmp_path):
    got = tab_probe(tmp_path, """
        const text = '{"error": "too big",  "spaced": 1}';
        replies["inpage/worker.js"] = () => ({ type: "answer", status: 400, body: text });
        const response = await tab.fetch("/api/board/compile", { method: "POST",
          body: JSON.stringify({ board: "Board", source: "x" }) });
        say([response.status, await response.text() === text]);
    """)
    assert got == [400, True]


# The compiler's Worker with everything it fetches answered by `files`.
COMPILER_WORKER = """
const answers = [];
let told;
globalThis.postMessage = (data) => { answers.push(data); if (data.type !== "progress") told(); };
globalThis.onmessage = null;
globalThis.fetch = async () => { throw new Error("no network"); };
await import(WORKER);
const ask = (trace) => new Promise((settle) => {
  told = () => settle(answers.at(-1));
  globalThis.onmessage({ data: { type: "build", id: 1, board: "Board", source: "x", trace } });
});
"""


def test_a_stage_a_failed_build_was_in_ended_and_failed(tmp_path):
    worker = json.dumps((STATIC / "compiler" / "worker.js").as_uri())
    got = probe(tmp_path, COMPILER_WORKER.replace("WORKER", worker) + """
        console.error = () => {};
        const timed = await ask(true);
        const plain = await ask(false);
        say([timed.type, timed.spans.map((s) => [s.name, s.cut, s.args, s.end !== null]),
             plain.type, "spans" in plain]);
    """)
    failed = [False, {"failed": True}, True]
    assert got == ["failed", [["compile the sketch", *failed], ["read the build plan", *failed]],
                   "failed", False]


def test_a_name_in_a_worker_is_written_in_the_code(tmp_path):
    # BuildTiming.begin hands on the name it was given, which is checked where
    # it is called.
    for script, handed_on in (("inpage/worker.js", []), ("compiler/worker.js", ["name"])):
        text = (STATIC / script).read_text(encoding="utf-8")
        given = re.findall(r"(?:timing|recorder|this)\.begin\(([^,)]+)", text)
        assert given, script
        assert [name for name in given
                if not name.startswith(('"', "STEPS["))] == handed_on, script
