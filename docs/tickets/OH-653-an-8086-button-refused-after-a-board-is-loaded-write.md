---
id: OH-653
title: An 8086 button refused after a board is loaded writes its error on the board's
  line
status: in-progress
priority: P2
owner: worker/oh-653
created: '2026-12-25'
---

Raised by OH-646's reviewer, who ran it on 2026-12-25 in the probe of tests/webui/test_refused_state_load.py, over OH-646's patch.

Press the 8086's Reset, load a board while /api/reset is still out, and have the Reset refused. 'reset refused' then comes up on the board's detail line, though the panes are the board's and the 8086 is not shown. Before OH-646 nothing came up, because a refused Reset said nothing at all. By reading, a refused /api/step or /api/run does the same, and did before.

`report` in webui/static/emulator.js writes to the detail line whoever has the panes. OH-642 already drops a refused 8086 state once a board has them; the button's own request is what is left. Fix it for all the 8086's buttons at once.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-646. No claim is made here, because the claim check allows a file one open ticket.

Done when a test holds the 8086's Reset, Step and Run requests in turn, loads a board, refuses each, and finds the board's detail line as it was, and fails without the fix.

**Note 2026-12-25:** Skipped by batch-oh-652 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. It waits for that claim, and goes in after OH-646.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-650's local branch oh-650-owner, which holds OH-646's patch and sends every 8086 button through one function.

## Milestones

- [ ] 1. A test holds the 8086's Reset, Step and Run requests in turn, loads a board, refuses each, and finds the board's detail line as it was. It fails without the fix.
- [ ] 2. The same holds for the 8086's Load and Address, pressed before the board's Load.
- [ ] 3. A test finds that the 8086's Load refused still says why when it was pressed after the board's, whether the board had loaded by then or not.
- [ ] 4. In a real Chromium on the served page, a Reset refused after a board has loaded leaves the board's detail line as it was, and does not without the fix.
- [ ] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
