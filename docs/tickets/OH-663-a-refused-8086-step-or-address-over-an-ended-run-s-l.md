---
id: OH-663
title: A refused 8086 Step or address over an ended run's late answer loses its reason
status: open
priority: P2
created: '2026-12-26'
---

Found by OH-657's reviewer, and reproduced on 2026-12-26 in a copy of the probe of tests/webui/test_refused_state_load.py, over OH-657's patch, with each of the three ways the probe loads a board.

Press Run in webui/static/emulator.js's page and end it with Escape while its burst is out. Then press Step, or change the memory address, and have it refused. The detail line says why. Then the run's burst is answered, its redraw is the newest, and it blanks the detail line. So the refusal is gone before it can be read.

Since OH-650 the 8086's Reset and Load wait for the presses before them, and since OH-657 so does Run. A Step and an address do not. OH-658 is to have a Step wait for a Reset or a Load that is out, but not for a burst, because a Step pressed during a run steps at once (OH-662 is about that). So this needs its own answer: for example, wait only for a run that has already ended, or have an ended run's last redraw leave a newer refusal alone.

The reviewer also saw that a Step pressed during a run can blank that run's own refusal. I did not run that one.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-657, whose patch is in its ticket and on the local branch oh-657-owner. No claim is made here, because the claim check allows a file one open ticket.

Done when a test ends a run with Escape while its burst is out, has a Step and then an address refused, lets the burst go, and finds the refusal still on the detail line; that a later press that is taken still clears it; and that it fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
