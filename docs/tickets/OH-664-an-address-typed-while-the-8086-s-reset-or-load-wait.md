---
id: OH-664
title: An address typed while the 8086's Reset or Load waits is overwritten or clears
  its refusal
status: open
priority: P2
created: '2026-12-26'
---

Found by OH-658's critic by reading, and reproduced on 2026-12-26 with the probe of tests/webui/test_run_loops.py. Both happen with and without OH-658's patch, over OH-650's.

Since OH-650 the 8086's Reset and Load wait for every press before them. A change of the memory address (`#at` in webui/static/emulator.js) does not wait for a Reset or a Load that is out, and OH-658 left that so on purpose: its patch is for Step only. Two things follow.

1. Run, Load, then type an address while the run's burst is out. When the Load is answered, it writes its own sample's address over the one typed. Shown: 300 typed, 0200 in the box after the Load.
2. Run, Reset, the burst answered, then type an address while the run's last state is out. The Reset is refused and its reason written; then the address's own state is answered, drawn, and clears the reason. Shown: the detail line reads "reset refused", then nothing.

OH-663 is another way to lose a reason: there the Step or the address is what is refused, and an ended run's redraw clears it. One change may mend both.

Each takes both presses within one burst or one redraw, which is milliseconds on this server.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-658. No claim is made here, because the claim check allows a file one open ticket. Not tried: having the address wait for the last Reset or Load that is out, as Step does in OH-658's patch, but still drawn if that was refused, and without clearing the reason.

Done when a test plays both and finds the typed address kept and the refusal's reason still shown, and fails without the fix.

**Note 2026-12-26:** Skipped by batch-oh-661 and set open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). The address's change handler and the Reset and Load it races are in that file. No claim is made and nothing is written for it. It still goes in after OH-658, as the body says.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
