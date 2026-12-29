# OpenHardware - the board page draws a state whose registers could not be read.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""The board page on a state a host fault, or refused firmware, left.

`renderBoardState` on a state a host fault left without registers (OH-302).

Since OH-230 `/api/board/state` answers such a fault: no registers, no flags,
`pc: null`, and `faults` naming each section and why. The page looked its pc up
in the empty list, threw, and drew none of the sections that did arrive.

The replies are the server's own, with only the core's register read faked as
`test_board_state_fault.py` fakes it. The page's own functions draw them under
node, on a DOM that keeps what each element was given.

And the status chip, which kept the 8086's word beside a stopped board's name:
only the 8086's redraw wrote it (OH-697). No image here is one its core refuses,
so the stopped state is the running one with that word put in.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from tests.webui.test_board_session_fault import (
    BOARDS, EMULATOR_JS, call, live_server, name_of, page_functions)
from tests.webui.test_board_state_fault import fault_read, loaded

__all__ = ["live_server"]

#: `replies` is what `/api/board/state` answers, in order; a run answers one
#: instruction retired. `drawn` is the text of each element named, its
#: children's included, and `levels` what the pin view was last given.
PAGE = r"""
const node = () => ({
  textContent: "", className: "", value: "", dataset: {}, style: {}, children: [],
  classList: { add() {} },
  append(...added) { this.children.push(...added); },
  replaceChildren(...now) { this.textContent = ""; this.children = now; },
});
const elements = {};
const $ = (id) => (elements[id] ??= node());
const document = { createElement: node, createDocumentFragment: node };
const text = (one) => typeof one === "string"
  ? one : one.textContent + one.children.map(text).join("");
let levels = null;
const window = { boardPins: { levels(pins) { levels = pins; } } };
let boardImage, previousBoard = null, boardClock = null, boardRunning = null;
let panes = "i8086", running = false;
const drawn = () => ({ levels, ...Object.fromEntries(
  ["registers", "flags", "where", "listing", "hexdump", "board-watch-note",
   "board-faults", "counter", "machine", "board-report"].map(
    (id) => [id, text($(id))])) });
"""

#: After the page's functions, whose `api` would fetch.
DRAW = r"""
const { board, replies } = JSON.parse(require("fs").readFileSync(0, "utf-8"));
boardImage = { board };
api = async (url) => url.startsWith("/api/board/run") ? { steps: 1 } : replies.shift();
(async () => {
  const out = [];
  while (replies.length) {
    await stepLoadedBoard();
    out.push({ ...drawn(), run: runLine({ steps: 1, rate: null, status: "running" }) });
  }
  showMachine("i8086");
  out.push(drawn());
  console.log(JSON.stringify(out));
})();
"""


#: `running` and `ended` are states of the board, `i8086` the 8086's own. Each
#: way a board is redrawn starts from a running board and is answered `ended`;
#: then a sample is loaded, which gives the 8086 the panes.
CHIP = r"""
const { board, running: going, ended, i8086 } =
  JSON.parse(require("fs").readFileSync(0, "utf-8"));
boardImage = { board };
$("board-pick").value = board;
const SAMPLES = [{ hex: "F4", watch: 0 }];
const REGISTER_ORDER = Object.keys(i8086.registers);
let previous = null, watching = 0;
let state = going;
api = async (url) => url.startsWith("/api/board/state") ? state
  : url.startsWith("/api/state") ? i8086 : { steps: 1 };
window.boardPins.reload = () => {};
window.BoardClock = { Clock: class {
  constructor({ onTick }) { this.onTick = onTick; }
  start() { return this.onTick({ steps: 1, rate: null, status: state.status,
                                 detail: state.detail }); }
  stop() {}
} };
const chip = () => [$("machine").textContent, $("status").textContent,
                    $("status").dataset.state];
(async () => {
  const out = [];
  for (const redraw of [drawLoadedBoard, runLoadedBoard, stepLoadedBoard]) {
    state = going;
    await drawLoadedBoard();
    const before = chip();
    state = ended;
    await redraw();
    out.push({ redraw: redraw.name, before, after: chip() });
  }
  $("sample").value = "0";
  await loadSelected();
  out.push({ redraw: "loadSelected", before: out.at(-1).after, after: chip() });
  console.log(JSON.stringify(out));
})();
"""


def drawn(tmp_path, board: str, *states: dict) -> list[dict]:
    """What the page shows after a Step answered with each state in turn, and
    last what is left once the 8086 has taken the panes back."""
    return page(tmp_path, DRAW, {"board": board, "replies": states})


def page(tmp_path, script_tail: str, case: dict) -> list[dict]:
    """What `script_tail` printed, run after the page's functions with `case`
    on its standard input."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the page's functions run under node")
    script = tmp_path / "page.js"
    # `hex` is the one helper of these the page declares as a const.
    hex_line = re.search(r"^const hex = .*$", EMULATOR_JS.read_text("utf-8"), re.M)
    script.write_text(PAGE + hex_line[0] + "\n" + page_functions() + script_tail,
                      encoding="utf-8")
    done = subprocess.run(
        [node, str(script)], capture_output=True, text=True, timeout=60,
        input=json.dumps(case))
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def states(server: str, monkeypatch, board, path, base, core, step,
           *functions: str) -> list[dict]:
    """The board's state, watching the first word of the memory window: read
    whole, then with each of the core's `functions` faulting, then whole."""
    window = loaded(server, board, path, base)["memory"]["at"]

    def read() -> dict:
        status, state = call(server, f"/api/board/state?words={window}")
        assert status == 200, (board, status, state)
        return state

    before = read()
    for function in functions:
        fault_read(core, f"{name_of(step)}_{function}", monkeypatch)
    faulted = read()
    monkeypatch.undo()
    return [before, faulted, read()]


def test_a_state_without_registers_is_drawn_with_why(
        live_server, monkeypatch, tmp_path):
    """The registers' place says why it holds none, and what did arrive is
    drawn: the memory, the watched word, the listing's note, the pins and the
    count of steps, under the board's own name."""
    for board, path, base, core, step in BOARDS:
        replies = states(live_server, monkeypatch, board, path, base, core,
                         step, "get_regs")
        [fault] = replies[1]["faults"]
        assert (fault["section"], replies[1]["registers"]) == ("registers", [])
        before, faulted, _, _ = drawn(tmp_path, board, *replies)

        assert fault["why"] in faulted["registers"], (board, faulted)
        assert faulted["flags"] == "", (board, faulted["flags"])
        assert faulted["where"] == "pc unread", (board, faulted["where"])
        assert faulted["listing"] == replies[1]["listing"]["note"], board
        assert faulted["levels"] == replies[1]["pins"], board
        assert faulted["machine"] == board
        for kept in ("hexdump", "board-watch-note", "counter"):
            assert faulted[kept] == before[kept] != "", (board, kept)


def test_every_section_that_faulted_is_listed_until_the_next_state(
        live_server, monkeypatch, tmp_path):
    """Memory that could not be read has no place of its own to say so, and an
    empty pane reads as a board with none there. The list is emptied by a state
    that read everything, and when the 8086 takes the panes."""
    for board, path, base, core, step in BOARDS:
        replies = states(live_server, monkeypatch, board, path, base, core,
                         step, "get_regs", "read_block")
        whys = [fault["why"] for fault in replies[1]["faults"]]
        assert {"registers", "memory"} <= {
            fault["section"] for fault in replies[1]["faults"]}, board
        before, faulted, after, _ = drawn(tmp_path, board, *replies)
        assert faulted["board-faults"] == "\n".join(whys), (board, faulted)
        assert (before["board-faults"], after["board-faults"]) == ("", ""), board

        *_, taken = drawn(tmp_path, board, replies[1])
        assert (taken["machine"], taken["board-faults"]) == ("i8086", ""), board


def test_a_run_and_a_step_say_the_pc_was_not_read(
        live_server, monkeypatch, tmp_path):
    """Neither line prints an address nobody read, and both print the one that
    was, as before."""
    for board, path, base, core, step in BOARDS:
        replies = states(live_server, monkeypatch, board, path, base, core,
                         step, "get_regs")
        before, faulted, after, _ = drawn(tmp_path, board, *replies)
        for line in ("board-report", "run"):
            assert faulted[line].endswith(". pc unread"), (board, faulted[line])
            for read in (before, after):
                assert read[line].endswith(
                    f". pc 0x{replies[0]['pc']:08X}"), (board, read[line])


def test_the_status_chip_is_the_status_of_the_machine_the_panes_show(
        live_server, monkeypatch, tmp_path):
    """The board's after a load, a run's tick and a step, and the 8086's own
    once a sample is loaded -- here halted, which no board ever says."""
    assert call(live_server, "/api/load", {"hex": "F4"})[0] == 200
    call(live_server, "/api/run", {"steps": 2})
    status, i8086 = call(live_server, "/api/state?at=0&len=1")
    assert (status, i8086["status"]) == (200, "halted")

    for board, path, base, core, step in BOARDS:
        running, faulted, _ = states(live_server, monkeypatch, board, path,
                                     base, core, step, "get_regs")
        assert (running["status"], faulted["status"]) == ("running", "faulted")
        for ended in (faulted, {**running, "status": "stopped"}):
            seen = page(tmp_path, CHIP, {"board": board, "running": running,
                                         "ended": ended, "i8086": i8086})
            word = ended["status"]
            *redraws, taken = seen
            assert len(redraws) == 3, seen
            for told in redraws:
                assert told["before"] == [board, "running", "running"], told
                assert told["after"] == [board, word, word], told
            assert taken["after"] == ["i8086", "halted", "halted"], taken
