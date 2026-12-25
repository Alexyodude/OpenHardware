---
id: OH-595
title: Pressing Stop just after Step starts the board again
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-557's reviewer and seen again by its worker, in a probe that runs the page's own webui/static/emulator.js against a fake server. Press Run, then Step while a tick is still out, then the Run button while it still says Stop. The Step has already stopped the clock, so runLoadedBoard finds no clock running and takes the press as Run: once the tick lands, the board runs again, although the button said Stop when it was pressed. It is the same before and after OH-557.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-557, whose patch changes the same lines. The probe in tests/webui/test_refused_state_load.py, in those patches, already holds a tick back and presses the buttons.

Done when a test presses Run, then Step with a tick held back, then the button while it says Stop, lets the tick go, and the board is not running and the button says Run.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. The fix needs webui/static/emulator.js, which OH-536 (in progress) claims, read with tickets owner today, and it also says to go in after OH-557, which is still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
