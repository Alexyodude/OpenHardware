---
id: OH-525
title: No test holds how small a current through a part with no model may be ignored
status: in-progress
priority: P2
owner: worker/oh-525
created: '2026-12-25'
---

Found in OH-516 by its reviewer; the line is OH-488's. `noMinimum` in webui/static/circuit.js ignores a part with no model that carries 1e-7 A or less, which is what a diode that is off can leak. Raise that to 1e-4 and all of tests/webui/test_circuit.py still passes, while 20,000 random benches give 162 currents, each said as a minimum, that a real value for the part would undercut. Needs: a bench in the tests where the part with no model carries between 1e-7 and 1e-4 A and the part beside it must not be given a current. Done when a test in tests/webui/test_circuit.py fails with 1e-4 and passes with 1e-7. Take it after OH-516. Files it needs: tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Found by OH-516's reviewer on the patches that stand on OH-471's: the floor can also let a false "at least" through, so 1e-7 A may be wrong as well as untested. On the Uno supply, with a pull-up of 20 to 50 kohm: 13 an input with its pull-up on, 1 ohm from 3V3 to 13, and a buzzer with no model across the 1 ohm. The 1 ohm is told "at least 0.03 mA through it; too little to draw as lit". With 0.002 ohm where the buzzer is it carries next to nothing, as the 1 ohm leaves so few volts across the stand-in that it carries under 1e-7 A. It needs a resistance under about 10 ohm across the part with no model, and gives no `amps` and no verdict there. Judging the volts across the stand-in, or a floor just above what the solver leaves of 0, would close it. The same bench belongs in the test.

**Note 2026-12-25:** Skipped by batch-oh-524 and set P2, nothing changed. noMinimum is not on origin/master (no match in webui/static/circuit.js): it arrives with OH-488's patch, which waits for OH-161, so no test can be shown to fail at 1e-4 and pass at 1e-7 yet, in test_circuit.py (claimed by OH-161) or in a new file. It becomes one test once OH-488 is in.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] A new test in tests/webui/test_circuit.py gives a bench where the part with no model carries between 1e-7 and 1e-4 A and the part beside it must be given no current and no minimum; it passes with the patch and fails with the floor in `noMinimum` at 1e-4
- [ ] The bench of the first note (a pull-up through 1 ohm with a buzzer with no model across it) tells no "at least" over OH-471, in a test that fails on the code before
- [ ] A part with no model that carries nothing, a leg on nothing or a diode in series that is off, still hides nothing, and the tests of OH-488, OH-486 and OH-516 still pass
- [ ] On random benches with a part with no model, no "at least" and no "destroyed" is left that some value tried for that part makes false, counted before and after
- [ ] The change applies over the patches it stands on and over the others waiting for the same files, failing nothing there that they do not already fail
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.
