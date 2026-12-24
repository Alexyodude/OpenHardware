---
id: OH-485
title: A board loaded elsewhere is painted on this page's drawn board until the pins
  are fetched again
status: open
priority: P2
created: '2026-12-24'
touches:
- webui/static/board3d-panel.js
---

Found while fixing OH-479, by reading the code; not reproduced. levels() in webui/static/board3d-panel.js paints a state poll on the drawn board when read_levels, taken at the last /api/board/pins fetch, is true. /api/board/state carries no board identity, so where the session's board changes without this page fetching again (a load from a second tab, or the picker changed while a load is in flight, until the reload at the end of that load) the new board's levels are painted by pin name, solved and posted in the old board's name, and POST /api/board/drive answers 400. A fix would have the state name its board and levels() compare it with the drawn one; webui/static/emulator.js hands only state.pins and state.devices to levels(). Acceptance: a test shows a state poll of another board posts nothing for a drawn board whose pins were fetched while it ran.

**Note 2026-12-24:** The fix also needs webui/emulator_server.py, which OH-161 claims, so it is not in this ticket's touches. Take it after OH-161 is done.

**Note 2026-12-24:** Waits for OH-161: the fix needs webui/static/emulator.js, and likely webui/emulator_server.py, which OH-161 claims, so the claim check refuses them here. Add them with `tickets.py set OH-485 --touch` once OH-161 is done.

**Note 2026-12-24:** Skipped by batch-oh-485 and set open at P2. The fix needs webui/static/emulator.js, which OH-161 (in progress) still claims on origin/master. It does not need webui/emulator_server.py: BoardSession.state() in webui/api.py already answers 'board', so emulator.js passing state.board to levels(), and levels() in webui/static/board3d-panel.js comparing it with layout.board, is the whole change (read, not built or tested). Nothing was changed. Take it once OH-161 gives emulator.js up.

**Note 2026-12-24:** Correction to the note above, from this batch's reviewer. emulator.js is what the fix this ticket proposes needs. Another route stays inside webui/static/board3d-panel.js: levels() re-asks /api/board/pins for the drawn board on every state poll and paints only while read_levels is true. It was not built or tested, and was left as a design choice: one more request per poll, a paint that comes later, and a narrow race that stays. With either route, devices needs the same guard as pins: levels() takes it before any check, and askForTheState() takes it from a state without asking which board sent it.
