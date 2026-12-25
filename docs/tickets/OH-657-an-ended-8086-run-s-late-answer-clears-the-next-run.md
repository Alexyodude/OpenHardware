---
id: OH-657
title: An ended 8086 run's late answer clears the next run's error
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-652's reviewer, and reproduced on 2026-12-25 in a copy of the probe of tests/webui/test_run_loops.py, over OH-652's patch and again with OH-650's under it. The reviewer found it without OH-652's patch too.

Press Run in webui/static/emulator.js's page, end it with Escape while its burst is out, and press Run again. The second run's burst is refused and the detail line says why. Then the first run's burst is answered, its redraw is the newest, and it blanks the detail line. So the refusal is gone before it can be read, and nothing says why the run ended.

OH-650 makes Reset and Load wait for the presses before them, for the same reason; Run does not wait.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-650 and OH-652. No claim is made here, because the claim check allows a file one open ticket.

Done when a test plays that order and finds the refusal still on the detail line; that a later press still clears it; and that it fails without the fix.

**Note 2026-12-25:** Skipped by batch-oh-656 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (lent by OH-161; checked with tickets.py owner). Nothing is claimed or written. It goes in after OH-650 and OH-652, whose patches are on the local branches oh-650-owner and oh-652-owner and have not landed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
