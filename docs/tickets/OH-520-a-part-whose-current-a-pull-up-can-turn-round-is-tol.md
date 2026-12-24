---
id: OH-520
title: A part whose current a pull-up can turn round is told at least a figure it
  can pass through zero below
status: open
priority: P2
created: '2026-12-25'
---

Found reviewing OH-500, in OH-471's patch and not in OH-500's: it reproduces on OH-471's commit d886700f without the other. OH-471 is not on master yet, so take this after it lands.

OH-471 solves a bench twice where a pin has its pull-up on, once with the pull-up at the most ohms its datasheet allows and once at the fewest, and a part is told "at least" the smaller of the two currents. `through` in `webui/static/circuit.js` compares sizes only. Where the current runs one way at one figure and the other way at the other, it passes zero between them, so no minimum above nothing holds.

On the Uno: pad 2 an input with its pull-up on, 30 kohm from pad 2 to GND, 1 kohm and 1 kohm in series from 5V to GND, and 1 kohm from pad 2 to the middle of those two. With the pull-up at 50 kohm and 20 kohm, the ATmega328P's figures, the 1 kohm from pad 2 is told "at least 0.03 mA through it; too little to draw as lit". With the pull-up at 30 kohm the same bench is solved to "no current: both its leads are at the same voltage".

On random benches with pull-ups at those kinds of figures, 49 of 82,403 part figures were false this way, and no pin sentence, warning or destroyed part was.

What to change: claim no current for a part where the two solves give it currents of opposite sign, and say why in its `reason`. The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`, which OH-161 claims today, so they are named here and not in `touches`. The test is the bench above: it must fail on OH-471's code, with no "at least" in that part's reason afterwards, and a part whose two currents run the same way must keep its figure.

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims, and it follows OH-471, which is blocked and not on master. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
