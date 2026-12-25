---
id: OH-656
title: An 8086 run can mark registers against the last run's or Reset's snapshot
status: in-progress
priority: P2
owner: worker/oh-656
created: '2026-12-25'
---

Found by OH-652's reviewer, and reproduced on 2026-12-25 in a copy of the probe of tests/webui/test_run_loops.py, over OH-652's patch and again with OH-650's under it. The reviewer found it without OH-652's patch too.

`runContinuously` in webui/static/emulator.js clears `previous` as it starts, so that no register is marked as moved during a run. The last redraw of an ended run, and Reset's, set `previous` when their state is answered. When Run is pressed while that state is still out, it is set after the new run cleared it, and from its next redraw on every register that differs from that snapshot stays marked for the whole run.

Two ways there: Run, Escape, the burst and its redraw answered, Run pressed while the ended run's last /api/state is out; and Reset, then Run before Reset's state is answered.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-652. No claim is made here, because the claim check allows a file one open ticket. The reviewer's suggestion, not tried: set `previous` after a redraw only while nothing is running.

Done when a test plays both ways and finds no register marked in the new run; that a Step after a run still marks what it moved; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-656 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (lent by OH-161; checked with tickets.py owner). Nothing is claimed or written. It goes in after OH-652, whose patch is on the local branch oh-652-owner and has not landed.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-652's local branch, which waits for the same file.

## Milestones

- [ ] 1. A test presses Run while the ended run's last state is out, and finds no register marked in the new run. It fails without the fix.
- [ ] 2. A test presses Reset, then Run before Reset's state is answered, and finds no register marked in the new run. It fails without the fix.
- [ ] 3. A test finds that a Step after a run marks what it moved, and only that.
- [ ] 4. In a real Chromium on the served page, both ways mark registers without the fix and none with it.
- [ ] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
