---
id: OH-657
title: An ended 8086 run's late answer clears the next run's error
status: in-progress
priority: P2
owner: worker/oh-657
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

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-650-owner with OH-652's patch over it; both wait for the same file.

## Milestones

- [ ] 1. A test ends a run with Escape while its burst is out, starts another whose burst is refused, lets the first burst go, and finds the refusal still on the detail line. It fails without the fix.
- [ ] 2. A test finds that a later press that is taken clears that refusal.
- [ ] 3. In a real Chromium on the served page, the refusal is still up after the ended run's late answer, and is not without the fix.
- [ ] 4. The whole of tests/webui passes over OH-650's and OH-652's patches and the ones under them, or fails only where that fails without this change.
- [ ] 5. The waiting patches of OH-455, OH-471, OH-591 and OH-655 still go on over it, or their conflicts are named in this ticket.
- [ ] 6. An opus reviewer who did not write it approves the change.
