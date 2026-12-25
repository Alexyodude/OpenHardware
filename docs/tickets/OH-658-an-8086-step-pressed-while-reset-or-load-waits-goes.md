---
id: OH-658
title: An 8086 Step pressed while Reset or Load waits goes ahead of it
status: in-progress
priority: P2
owner: worker/oh-658
created: '2026-12-25'
---

Found by OH-650's reviewer by reading, over OH-650's patch in webui/static/emulator.js.

Since OH-650 the 8086's Reset and Load wait for every press before them. A Step or an address does not wait for them. So with a run's burst out, Reset and then Step are asked for as step, reset: the Step acts on the machine the Reset was meant to replace, and the Reset undoes it. It takes two presses within one burst, which is milliseconds on this server. Run, Load, Run and Run, Reset, Run are not part of this: OH-652's patch mends those.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-650 and OH-652. No claim is made here, because the claim check allows a file one open ticket.

Done when a test holds a run's burst, presses Reset and then Step, and Load and then Step, and finds the Step asked for after the Reset or the Load; and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-658 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. Master's own reset listener still posts at once, without waiting, so what is described here arrives with OH-650's patch; it goes in after OH-650 and OH-652, as the body says.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-650-owner with OH-652's patch over it; both wait for the same file.

## Milestones

- [ ] 1. A test holds a run's burst, presses Reset and then Step, and finds the Step asked for after the Reset. It fails without the fix.
- [ ] 2. The same test passes for Load and then Step, and fails without the fix.
- [ ] 3. A test has the waiting Reset, and then the Load, refused, and finds that the Step behind it steps nothing and the reason is still on the detail line, and that a Step pressed after that is taken.
- [ ] 4. A test finds that a Step pressed during a run, with no Reset or Load out, still steps at once.
- [ ] 5. In a real Chromium on the served page, Run, Reset, Step leaves the 8086 one step on from its reset, and does not without the fix.
- [ ] 6. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [ ] 7. An opus reviewer who did not write it approves the change.
