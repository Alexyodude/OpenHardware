---
id: OH-660
title: The 8086's Load leaves Stop on when the state after it is refused
status: in-progress
priority: P2
owner: worker/oh-660
created: '2026-12-25'
---

Found by OH-651's reviewer, and reproduced on 2026-12-25 in a copy of the probe of tests/webui/test_refused_state_load.py, over the thirteen patches under OH-651 and its own. The reviewer found it without OH-651's patch too.

Press the 8086's Load, with nothing running or with a board loaded, and have the /api/state fetched after it refused. Stop is then left on, with nothing for it to stop, until the next state is drawn. `showMachine("i8086")` in webui/static/emulator.js turns all five of the 8086's controls on, and leaves it to the next redraw to turn Stop off, which a refused state never does. Pressing Stop there does nothing, so the harm is a button that says something is running.

Step and Run are on there too, which is right: the program did load.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-651, which adds tests to the same file. No claim is made here, because the claim check allows a file one open ticket. Not tried: have `showMachine` turn Stop on only while `running` is set.

Done when a test presses Load with nothing running, and again over a board, has the state after it refused, and finds Stop off and Step and Run on each time; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-660 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). No claim is made and nothing is written for it. On master, showMachine still turns Stop on with the other four of the 8086's controls; it goes in after OH-651, as the body says.

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branches of the patches that wait for the same file.

## Milestones

- [ ] 1. A test presses the 8086's Load with nothing running, has the state after it refused, and finds Stop off and Step and Run on. It fails without the fix.
- [ ] 2. The same over a loaded board. It fails without the fix.
- [ ] 3. A test presses Load during a run, has the state after it refused, and finds Stop still on, so the run can be stopped.
- [ ] 4. In a real Chromium on the served page, Stop is off after such a Load, and on without the fix.
- [ ] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
