---
id: OH-543
title: Two pads whose pull-ups differ can leave a part less than the least it is told
status: in-progress
priority: P2
owner: worker/oh-543
created: '2026-12-25'
---

Found in OH-520, in OH-471's patch and not in OH-520's: it is so with either. OH-471 is not on master yet, so take this after OH-471 and OH-520 land.

`analyse` in `webui/static/circuit.js` solves a bench with every pull-up at one figure, the most and the fewest ohms the datasheet allows, and after OH-520 at 29 figures between. All the pads' pull-ups move together. The datasheet states the range for a pin and does not say that two pins of one chip match, so two pads may differ. What a part between two pulled pads carries then can be less than at any shared figure, or run the other way.

On the Uno: pads 2 and 3 both inputs with their pull-ups on, 1 kohm between them, 10 kohm from pad 2 to GND and 20 kohm from pad 3 to GND. The 1 kohm is told "at least 0.03 mA through it; too little to draw as lit".

| pull-up on 2 | pull-up on 3 | through the 1 kohm, from pad 2 to pad 3 |
|---|---|---|
| 50 kohm | 50 kohm | -0.0252 mA |
| 20 kohm | 20 kohm | -0.0472 mA |
| 20 kohm | 50 kohm | +0.0108 mA |
| 50 kohm | 20 kohm | -0.0862 mA |

So it carries nothing at some pair between, and no minimum holds.

On 3,000 random benches with up to four pulled pads, each solved again at every mix of the two ends: 132 of 5,144 "at least" figures were false over OH-471 with OH-520 (140 of 5,151 without it), and 113 of 4,188 over OH-471 with the queue up to OH-523. These are mixes of the two ends only, so the true counts may be higher.

What to change: first decide whether two pads of one chip may differ, from what each board's datasheet says, and write that down where the range is. If they may, a part gets "at least" only where every mix of the pulled pads leaves it that much, and otherwise the wording OH-520 added ("its current depends on the pull-up, so none is claimed"). Trying every mix of ends doubles the solves with each pulled pad, so tie it to the pads that reach the part, or find the least one pad at a time as OH-515 does for typical pins. The test is the bench above, which must fail on the code before, and one that keeps its figure: a part from one pulled pad to GND with nothing else on that pad.

The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`, which OH-161 claims today, so they are named here and not in `touches`.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-520's two branches.

## Milestones

- [ ] What each board's datasheet says of two pads of one chip, whether their pull-ups may differ, is quoted with its table and written down where the range is
- [ ] A new test in tests/webui/test_circuit.py gives the ticket's bench: the 1 kohm between pads 2 and 3 is told no "at least" figure and its reason says why, and the test fails on OH-520's code
- [ ] A test gives a part from one pulled pad to GND with nothing else on that pad, which keeps its "at least" figure
- [ ] On random benches with up to four pulled pads, no "at least" figure is false at any mix of the two ends of the range, counted before and after
- [ ] The change applies over both of OH-520's branches, and all of tests/webui passes with it or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies after the patches it stands on and its tests pass from it
