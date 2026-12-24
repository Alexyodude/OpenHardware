---
id: OH-485
title: A board loaded elsewhere is painted on this page's drawn board until the pins
  are fetched again
status: in-progress
priority: P3
owner: worker/batch-oh-485
created: '2026-12-24'
touches:
- webui/static/board3d-panel.js
---

Found while fixing OH-479, by reading the code; not reproduced. levels() in webui/static/board3d-panel.js paints a state poll on the drawn board when read_levels, taken at the last /api/board/pins fetch, is true. /api/board/state carries no board identity, so where the session's board changes without this page fetching again (a load from a second tab, or the picker changed while a load is in flight, until the reload at the end of that load) the new board's levels are painted by pin name, solved and posted in the old board's name, and POST /api/board/drive answers 400. A fix would have the state name its board and levels() compare it with the drawn one; webui/static/emulator.js hands only state.pins and state.devices to levels(). Acceptance: a test shows a state poll of another board posts nothing for a drawn board whose pins were fetched while it ran.

**Note 2026-12-24:** The fix also needs webui/emulator_server.py, which OH-161 claims, so it is not in this ticket's touches. Take it after OH-161 is done.

**Note 2026-12-24:** Waits for OH-161: the fix needs webui/static/emulator.js, and likely webui/emulator_server.py, which OH-161 claims, so the claim check refuses them here. Add them with `tickets.py set OH-485 --touch` once OH-161 is done.
