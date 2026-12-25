---
id: OH-648
title: A lit LED on a trimmer with a tolerance is told no least current
status: in-progress
priority: P2
owner: worker/oh-648
created: '2026-12-25'
---

Found while fixing OH-625. It is not a wrong "off" or a wrong figure: a part that is lit is left without the least current it can be given.

The bench is an Uno with pin 12 high, a trimmer from 12 to GND with its wiper on an LED to GND. With a trimmer of 1000 ohm that may be off by 20% (800 to 1200), the LED is told "conducting, but another pin or part could leave it less than was solved, so no current is claimed". Solved with a trimmer of exactly 800, 1000 or 1200 ohm it is told at least 0.75, 0.70 and 0.64 mA. The same goes for 400 to 600 ohm (0.52, 0.69 and 0.75 mA) and for 450 to 550 (0.63, 0.69 and 0.73).

The cause is `leastAmps` in webui/static/circuit.js. It asks `helping` about every resistance by itself, so it takes a trimmer's two halves as if one could be at the top of the band while the other is at the bottom. A trimmer's halves are off by the same part of its value. With the upper half at the most and the lower at the least, the wiper is further down than any real trimmer puts it, and too little is left to light the LED.

What to change: ask `leastAmps` about the two halves together, as OH-625 has `mayCarry` do. One solve with the halves apart is still the quick answer where it gives a current. Only where it gives none is the band to be halved, and the least of the pieces told. The figure has to stay a lower bound, so a piece is told by its worst corner and not by a value in the middle: the last two trimmers above have their least at the bottom of the band and the first at the top.

Done when the bench above is told a least current in a test in tests/webui/test_circuit.py that fails without the fix; that figure is no more than what the LED gets at any value in the band; random benches with trimmers, held to a second solver, show no figure above the least that solver finds; and `analyse` is timed before and after. Take it after OH-625, whose `trimmer` mark on the two halves it can use. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js is still claimed by OH-161 and tests/webui/test_circuit.py by OH-536, so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-625's commit, which waits for the same files. Tickets are worked with `tools/tickets.py`; the milestones are written by hand, because it has no command for them.

## Milestones

- [ ] 1. A test in tests/webui/test_circuit.py is told a least current for the LED on each of the three trimmers above, and fails without the fix.
- [ ] 2. The same test finds that each figure is no more than what the LED gets with the trimmer at any of many exact values across its band.
- [ ] 3. Random benches with trimmers, held to a second solver, show no figure above the least that solver finds, and the figures regained are counted.
- [ ] 4. `analyse` is timed before and after on the ordinary benches and on the worst of the random ones, and the times are written here.
- [ ] 5. The whole of tests/webui passes over the queued patches, or fails only where that fails without this change.
- [ ] 6. An opus reviewer who did not write it approves the change.
