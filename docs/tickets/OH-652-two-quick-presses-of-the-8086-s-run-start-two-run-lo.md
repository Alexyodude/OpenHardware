---
id: OH-652
title: Two quick presses of the 8086's Run start two run loops
status: in-progress
priority: P2
owner: worker/oh-652
created: '2026-12-25'
---

Found by OH-647's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, over OH-647's patch.

Run is disabled only by `renderStatus`, at the first redraw after the first burst has been answered. Pressed twice before that, by a double click or by F5 or r twice, it starts `runContinuously` in webui/static/emulator.js twice. In the probe, two presses at once asked for /api/run twice, and both loops went on asking after the first redraw. So the 8086 gets two bursts for each redraw, and the first loop to end clears `running` for the other.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-647. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses Run twice before the first burst is answered, and finds one loop asking for /api/run; that Run can be pressed again once that run has ended; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-652 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. It waits for that claim, and goes in after OH-647.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-649's local branch, which holds OH-647's patch and waits for the same file.

## Milestones

- [ ] 1. A test presses Run twice before the first burst is answered, and finds one loop asking for /api/run. It fails without the fix.
- [ ] 2. A test finds that Run can be pressed again once that run has ended.
- [ ] 3. A test ends a run while its burst is out, presses Run again, and finds that the old loop asks for nothing more and does not end the new one. It fails without the fix.
- [ ] 4. In a real Chromium on the served page, a double click on Run asks for one burst at a time, and two without the fix.
- [ ] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
