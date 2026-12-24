---
id: OH-520
title: A part whose current a pull-up can turn round is told at least a figure it
  can pass through zero below
status: in-progress
priority: P2
owner: worker/oh-520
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

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-471 and the patches waiting behind it.

## Milestones

- [ ] A new test in tests/webui/test_circuit.py gives the bench above: the 1 kohm from pad 2 is told no "at least" figure and its reason says why, and the test fails on OH-471's code
- [ ] A test gives a part whose two currents run the same way with the pull-up at its most and its fewest ohms, which keeps its "at least" figure
- [ ] On random benches with pull-ups, no part figure is left that some pull-up between the two makes false by turning the current round, counted before and after
- [ ] The change applies over the patches it stands on and over the others waiting for the same files, failing nothing there that they do not already fail
- [ ] All of tests/webui passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it
