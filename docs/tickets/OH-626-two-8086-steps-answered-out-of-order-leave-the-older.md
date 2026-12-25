---
id: OH-626
title: Two 8086 Steps answered out of order leave the older state drawn
status: open
priority: P3
created: '2026-12-25'
---

Raised by OH-624's reviewer by reading, and then run on 2026-12-25 in the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server. It is the same with and without OH-624's fix.

Press the 8086's Step, and press it again while the first press waits for its /api/state. When the second state arrives first and the first one last, the page draws the second and then the first over it: the probe showed 4 steps, then 2 steps with the older registers. The panes then show a state the 8086 has already left, until the next redraw. The Address box and the end of a run ask through the same refresh, so by reading they can do the same.

refresh in emulator.js draws whatever answer arrives, and asks only whether the panes are the 8086's. Numbering each question and dropping an answer older than one already drawn would do.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-624, whose patch changes refresh. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses the 8086's Step twice with the first press's state held back, lets it go last, and finds the second's registers and count still drawn, and fails without the fix.
