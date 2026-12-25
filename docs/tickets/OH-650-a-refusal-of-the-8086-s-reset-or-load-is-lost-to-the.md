---
id: OH-650
title: A refusal of the 8086's Reset or Load is lost to the run still going
status: in-progress
priority: P2
owner: worker/oh-650
created: '2026-12-25'
---

Seen in Chromium on 2026-12-25 on the served page, over OH-646's patch, with the refusals made by Playwright and /api/run answered half a second late.

Press the 8086's Run, and while a burst is out press Reset and have /api/reset refused. The reason comes up on the detail line, and the burst's own state, asked for after it, clears it. The same with the 8086's Load and a refused /api/load. With no run going, both reasons stay up.

`renderStatus` writes the detail line from every state drawn. `refused`, which since OH-642 keeps a refused state's message over an older answer, does not help: the refusal is not a state's, and the run's state is the newer one. Reset has also told the run to stop by then, so nothing after it brings the reason back.

What to do is a choice. Either Reset and Load wait for the run to end before they ask, as the board's Load does with `stopBoardClock`, or the line keeps a pressed button's error until the next press. Whether a Load that is refused should end the run is part of it; today it does not.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-646. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses Reset, and then Load, while a run's burst is out, has each refused, lets the burst go, and finds the reason still on the detail line, and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-647's local branch and OH-646's patch, which wait for the same file.

## Milestones

- [ ] 1. A test presses the 8086's Reset while a run's burst is out, has /api/reset refused, lets the burst go, and finds the reason still on the detail line. It fails without the fix.
- [ ] 2. The same test passes for the 8086's Load and a refused /api/load, and fails without the fix.
- [ ] 3. A test finds that the kept reason goes at the next press that is taken, so that it does not stand under a machine that has moved on.
- [ ] 4. In a real Chromium on the served page, both reasons are still up after the held burst's state is drawn, and neither is without the fix.
- [ ] 5. The whole of tests/webui passes over OH-646's and OH-647's patches and the ones under them, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
