---
id: OH-652
title: Two quick presses of the 8086's Run start two run loops
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-647's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, over OH-647's patch.

Run is disabled only by `renderStatus`, at the first redraw after the first burst has been answered. Pressed twice before that, by a double click or by F5 or r twice, it starts `runContinuously` in webui/static/emulator.js twice. In the probe, two presses at once asked for /api/run twice, and both loops went on asking after the first redraw. So the 8086 gets two bursts for each redraw, and the first loop to end clears `running` for the other.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-647. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses Run twice before the first burst is answered, and finds one loop asking for /api/run; that Run can be pressed again once that run has ended; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-652 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. It waits for that claim, and goes in after OH-647.
