---
id: OH-485
title: A board loaded elsewhere is painted on this page's drawn board until the pins
  are fetched again
status: in-progress
priority: P2
owner: worker/oh-485
created: '2026-12-24'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
- tests/webui/test_board3d.py
---

Found while fixing OH-479, by reading the code; not reproduced. levels() in webui/static/board3d-panel.js paints a state poll on the drawn board when read_levels, taken at the last /api/board/pins fetch, is true. /api/board/state carries no board identity, so where the session's board changes without this page fetching again (a load from a second tab, or the picker changed while a load is in flight, until the reload at the end of that load) the new board's levels are painted by pin name, solved and posted in the old board's name, and POST /api/board/drive answers 400. A fix would have the state name its board and levels() compare it with the drawn one; webui/static/emulator.js hands only state.pins and state.devices to levels(). Acceptance: a test shows a state poll of another board posts nothing for a drawn board whose pins were fetched while it ran.

**Note 2026-12-24:** The fix also needs webui/emulator_server.py, which OH-161 claims, so it is not in this ticket's touches. Take it after OH-161 is done.

**Note 2026-12-24:** Waits for OH-161: the fix needs webui/static/emulator.js, and likely webui/emulator_server.py, which OH-161 claims, so the claim check refuses them here. Add them with `tickets.py set OH-485 --touch` once OH-161 is done.

**Note 2026-12-24:** Skipped by batch-oh-485 and set open at P2. The fix needs webui/static/emulator.js, which OH-161 (in progress) still claims on origin/master. It does not need webui/emulator_server.py: BoardSession.state() in webui/api.py already answers 'board', so emulator.js passing state.board to levels(), and levels() in webui/static/board3d-panel.js comparing it with layout.board, is the whole change (read, not built or tested). Nothing was changed. Take it once OH-161 gives emulator.js up.

**Note 2026-12-24:** Correction to the note above, from this batch's reviewer. emulator.js is what the fix this ticket proposes needs. Another route stays inside webui/static/board3d-panel.js: levels() re-asks /api/board/pins for the drawn board on every state poll and paints only while read_levels is true. It was not built or tested, and was left as a design choice: one more request per poll, a paint that comes later, and a narrow race that stays. With either route, devices needs the same guard as pins: levels() takes it before any check, and askForTheState() takes it from a state without asking which board sent it.

**Note 2026-12-25:** Taken again, by a route that needs none of OH-161's files. Printed from the running code: `/api/board/state` does name its board (`BoardSession.state()` answers `board`, with the pins and devices, under the server's one lock), so the statement above that it carries no board identity is wrong; what lacks it is the call in emulator.js. The plan: `levels()` takes a poll as a signal, reads the state itself and paints only when `state.board` is the drawn board. `askForTheState()` goes through the same read. Comparing pin names instead was tried first and cannot work: 40 boards have 30 different sets of names, and eight XIAO `-DIP` boards share one.

## Milestones

- [x] A test in tests/webui/test_bench_board_change.py draws a board, fetches its pins while the session runs it, moves the session to another board, and sees a state poll post nothing; it fails on the panel before the change.
- [x] A test shows the device lines of the drawn board never repeat what another board's session served, for a state poll and for the read after a temperature change; it fails on the panel before the change.
- [x] The tests that a poll of the board the session does run still paints and posts pass, with devices and PWM duties read from the same state.
- [x] No comment in webui/static/board3d-panel.js or tests/webui/test_board3d.py says the state carries no board identity.
- [x] tests/webui and every checker of tools/checkall.py that can run here pass on the change rebased onto origin/master.

**Note 2026-12-25:** Built. `levels()` in webui/static/board3d-panel.js takes no arguments now: a poll is a signal, the panel reads `/api/board/state` itself, and it paints pads, duties and device lines only when `state.board` is the drawn board. `askForTheState()` uses the same read, and an answer older than the last painted is dropped. Run against the panel as it was, seven of the tests in tests/webui/test_board3d.py and tests/webui/test_bench_board_change.py fail, the acceptance test among them with a post for the Adafruit Feather ESP32-C6 where none is due. The cost is one more GET per poll: `BoardSession.state()` took 0.10 ms and 3606 bytes in-process on one machine, and its cost in the in-page (Pyodide) build was not measured.

**Note 2026-12-25:** Left for others, because OH-161 claims the files. (1) emulator.js handing over the whole state would remove the extra request. (2) The comment near line 671 of webui/emulator_server.py still says the state carries no board identity, which is untrue. (3) Two comments of emulator.js are no longer true of the pin panel: `onTick`'s, near line 1057, that a tick waits for the whole repaint, and the one near line 1228 that `devices` rides the same poll. (4) This server sends no `duties`, so the PWM test covers the panel only. OH-437's and OH-471's waiting patches pass `state.duties` and `state.pull_ups` as arguments of `levels()` and assert its old signature: the panel ignores arguments now, so both must take theirs from the state the panel reads.
