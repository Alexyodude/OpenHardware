---
id: OH-642
title: An older 8086 question refused late writes its error over a newer state and
  ends a run
status: in-progress
priority: P2
owner: worker/oh-642
created: '2026-12-25'
---

Raised by OH-626's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server. It is about errors, which OH-626's fix leaves as they were: that fix drops an older 8086 state that arrives after a newer one was drawn.

Three cases, all seen:

- Press the 8086's Step, type an address while its /api/state is out, and have that older request refused after the address has been drawn. The panes are right, but the detail line says 'state refused'.
- The same with Run instead of Step: the run also ends, though the 8086 was still running and the newer state had been drawn.
- Press Step, type an address whose state is refused, and let the Step's older state arrive last. It is rightly drawn, but it clears the refusal's message, so nothing says why the address typed is not shown.

What to do in the second case is a choice: a run that cannot read a state may be right to stop. Then the line should say so once, and not be read as being about the address.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-626, whose patch numbers the questions refresh asks. No claim is made here, because the claim check allows a file one open ticket.

Done when a test holds a Step's and a Run's state, draws a newer one, refuses the older, and finds no error about a state nobody needs any more; and when a refused address still has its message after an older state is drawn. Each fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped in the OH-642/OH-643 batch: the fix needs webui/static/emulator.js, which OH-536 (in-progress) claims today, and it goes in after OH-626's patch in that file's queue. Take it once OH-536 is done and the queue ahead of it has landed. Nothing was changed or tried here.

**Note 2026-12-25:** Taken again. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-626's local branch oh-626-owner (42bdeff1), which waits for the same file.

## Milestones

- [ ] 1. A test holds the state a Step asked for, draws a newer one, refuses the older, and finds no error and the newer state still up. It fails without the fix.
- [ ] 2. The same with a Run: it goes on, as the newer state says the 8086 does, and ends by itself without an error. It fails without the fix.
- [ ] 3. A refused address still has its message after an older state is drawn, and a state asked for later clears it. The first half fails without the fix.
- [ ] 4. A state refused with nothing newer drawn still says so, and still ends a run.
- [ ] 5. The whole of tests/webui passes over OH-626's ten patches on current master, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
