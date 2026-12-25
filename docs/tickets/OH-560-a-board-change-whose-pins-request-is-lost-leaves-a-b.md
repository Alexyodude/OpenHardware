---
id: OH-560
title: A board change whose pins request is lost leaves a blank panel that says nothing
status: done
priority: P3
owner: worker/batch-oh-560
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
---

Found by the final review of OH-541, read in the code. Since OH-541, picking another board clears the canvas, the pin table and the note before the new board's pins are asked for. If that request is lost, reload in webui/static/board3d-panel.js logs to the console and returns, so all three stay empty. A running board is asked again by the next poll, but a stopped board is not polled until Step, Run or another pick. Done when the panel says the pins could not be fetched, with a test, and the sentence goes when they are.

**Note 2026-12-25:** The fix is in webui/static/board3d-panel.js and its test in tests/webui/test_bench_board_change.py. OH-556 (open) claims both, so the claim check refuses them here and touches is empty. Claim them once OH-556 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Landed: the note reads 'could not fetch the board's pins' until the pins come. OH-556 was done, so both files were claimed here.
