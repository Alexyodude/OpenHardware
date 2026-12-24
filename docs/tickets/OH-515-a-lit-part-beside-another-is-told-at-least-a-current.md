---
id: OH-515
title: A lit part beside another is told at least a current that the other's real
  drop could lower
status: in-progress
priority: P2
owner: worker/oh-515
created: '2026-12-25'
---

Found while fixing OH-500, which does the same for a second driven pin, and measured on that change. The parts on a bench are solved at the end of their class values that leaves the least current: an LED at 2.2 V and 30 ohms, the top of the bands `LED_ELECTRICAL` in `tools/import_3d_model.py` cites. That is the least for the part itself. For a part beside it, sharing a pin or a resistor, it is the most: the neighbour could take more.

Two LEDs from pin 13 to GND on the Uno, both high end: each is told "at least 25 mA through it", with a warning past the 20 mA rating. With one of them at the low end of the same cited bands, 1.8 V and 10 ohms, the other carries 6.3 mA. Pin 13 itself carries more, 65 mA against 51, so its sentence holds.

The current of a part is a minimum only where every other lit part that can take from it is at its lowest drop and resistance. `leastAmps` in `webui/static/circuit.js`, added by OH-500, already solves the bench again with other pins at their strongest and finds which way each moves a node; the same question asked of the other diodes may be enough. The low end of each band has to reach `circuit.js` first, and `LED_ELECTRICAL` has it only in prose.

The files are `webui/static/circuit.js`, `tests/webui/test_circuit.py` and
`tools/import_3d_model.py`. OH-161 claims the first two, so this ticket claims
none. Wait for OH-161 and the circuit.js queue that OH-500 names.

## Milestones

- [ ] `analyse` given two bare LEDs from pin 13 to GND on the Uno supply tells neither "at least 25 mA" nor that it is past its 20 mA rating, gives each at most the 6.3 mA that is left with the other at 1.8 V and 10 ohms, and keeps pin 13's own sentence, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] The low ends of the LED's two bands are cited in `LED_ELECTRICAL` and reach `circuit.js` through `parts.js`, held by the tests that already hold the other numbers, and a part whose model states no low end takes from its neighbours as if it had none
- [ ] On random benches, checked by a separate solver over the diodes' bands and the pins' strengths, no current given for a part is above the least found, with the count from before the change beside it
- [ ] The change applies over the patches it stands on (OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-516), and fails nothing on the others waiting for the same files that they do not already fail
- [ ] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js, webui/static/parts.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, on top of OH-516's, as agreed with its worker.
