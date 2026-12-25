---
id: OH-667
title: An older state's failure replaces what a newer 8086 refusal says, and is then
  blanked
status: open
priority: P2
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
