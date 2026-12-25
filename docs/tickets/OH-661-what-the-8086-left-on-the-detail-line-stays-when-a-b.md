---
id: OH-661
title: What the 8086 left on the detail line stays when a board takes the panes
status: open
priority: P2
created: '2026-12-25'
---

Raised by OH-653's reviewer, who ran it on 2026-12-25 in the probe of tests/webui/test_refused_state_load.py, over OH-653's patch and over the patches under it, with the same result.

Press the 8086's Reset, then a board's Load. While the board's load, or the state asked for after it, is still out, have the Reset refused. The 8086 is still shown, so the reason goes on the detail line, as it should. Then let the board come up: 'reset refused' stays on the line, now the board's. The same is left where an 8086 Load is refused over one board and a second board is then loaded.

`renderBoardState` in webui/static/emulator.js never writes the detail line, so whatever was there stays. Clearing it in `showMachine` alone is not the answer: an 8086 Load pressed after the board's, and refused before that board is up, would lose its reason, which OH-653's tests want said.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-653. No claim is made here, because the claim check allows a file one open ticket.

Done when a test has a Reset refused while a board is loading, lets the board come up, and finds the detail line empty, while an 8086 Load pressed after the board's keeps its reason, and fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Skipped by batch-oh-661 and set open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). showMachine, renderBoardState and every write of the detail line are in that file. No claim is made and nothing is written for it. It still goes in after OH-653, as the body says.
