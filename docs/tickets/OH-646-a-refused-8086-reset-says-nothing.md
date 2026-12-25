---
id: OH-646
title: A refused 8086 Reset says nothing
status: in-progress
priority: P2
owner: worker/oh-646
created: '2026-12-25'
---

Raised by OH-642's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server, over OH-642's patch.

Press the 8086's Reset and have /api/reset refused: the detail line stays empty, and the error is an unhandled rejection. By reading, it is the same when the reset is taken and the state asked for after it is refused. Step, Run, Load and the Address box all end in `.catch(report)`; the Reset button's handler in `wire` has none.

It also leaves a comment of OH-642's not quite true. `refused` is the question refused last, whose error the detail line has, but a Reset's refused state writes no error. An older state drawn after it then keeps whatever the line said before.

Report it as the others do. The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-642. No claim is made here, because the claim check allows a file one open ticket.

Done when a test refuses the 8086's Reset, and then only its state, and finds the reason on the detail line both times, and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by the batch-oh-646 hand-out, with nothing written. The fix is in webui/static/emulator.js, which OH-536 (in-progress) still claims, and the batch rule skips a ticket whose file another open ticket holds; hence P2. It can be taken once that claim is off the file and OH-642's patch (local branch oh-642-owner) is in. The Reset handler on master f16f2437 still has no .catch(report).

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-642's local branch oh-642-owner (d98574aa), which waits for the same file.

## Milestones

- [ ] 1. A test refuses the 8086's Reset and finds the reason on the detail line, with the panes as they were. It fails without the fix.
- [ ] 2. A test takes the Reset, refuses only the state asked for after it, and finds the reason on the detail line. It fails without the fix.
- [ ] 3. An older state drawn after that refused state leaves the reason on the line, and the next Reset taken clears it.
- [ ] 4. In a real Chromium on the served page, a refused Reset shows its reason and leaves no unhandled rejection.
- [ ] 5. The whole of tests/webui passes over OH-642's eleven patches on current master, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
