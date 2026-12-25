---
id: OH-595
title: Pressing Stop just after Step starts the board again
status: in-progress
priority: P2
owner: worker/oh-595
created: '2026-12-25'
---

Found by OH-557's reviewer and seen again by its worker, in a probe that runs the page's own webui/static/emulator.js against a fake server. Press Run, then Step while a tick is still out, then the Run button while it still says Stop. The Step has already stopped the clock, so runLoadedBoard finds no clock running and takes the press as Run: once the tick lands, the board runs again, although the button said Stop when it was pressed. It is the same before and after OH-557.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-557, whose patch changes the same lines. The probe in tests/webui/test_refused_state_load.py, in those patches, already holds a tick back and presses the buttons.

Done when a test presses Run, then Step with a tick held back, then the button while it says Stop, lets the tick go, and the board is not running and the button says Run.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. The fix needs webui/static/emulator.js, which OH-536 (in progress) claims, read with tickets owner today, and it also says to go in after OH-557, which is still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-557's local branch oh-557-owner (5e1f0699), which waits for the same file.

## Milestones

- [ ] 1. A test presses Run, then Step with a tick held back, then the button while it says Stop, lets the tick go, and finds the board not running and the button saying Run. It fails without the fix.
- [ ] 2. The same press after Run and the 8086's own Load does not start the board again, by a test that fails without the fix.
- [ ] 3. Run pressed while it says Run, with a Step still out, still starts the board, and Run, Stop, Run behind one held tick still makes one clock: OH-557's and OH-549's tests pass unchanged.
- [ ] 4. The whole of tests/webui passes over OH-557's branch, or fails only where that branch fails without this change.
- [ ] 5. An opus reviewer who did not write it approves the change.
