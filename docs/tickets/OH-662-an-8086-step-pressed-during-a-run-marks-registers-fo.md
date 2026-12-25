---
id: OH-662
title: An 8086 Step pressed during a run marks registers for the rest of the run
status: in-progress
priority: P2
owner: worker/oh-662
created: '2026-12-26'
---

Found while OH-656 was fixed, and reproduced on 2026-12-25 with the probe of tests/webui/test_run_loops.py on oh-656-owner. It happens with and without OH-656's patch, and with OH-657's over it.

`stepOnce` in webui/static/emulator.js keeps the registers before a Step in `previous`, for the registers to be marked against. Step stays enabled while a run goes. A Step pressed during a run therefore sets `previous` after the run cleared it, and each later redraw of that run marks every register that differs from that moment. A run is meant to mark nothing.

Shown: Run, one burst answered, Step, then more bursts answered. `bx`, which the Step moved, is marked at once, and `ax`, which the run moves, from the next redraw to the end of the run and after it. OH-656's patch makes the marks last longer: without it, a redraw after the run has ended, such as a change of the memory address, clears them; with it they stay until the next Step, Run, Reset or Load (OH-656's reviewer found this, and the probe shows it).

A Step whose state is still out when Run is pressed is not part of this: OH-657's patch makes Run wait for it, and the probe finds the mark gone there after the new run's first redraw.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-656. No claim is made here, because the claim check allows a file one open ticket. Whether Step should be off during a run, or should leave nothing to mark against, is not decided. OH-658 is about when a Step is asked for, and may touch the same lines.

Done when a test presses Step during a run and finds no register marked in the run's later redraws; that a Step after the run still marks what it moved; and that it fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-656-owner, which waits for the same file.

## Milestones

- [ ] 1. A test presses Step during a run and finds no register marked in the run's later redraws, nor after the run has ended. It fails without the fix.
- [ ] 2. A test finds that a Step after that run still marks what it moved, and only that.
- [ ] 3. In a real Chromium on the served page, a Step during a run leaves marks in the run's later redraws without the fix and none with it.
- [ ] 4. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [ ] 5. The other waiting patches for the file still go on with this one, or their conflicts are named in this ticket.
- [ ] 6. An opus reviewer who did not write it approves the change.
