---
id: OH-626
title: Two 8086 Steps answered out of order leave the older state drawn
status: in-progress
priority: P2
owner: worker/oh-626
created: '2026-12-25'
---

Raised by OH-624's reviewer by reading, and then run on 2026-12-25 in the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server. It is the same with and without OH-624's fix.

Press the 8086's Step, and press it again while the first press waits for its /api/state. When the second state arrives first and the first one last, the page draws the second and then the first over it: the probe showed 4 steps, then 2 steps with the older registers. The panes then show a state the 8086 has already left, until the next redraw. The Address box and the end of a run ask through the same refresh, so by reading they can do the same.

refresh in emulator.js draws whatever answer arrives, and asks only whether the panes are the 8086's. Numbering each question and dropping an answer older than one already drawn would do.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-624, whose patch changes refresh. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses the 8086's Step twice with the first press's state held back, lets it go last, and finds the second's registers and count still drawn, and fails without the fix.

**Note 2026-12-25:** Handed back unstarted by a batch run: the fix needs webui/static/emulator.js, which OH-536 (in-progress) still claims, and it goes in after OH-624, which is blocked on the same ticket. No code or test was changed. Set to P2 as a skipped ticket; hand it out again once OH-536 is done and OH-624 has landed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-624's local branch oh-624-owner (2ef4fcbb), which waits for the same file.

## Milestones

- [ ] 1. A test presses the 8086's Step twice with the first press's state held back, lets it go last, and finds the second's registers and count still drawn. It fails without the fix.
- [ ] 2. The same holds for a new address typed while an older state is out, and a run whose own state is overtaken that way goes on to its end without an error.
- [ ] 3. An older answer is still drawn when no later one has been, so a later question that is refused loses nothing.
- [ ] 4. The whole of tests/webui passes over OH-624's nine patches on current master, or fails only where that fails without this change.
- [ ] 5. An opus reviewer who did not write it approves the change.
