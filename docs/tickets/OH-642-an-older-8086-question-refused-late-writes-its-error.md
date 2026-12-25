---
id: OH-642
title: An older 8086 question refused late writes its error over a newer state and
  ends a run
status: open
priority: P2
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
