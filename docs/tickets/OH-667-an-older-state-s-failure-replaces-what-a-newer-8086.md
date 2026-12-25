---
id: OH-667
title: An older state's failure replaces what a newer 8086 refusal says, and is then
  blanked
status: in-progress
priority: P2
owner: worker/oh-667
created: '2026-12-26'
---

Found by OH-664 and played with the probe of tests/webui/test_run_loops.py on 2026-12-26, over OH-664's patch.

On the 8086, `refresh` in webui/static/emulator.js numbers the states it asks for, and OH-642 keeps a refusal's reason from the answer of an older one. An older one's failure is not kept from it. Press Run, then Reset, and let the run's burst be answered. While the state the run ends on is out, type 0300 and then 0310. Then the run's state is answered and the Reset refused, the state for 0300 fails, and the state for 0310 is answered. The detail line reads "reset refused", then the failure of 0300, then nothing, so why the Reset was refused is lost.

By reading: `refresh` sets `refused = question` on a failure even where `question` is lower than `refused`, which moves `refused` back, and throws, so `report` writes the older error over the newer.

It takes a refusal and a failure of the server together within milliseconds, so it is rare.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-664. No claim is made here, because the claim check allows a file one open ticket.

Done when a test plays the order above and finds "reset refused" still shown at the end, and fails without the fix.

**Note 2026-12-26:** Skipped, nothing written: the fix is in `refresh` of webui/static/emulator.js, which OH-536 still claims (in progress on 2026-12-26). Once OH-536 is done: claim webui/static/emulator.js and tests/webui/test_run_loops.py and put the queued OH-664 patch in first (branch `oh-664-owner`, 196bc523). There the catch in `refresh` still sets `refused = question` and throws where `question` is lower than `refused`: such a failure should neither move `refused` back nor reach `report`. `runContinuously` reads the status of what `refresh` returns, and `latest` is unset until a state has been drawn.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-664-owner, which holds the earlier patches waiting for the same file.

## Milestones

- [ ] 1. A test plays the order above, for a refused Reset and a refused Load, and finds the reason still on the detail line at the end. It fails without the fix.
- [ ] 2. A test finds that of two addresses whose states both fail, the newer one's failure stays, whichever fails last. It fails without the fix.
- [ ] 3. A test finds that a run whose state fails after a newer address's still ends, and that the detail line says why.
- [ ] 4. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [ ] 5. The other patches waiting for the same file still go on over it, or their conflicts are named in this ticket.
- [ ] 6. A reviewer who did not write it approves the change.
