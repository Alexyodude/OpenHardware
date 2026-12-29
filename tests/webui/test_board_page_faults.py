# OpenHardware - the board page draws a state whose registers could not be read.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`renderBoardState` on a state a host fault left without registers (OH-302).

Since OH-230 `/api/board/state` answers such a fault: no registers, no flags,
`pc: null`, and `faults` naming each section and why. The page looked its pc up
in the empty list, threw, and drew none of the sections that did arrive.

The replies are the server's own, with only the core's register read faked as
`test_board_state_fault.py` fakes it. The page's own functions draw them under
node, on a DOM that keeps what each element was given.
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


def drawn(tmp_path, board: str, *states: dict) -> list[dict]:
    """What the page shows after a Step answered with each state in turn, and
    last what is left once the 8086 has taken the panes back."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; the page's functions run under node")
    script = tmp_path / "page.js"
    # `hex` is the one helper of these the page declares as a const.
    hex_line = re.search(r"^const hex = .*$", EMULATOR_JS.read_text("utf-8"), re.M)
    script.write_text(PAGE + hex_line[0] + "\n" + page_functions() + DRAW,
                      encoding="utf-8")
    done = subprocess.run(
        [node, str(script)], capture_output=True, text=True, timeout=60,
        input=json.dumps({"board": board, "replies": states}))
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
