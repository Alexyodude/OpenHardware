---
id: OH-624
title: A board Load pressed just after the 8086's can lose the panes to it
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-596's reviewer, who ran both in the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server. Both are the same before and after OH-596, which settles only an 8086 Load pressed after a board's.

First: press the 8086's Load, then a board Load while the 8086's answer is out. The board is drawn, and then the 8086's answer arrives and draws the 8086 over it, so the machine shown is not the one asked for last.

Second: press the 8086's Load, and once /api/load has answered but /api/state has not, press a board Load. The board is drawn, and then the state arrives: the 8086's registers and count are written into panes that are the board's, and the 8086's Step is on. refresh in emulator.js checks who has the panes only before it asks; asking again once the answer is here fixed it when the reviewer tried it.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-596, whose patch changes loadSelected.

Done when a test presses the 8086's Load with its answer held back, and again with its state held back, then each board Load and Build, lets the answer go, and the panes, the count and the buttons are the board's.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
