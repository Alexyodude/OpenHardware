---
id: OH-646
title: A refused 8086 Reset says nothing
status: open
priority: P2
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
